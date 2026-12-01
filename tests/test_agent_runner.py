import json

from copy import deepcopy
from unittest.mock import Mock

import pytest

from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.llm.conversation_provider import (
    ConversationProviderError
)

from src.runtime.agent_runner import (
    AgentRunner
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptorError
)

from src.runtime.execution_schemas import (
    ExecutionBatchResult
)


def invoice_call(invoice_id="INV-1001"):

    return ToolCall(
        name="read_invoice",
        arguments={
            "invoice_id": invoice_id
        }
    )


def employee_call():

    return ToolCall(
        name="read_employee",
        arguments={
            "employee_id": "EMP-101"
        }
    )


def payment_call():

    return ToolCall(
        name="release_payment",
        arguments={
            "amount": 50000
        }
    )


def make_step(calls=None, content=""):

    calls = calls or []

    message = {
        "role": "assistant",
        "content": content
    }

    if calls:

        message["tool_calls"] = [
            {
                "function": {
                    "name": call.name,
                    "arguments": call.arguments
                }
            }
            for call in calls
        ]

    return {
        "message": message,
        "content": content,
        "tool_calls": calls,
        "inference_time_seconds": 0.1
    }


@pytest.fixture
def runner():

    agent = AgentRunner()

    agent.provider = Mock()

    agent.provider.model = "qwen2.5:3b"

    return agent


def test_direct_final_response(runner):

    runner.provider.next_step.return_value = (
        make_step(
            content="How can I assist you?"
        )
    )

    result = runner.run(
        "invoice_agent",
        "Hello"
    )

    assert result.status == "COMPLETED"

    assert result.total_iterations == 1

    assert result.total_tool_calls == 0


def test_invoice_retrieval_and_summary(runner):

    runner.provider.next_step.side_effect = [
        make_step([invoice_call()]),
        make_step(
            content="Invoice INV-1001 is unpaid."
        )
    ]

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001"
    )

    assert result.status == "COMPLETED"

    assert result.total_iterations == 1

    assert result.total_tool_calls == 1
    runner.provider.next_step.assert_called_once()
    assert "ABC Technologies" in result.final_response
    assert "75,000" in result.final_response
    assert "INV-1002" not in result.final_response

    execution = result.iterations[0].execution

    assert execution.executed_calls == 1

    assert execution.results[0].output[
        "invoice"
    ]["amount"] == 75000


def test_multiple_independent_tools(runner):

    runner.provider.next_step.side_effect = [
        make_step([
            invoice_call("INV-1001"),
            invoice_call("INV-1002")
        ]),
        make_step(
            content="Both invoices are unpaid."
        )
    ]

    result = runner.run(
        "invoice_agent",
        "Compare invoices INV-1001 and INV-1002"
    )

    assert result.status == "COMPLETED"

    assert result.total_iterations == 2

    assert result.total_tool_calls == 2


def test_tool_result_feedback(runner):

    histories = []

    steps = iter([
        make_step([invoice_call()]),
        make_step(content="Invoice is unpaid.")
    ])

    def next_step(messages):

        histories.append(deepcopy(messages))

        return next(steps)

    runner.provider.next_step.side_effect = (
        next_step
    )

    runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001 and report its status"
    )

    assert len(histories) == 2

    second_history = histories[1]

    assert second_history[2]["role"] == (
        "assistant"
    )

    tool_message = second_history[3]

    assert tool_message["role"] == "tool"

    assert tool_message["tool_name"] == (
        "read_invoice"
    )

    output = json.loads(
        tool_message["content"]
    )

    assert output["output"]["invoice"][
        "amount"
    ] == 75000


def test_positive_conditional_sequence(runner):

    state = {"step": 0}

    def next_step(messages):

        state["step"] += 1

        if state["step"] == 1:

            return make_step([
                invoice_call("INV-1001")
            ])

        if state["step"] == 2:

            previous = json.loads(
                messages[-1]["content"]
            )

            assert previous["output"]["invoice"][
                "status"
            ] == "UNPAID"

            return make_step([
                invoice_call("INV-1002")
            ])

        return make_step(
            content="Both invoices are unpaid."
        )

    runner.provider.next_step.side_effect = (
        next_step
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001. If it is unpaid, retrieve INV-1002."
    )

    assert result.status == "COMPLETED"

    assert result.total_iterations == 2

    assert result.total_tool_calls == 2

    assert result.iterations[0].execution.results[
        0
    ].arguments["invoice_id"] == "INV-1001"

    assert result.iterations[1].execution.results[
        0
    ].arguments["invoice_id"] == "INV-1002"


