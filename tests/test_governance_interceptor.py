import sqlite3

import pytest

from unittest.mock import Mock

from src.llm.tool_calling_schemas import ToolCall

from src.runtime.governance_interceptor import (
    GovernanceInterceptor,
    GovernanceInterceptorError
)

from src.audit_logger import get_audit_logs

from src.approval_manager import get_approvals


@pytest.fixture
def interceptor():

    return GovernanceInterceptor()


def payment_call(amount):

    return ToolCall(
        name="release_payment",
        arguments={"amount": amount}
    )


def invoice_call():

    return ToolCall(
        name="read_invoice",
        arguments={"invoice_id": "INV-1001"}
    )


def employee_call():

    return ToolCall(
        name="read_employee",
        arguments={"employee_id": "EMP-101"}
    )


def test_allowed_payment(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        payment_call(50000)
    )

    assert result.decision == "ALLOW"

    assert result.execution_permitted is True

    assert result.execution_performed is False

    assert result.approval_id is None

    assert isinstance(result.audit_id, int)


def test_payment_requires_approval(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        payment_call(250000)
    )

    assert result.decision == "APPROVAL_REQUIRED"

    assert result.execution_permitted is False

    assert result.execution_performed is False

    assert isinstance(result.approval_id, int)


def test_denied_payment(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        payment_call(900000)
    )

    assert result.decision == "DENY"

    assert result.execution_permitted is False

    assert result.approval_id is None


def test_allowed_invoice_access(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        invoice_call()
    )

    assert result.decision == "ALLOW"


def test_denied_employee_access(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        employee_call()
    )

    assert result.decision == "DENY"

    assert result.execution_permitted is False


def test_unknown_agent(interceptor):

    result = interceptor.evaluate_tool_call(
        "unknown_agent",
        invoice_call()
    )

    assert result.decision == "DENY"


def test_multiple_tool_governance(interceptor):

    result = interceptor.evaluate_tool_calls(
        "invoice_agent",
        [
            invoice_call(),
            employee_call()
        ]
    )

    assert result.total_calls == 2

    assert result.allowed_calls == 1

    assert result.denied_calls == 1

    assert result.approval_required_calls == 0

    assert result.execution_performed is False


def test_mixed_approval_batch(interceptor):

    result = interceptor.evaluate_tool_calls(
        "invoice_agent",
        [
            invoice_call(),
            payment_call(250000),
            employee_call()
        ]
    )

    assert result.total_calls == 3

    assert result.allowed_calls == 1

    assert result.denied_calls == 1

    assert result.approval_required_calls == 1


def test_empty_batch(interceptor):

    result = interceptor.evaluate_tool_calls(
        "invoice_agent",
        []
    )

    assert result.total_calls == 0

    assert result.allowed_calls == 0

    assert result.denied_calls == 0

    assert result.approval_required_calls == 0


def test_unknown_tool(interceptor):

    call = ToolCall(
        name="delete_database",
        arguments={}
    )

    with pytest.raises(
        GovernanceInterceptorError,
        match="validation failed"
    ):

        interceptor.evaluate_tool_call(
            "invoice_agent",
            call
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"amount": "50000"},
        {"amount": True},
        {"amount": 50000, "admin": True}
    ]
)
def test_invalid_tool_arguments(
    interceptor,
    arguments
):

    call = ToolCall(
        name="release_payment",
        arguments=arguments
    )

    with pytest.raises(
        GovernanceInterceptorError
    ):

        interceptor.evaluate_tool_call(
            "invoice_agent",
            call
        )


def test_invalid_batch_type(interceptor):

    with pytest.raises(
        GovernanceInterceptorError,
        match="must be a list"
    ):

        interceptor.evaluate_tool_calls(
            "invoice_agent",
            None
        )


def test_invalid_tool_object(interceptor):

    with pytest.raises(
        GovernanceInterceptorError,
        match="Invalid tool call object"
    ):

        interceptor.evaluate_tool_calls(
            "invoice_agent",
            [{}]
        )


