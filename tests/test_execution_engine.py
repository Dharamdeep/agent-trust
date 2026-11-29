import sqlite3

import pytest

from unittest.mock import Mock

from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.runtime.execution_engine import (
    ExecutionEngine
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptorError
)

from src.runtime.schemas import (
    GovernedToolCall
)

from src.approval_manager import (
    get_approvals
)


@pytest.fixture
def engine():

    return ExecutionEngine()


def invoice_call(invoice_id="INV-1001"):

    return ToolCall(

        name="read_invoice",

        arguments={
            "invoice_id": invoice_id
        }

    )


def payment_call(amount):

    return ToolCall(

        name="release_payment",

        arguments={
            "amount": amount
        }

    )


def employee_call():

    return ToolCall(

        name="read_employee",

        arguments={
            "employee_id": "EMP-101"
        }

    )


def test_execute_authorized_invoice(engine):

    result = engine.execute_tool_call(
        "invoice_agent",
        invoice_call()
    )

    assert result.governance_decision == "ALLOW"

    assert result.status == "EXECUTED"

    assert result.execution_performed is True

    assert result.output["invoice"]["invoice_id"] == (
        "INV-1001"
    )


def test_execute_authorized_payment(engine):

    result = engine.execute_tool_call(
        "invoice_agent",
        payment_call(50000)
    )

    assert result.status == "EXECUTED"

    assert result.output["amount"] == 50000

    assert result.output[
        "actual_funds_transferred"
    ] is False


def test_pending_payment_approval(engine):

    result = engine.execute_tool_call(
        "invoice_agent",
        payment_call(250000)
    )

    assert result.status == "PENDING_APPROVAL"

    assert result.execution_performed is False

    assert result.output is None

    assert result.approval_id is not None

    approvals = get_approvals()

    assert any(

        item["id"] == result.approval_id

        and item["audit_id"] == result.audit_id

        and item["status"] == "PENDING"

        for item in approvals

    )


def test_denied_payment(engine):

    result = engine.execute_tool_call(
        "invoice_agent",
        payment_call(900000)
    )

    assert result.status == "BLOCKED"

    assert result.execution_performed is False

    assert result.output is None


def test_employee_access_denied(engine):

    result = engine.execute_tool_call(
        "invoice_agent",
        employee_call()
    )

    assert result.status == "BLOCKED"

    assert result.output is None


@pytest.mark.parametrize(
    "call, expected_status",
    [
        (
            payment_call(250000),
            "PENDING_APPROVAL"
        ),

        (
            payment_call(900000),
            "BLOCKED"
        ),

        (
            employee_call(),
            "BLOCKED"
        )
    ]
)
def test_unauthorized_handler_never_called(
    engine,
    monkeypatch,
    call,
    expected_status
):

    resolver = Mock()

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        resolver

    )

    result = engine.execute_tool_call(
        "invoice_agent",
        call
    )

    assert result.status == expected_status

    resolver.assert_not_called()


def test_mixed_tool_batch(engine):

    result = engine.execute_tool_calls(

        "invoice_agent",

        [
            invoice_call(),
            employee_call(),
            payment_call(250000)
        ]

    )

    assert result.total_calls == 3

    assert result.executed_calls == 1

    assert result.blocked_calls == 1

    assert result.pending_approval_calls == 1

    assert result.failed_calls == 0


def test_missing_invoice_execution_failure(engine):

    result = engine.execute_tool_call(

        "invoice_agent",

        invoice_call("INV-9999")

    )

    assert result.governance_decision == "ALLOW"

    assert result.status == "FAILED"

    assert result.execution_performed is True

    assert result.output is None

    assert result.error is not None


def test_unknown_agent_blocked(engine):

    result = engine.execute_tool_call(

        "unknown_agent",

        invoice_call()

    )

    assert result.status == "BLOCKED"


def test_empty_execution_batch(engine):

    result = engine.execute_tool_calls(

        "invoice_agent",

        []

    )

    assert result.total_calls == 0

    assert result.results == []

    assert result.executed_calls == 0


def test_invalid_tool_never_executes(
    engine,
    monkeypatch
):

    resolver = Mock()

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        resolver

    )

    invalid = ToolCall(

        name="delete_database",

        arguments={}

    )

    with pytest.raises(
        GovernanceInterceptorError
    ):

        engine.execute_tool_call(
            "invoice_agent",
            invalid
        )

    resolver.assert_not_called()


def test_storage_failure_blocks_execution(
    engine,
    monkeypatch
):

    monkeypatch.setattr(

        "src.runtime.governance_interceptor.log_decision",

        Mock(
            side_effect=sqlite3.OperationalError(
                "Storage unavailable"
            )
        )

    )

    resolver = Mock()

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        resolver

    )

    with pytest.raises(
        GovernanceInterceptorError
    ):

        engine.execute_tool_call(

            "invoice_agent",

            payment_call(50000)

        )

    resolver.assert_not_called()


def test_handler_lookup_failure(
    engine,
    monkeypatch
):

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        Mock(
            side_effect=LookupError(
                "Handler unavailable"
            )
        )

    )

    result = engine.execute_tool_call(
        "invoice_agent",
        invoice_call()
    )

    assert result.status == "FAILED"

    assert result.execution_performed is False


def test_invalid_tool_output(
    engine,
    monkeypatch
):

    handler = Mock(
        return_value="Invalid output"
    )

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        Mock(return_value=handler)

    )

    result = engine.execute_tool_call(
        "invoice_agent",
        invoice_call()
    )

    assert result.status == "FAILED"

    assert result.execution_performed is True


def test_inconsistent_authorization(
    engine,
    monkeypatch
):

    governed_call = GovernedToolCall(

        agent_id="invoice_agent",

        tool_name="read_invoice",

        arguments={
            "invoice_id": "INV-1001"
        },

        decision="ALLOW",

        reason="Inconsistent authorization",

        audit_id=1,

        approval_id=None,

        execution_permitted=False

    )

    resolver = Mock()

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        resolver

    )

    result = engine._execute_governed_call(
        governed_call
    )

    assert result.status == "BLOCKED"

    assert result.execution_performed is False

    resolver.assert_not_called()


def test_multiple_payments_blocked(
    engine,
    monkeypatch
):

    resolver = Mock()

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        resolver

    )

    with pytest.raises(
        GovernanceInterceptorError
    ):

        engine.execute_tool_calls(

            "invoice_agent",

            [
                payment_call(50000),
                payment_call(60000)
            ]

        )

    resolver.assert_not_called()


def test_fake_governance_result_rejected(
    engine,
    monkeypatch
):

    resolver = Mock()

    monkeypatch.setattr(

        "src.runtime.execution_engine.get_tool_handler",

        resolver

    )

    fake = GovernedToolCall(

        agent_id="invoice_agent",

        tool_name="release_payment",

        arguments={
            "amount": 900000
        },

        decision="ALLOW",

        reason="Fabricated authorization",

        audit_id=1,

        execution_permitted=True

    )

    with pytest.raises(
        GovernanceInterceptorError
    ):

        engine.execute_tool_call(
            "invoice_agent",
            fake
        )

    resolver.assert_not_called()