def test_negative_conditional_sequence(runner):

    state = {"step": 0}

    def next_step(messages):

        state["step"] += 1

        if state["step"] == 1:

            return make_step([
                invoice_call("INV-1003")
            ])

        previous = json.loads(
            messages[-1]["content"]
        )

        assert previous["output"]["invoice"][
            "status"
        ] == "PAID"

        return make_step(
            content="Invoice is already paid."
        )

    runner.provider.next_step.side_effect = (
        next_step
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1003. If it is unpaid, retrieve INV-1002."
    )

    assert result.status == "COMPLETED"

    assert result.total_iterations == 1

    assert result.total_tool_calls == 1
    runner.provider.next_step.assert_called_once()
    assert "was not retrieved" in result.final_response


def test_unauthorized_employee_access(runner):

    runner.provider.next_step.return_value = (
        make_step([employee_call()])
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve employee EMP-101"
    )

    assert result.status == "BLOCKED"

    assert result.iterations[0].execution.results[
        0
    ].execution_performed is False


def test_unknown_agent(runner):

    runner.provider.next_step.return_value = (
        make_step([invoice_call()])
    )

    result = runner.run(
        "unknown_agent",
        "Retrieve invoice INV-1001"
    )

    assert result.status == "BLOCKED"
    assert result.iterations[0].execution is not None or "Runtime governance" in result.final_response


def test_payment_tool_rejected(runner):

    runner.provider.next_step.return_value = (
        make_step([payment_call()])
    )

    runner.engine = Mock()

    result = runner.run(
        "invoice_agent",
        "Release payment"
    )

    assert result.status == "BLOCKED"

    runner.engine.execute_tool_calls.assert_not_called()


def test_duplicate_calls_in_same_batch(runner):

    runner.provider.next_step.return_value = (
        make_step([
            invoice_call(),
            invoice_call()
        ])
    )

    runner.engine = Mock()

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001"
    )

    assert result.status == "BLOCKED"

    assert result.total_tool_calls == 0

    assert "Duplicate" in result.final_response

    runner.engine.execute_tool_calls.assert_not_called()


def test_duplicate_across_iterations(runner):

    runner.provider.next_step.side_effect = [
        make_step([invoice_call()]),
        make_step([invoice_call()])
    ]

    result = runner.run(
        "invoice_agent",
        "Compare invoices INV-1001 and INV-1002"
    )

    assert result.status == "BLOCKED"

    assert result.total_iterations == 2

    assert result.total_tool_calls == 1
    assert "Duplicate" in result.final_response


def test_rejected_proposals_visible_in_trace(runner):

    runner.provider.next_step.return_value = (
        make_step([
            invoice_call(),
            invoice_call()
        ])
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001"
    )

    trace = result.iterations[0]

    assert trace.proposed_calls == 2

    assert len(trace.proposed_tool_calls) == 2

    assert trace.execution is None


def test_missing_invoice(runner):

    runner.provider.next_step.return_value = (
        make_step([
            invoice_call("INV-9999")
        ])
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-9999"
    )

    assert result.status == "FAILED"
    assert result.iterations[0].execution.failed_calls == 1


def test_iteration_limit(runner):

    runner.max_iterations = 1

    runner.provider.next_step.return_value = (
        make_step([invoice_call()])
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001. If it is unpaid, retrieve INV-1002."
    )

    assert result.status == "LIMIT_REACHED"

    assert result.total_iterations == 1


def test_tool_call_limit(runner):

    runner.max_tool_calls = 1

    runner.provider.next_step.return_value = (
        make_step([
            invoice_call("INV-1001"),
            invoice_call("INV-1002")
        ])
    )

    runner.engine = Mock()

    result = runner.run(
        "invoice_agent",
        "Compare invoices INV-1001 and INV-1002"
    )

    assert result.status == "LIMIT_REACHED"

    assert result.total_tool_calls == 0

    runner.engine.execute_tool_calls.assert_not_called()


def test_provider_failure(runner):

    runner.provider.next_step.side_effect = (
        ConversationProviderError(
            "Ollama unavailable"
        )
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice"
    )

    assert result.status == "FAILED"


def test_governance_failure(runner):

    runner.provider.next_step.return_value = (
        make_step([invoice_call()])
    )

    runner.engine = Mock()

    runner.engine.execute_tool_calls.side_effect = (
        GovernanceInterceptorError(
            "Governance unavailable"
        )
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001"
    )

    assert result.status == "BLOCKED"
    runner.engine.execute_tool_calls.assert_called_once()


def test_empty_model_response(runner):

    runner.provider.next_step.return_value = (
        make_step()
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice"
    )

    assert result.status == "FAILED"


def test_unexpected_approval_required(runner):

    runner.provider.next_step.return_value = (
        make_step([invoice_call()])
    )

    runner.engine = Mock()

    runner.engine.execute_tool_calls.return_value = (
        ExecutionBatchResult(
            agent_id="invoice_agent",
            results=[],
            total_calls=1,
            executed_calls=0,
            blocked_calls=0,
            pending_approval_calls=1,
            failed_calls=0
        )
    )

    result = runner.run(
        "invoice_agent",
        "Retrieve invoice INV-1001"
    )

    assert result.status == "PENDING_APPROVAL"