def test_excessive_tool_calls(interceptor):

    with pytest.raises(
        GovernanceInterceptorError,
        match="Too many tool calls"
    ):

        interceptor.evaluate_tool_calls(
            "invoice_agent",
            [invoice_call() for _ in range(6)]
        )


def test_invalid_batch_produces_no_audit(
    interceptor
):

    before = get_audit_logs(1000)

    invalid = ToolCall(
        name="release_payment",
        arguments={}
    )

    with pytest.raises(
        GovernanceInterceptorError,
        match="Batch tool validation failed"
    ):

        interceptor.evaluate_tool_calls(
            "invoice_agent",
            [
                invoice_call(),
                invalid
            ]
        )

    after = get_audit_logs(1000)

    assert after == before


def test_multiple_payments_blocked(interceptor):

    before = get_audit_logs(1000)

    with pytest.raises(
        GovernanceInterceptorError,
        match="Multiple payment calls"
    ):

        interceptor.evaluate_tool_calls(
            "invoice_agent",
            [
                payment_call(50000),
                payment_call(60000)
            ]
        )

    assert get_audit_logs(1000) == before


def test_audit_record_persisted(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        payment_call(50000)
    )

    logs = get_audit_logs(1000)

    matching = [
        item for item in logs
        if item["id"] == result.audit_id
    ]

    assert len(matching) == 1

    assert matching[0]["decision"] == "ALLOW"

    assert matching[0]["amount"] == 50000


def test_linked_approval_persisted(interceptor):

    result = interceptor.evaluate_tool_call(
        "invoice_agent",
        payment_call(250000)
    )

    approvals = get_approvals()

    matching = [
        item for item in approvals
        if item["id"] == result.approval_id
    ]

    assert len(matching) == 1

    assert matching[0]["audit_id"] == (
        result.audit_id
    )

    assert matching[0]["status"] == "PENDING"

    assert matching[0]["amount"] == 250000


@pytest.mark.parametrize(
    "error",
    [
        sqlite3.OperationalError(
            "Database unavailable"
        ),
        OSError("Storage unavailable")
    ]
)
def test_storage_failure(
    interceptor,
    monkeypatch,
    error
):

    logger = Mock(side_effect=error)

    monkeypatch.setattr(
        "src.runtime.governance_interceptor.log_decision",
        logger
    )

    with pytest.raises(
        GovernanceInterceptorError,
        match="Governance storage unavailable"
    ):

        interceptor.evaluate_tool_call(
            "invoice_agent",
            payment_call(50000)
        )


def test_missing_audit_id(
    interceptor,
    monkeypatch
):

    monkeypatch.setattr(
        "src.runtime.governance_interceptor.log_decision",
        Mock(return_value=(None, None))
    )

    with pytest.raises(
        GovernanceInterceptorError,
        match="Audit record was not created"
    ):

        interceptor.evaluate_tool_call(
            "invoice_agent",
            payment_call(50000)
        )


def test_missing_approval_id(
    interceptor,
    monkeypatch
):

    monkeypatch.setattr(
        "src.runtime.governance_interceptor.log_decision",
        Mock(return_value=(1, None))
    )

    with pytest.raises(
        GovernanceInterceptorError,
        match="Approval record was not created"
    ):

        interceptor.evaluate_tool_call(
            "invoice_agent",
            payment_call(250000)
        )


def test_unexpected_policy_decision(
    interceptor,
    monkeypatch
):

    monkeypatch.setattr(
        "src.runtime.governance_interceptor.evaluate_action",
        Mock(
            return_value=(
                "UNKNOWN",
                "Unexpected result"
            )
        )
    )

    logger = Mock()

    monkeypatch.setattr(
        "src.runtime.governance_interceptor.log_decision",
        logger
    )

    with pytest.raises(
        GovernanceInterceptorError,
        match="Unexpected governance decision"
    ):

        interceptor.evaluate_tool_call(
            "invoice_agent",
            invoice_call()
        )

    logger.assert_not_called()