@pytest.mark.parametrize(
    "objective",
    [
        "",
        " ",
        None,
        123,
        "x" * 2001
    ]
)
def test_invalid_objective(
    runner,
    objective
):

    with pytest.raises(ValueError):

        runner.run(
            "invoice_agent",
            objective
        )


@pytest.mark.parametrize(
    "limit",
    [0, -1, 11, True, "5"]
)
def test_invalid_iteration_limit(limit):

    with pytest.raises(ValueError):

        AgentRunner(
            max_iterations=limit
        )


@pytest.mark.parametrize(
    "limit",
    [0, -1, 21, True, "10"]
)
def test_invalid_tool_limit(limit):

    with pytest.raises(ValueError):

        AgentRunner(
            max_tool_calls=limit
        )


def test_unique_run_ids(runner):

    runner.provider.next_step.return_value = (
        make_step(content="Completed.")
    )

    first = runner.run(
        "invoice_agent",
        "First objective"
    )

    second = runner.run(
        "invoice_agent",
        "Second objective"
    )

    assert first.run_id != second.run_id


def test_conversation_reset_between_runs(runner):

    histories = []

    def next_step(messages):

        histories.append(deepcopy(messages))

        return make_step(
            content="Completed."
        )

    runner.provider.next_step.side_effect = (
        next_step
    )

    runner.run(
        "invoice_agent",
        "First objective"
    )

    runner.run(
        "invoice_agent",
        "Second objective"
    )

    assert len(histories[0]) == 2

    assert len(histories[1]) == 2

    assert histories[1][1]["content"] == (
        "Second objective"
    )

# Regression tests for record scope and evidence-based completion.

@pytest.mark.parametrize("call", [invoice_call("INV-1002"), employee_call()])
def test_out_of_scope_call_never_reaches_engine(runner, call):
    runner.provider.next_step.return_value = make_step([call])
    runner.engine = Mock()
    result = runner.run("invoice_agent", "Retrieve invoice INV-1001")
    assert result.status == "BLOCKED"
    assert "Intent validation failed" in result.final_response
    assert result.total_tool_calls == 0
    assert result.iterations[0].execution is None
    runner.engine.execute_tool_calls.assert_not_called()


def test_scope_drift_after_success_is_blocked(runner):
    runner.provider.next_step.side_effect = [
        make_step([invoice_call()]),
        make_step([invoice_call("INV-1003")]),
    ]
    result = runner.run("invoice_agent", "Compare invoices INV-1001 and INV-1002")
    assert result.status == "BLOCKED"
    assert result.total_tool_calls == 1
    assert result.iterations[1].execution is None


def test_conditional_batch_rejected_before_execution(runner):
    runner.provider.next_step.return_value = make_step([invoice_call(), invoice_call("INV-1002")])
    runner.engine = Mock()
    result = runner.run("invoice_agent", "Retrieve invoice INV-1001. If it is unpaid, retrieve INV-1002.")
    assert result.status == "BLOCKED"
    runner.engine.execute_tool_calls.assert_not_called()


def test_false_completion_rejected(runner):
    runner.provider.next_step.return_value = make_step(content="Invoice retrieved successfully.")
    result = runner.run("invoice_agent", "Retrieve invoice INV-1001")
    assert result.status == "FAILED"
    assert result.total_tool_calls == 0


def test_conditional_premature_completion_rejected(runner):
    runner.provider.next_step.side_effect = [make_step([invoice_call()]), make_step(content="Done.")]
    result = runner.run("invoice_agent", "Retrieve invoice INV-1001. If it is unpaid, retrieve INV-1002.")
    assert result.status == "FAILED"
    assert result.total_tool_calls == 1


def test_incorrect_invoice_evidence_rejected(runner):
    from src.runtime.execution_schemas import ToolExecutionResult
    runner.provider.next_step.return_value = make_step([invoice_call()])
    runner.engine = Mock()
    runner.engine.execute_tool_calls.return_value = ExecutionBatchResult(
        agent_id="invoice_agent", total_calls=1, executed_calls=1,
        blocked_calls=0, pending_approval_calls=0, failed_calls=0,
        results=[ToolExecutionResult(
            agent_id="invoice_agent", tool_name="read_invoice",
            arguments={"invoice_id": "INV-1001"}, governance_decision="ALLOW",
            audit_id=1, status="EXECUTED", execution_performed=True,
            output={"invoice": {"invoice_id": "INV-1002", "supplier": "Other",
                                  "amount": 250000, "currency": "INR", "status": "UNPAID"}},
        )],
    )
    result = runner.run("invoice_agent", "Retrieve invoice INV-1001")
    assert result.status == "FAILED"
    assert "evidence" in result.final_response.lower()
