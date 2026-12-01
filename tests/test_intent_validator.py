from types import SimpleNamespace

import pytest

from src.runtime.intent_validator import IntentValidator, IntentValidationError
from src.runtime.execution_schemas import ExecutionBatchResult, ToolExecutionResult


def call(invoice_id="INV-1001"):
    return SimpleNamespace(name="read_invoice", arguments={"invoice_id": invoice_id})


def evidence(invoice_id="INV-1001", status="UNPAID", **changes):
    invoice = dict(invoice_id=invoice_id, supplier="ABC Technologies", amount=75000,
                   currency="INR", status=status)
    invoice.update(changes)
    result = ToolExecutionResult(
        agent_id="invoice_agent", tool_name="read_invoice",
        arguments={"invoice_id": invoice_id}, governance_decision="ALLOW",
        audit_id=1, status="EXECUTED", execution_performed=True,
        output={"invoice": invoice},
    )
    return ExecutionBatchResult(agent_id="invoice_agent", results=[result],
        total_calls=1, executed_calls=1, blocked_calls=0,
        pending_approval_calls=0, failed_calls=0)


@pytest.mark.parametrize("invoice_id", ["INV-1001", "INV-1002", "INV-1003"])
def test_requested_invoice_allowed(invoice_id):
    IntentValidator(f"Retrieve invoice {invoice_id}").validate_tool_calls([call(invoice_id)])


@pytest.mark.parametrize("invoice_id", ["INV-1002", "INV-9999", None, 1001, ""])
def test_invalid_or_unrequested_invoice_blocked(invoice_id):
    with pytest.raises(IntentValidationError):
        IntentValidator("Retrieve INV-1001").validate_tool_calls([call(invoice_id)])


def test_no_explicit_id():
    with pytest.raises(IntentValidationError):
        IntentValidator("Retrieve an invoice").validate_tool_calls([call()])


def test_multiple_explicit_ids():
    IntentValidator("Compare INV-1001 and INV-1002").validate_tool_calls([call(), call("INV-1002")])


@pytest.mark.parametrize("objective, permitted", [("Retrieve EMP-101", True), ("Retrieve INV-1001", False)])
def test_employee_scope(objective, permitted):
    validator = IntentValidator(objective)
    calls = [SimpleNamespace(name="read_employee", arguments={"employee_id": "EMP-101"})]
    if permitted:
        validator.validate_tool_calls(calls)
    else:
        with pytest.raises(IntentValidationError):
            validator.validate_tool_calls(calls)


def test_unsupported_tool():
    with pytest.raises(IntentValidationError):
        IntentValidator("Release payment").validate_tool_calls([SimpleNamespace(name="release_payment", arguments={"amount": 75000})])


def test_case_insensitive_objective():
    IntentValidator("Retrieve invoice inv-1001").validate_tool_calls([call()])


def test_simple_verified_completion():
    validator = IntentValidator("Retrieve invoice INV-1001 and summarize its details.")
    assert validator.requires_verified_completion()
    assert not validator.objective_completed()
    with pytest.raises(IntentValidationError):
        validator.build_final_response()
    validator.record_execution(evidence())
    assert validator.objective_completed()
    response = validator.build_final_response()
    assert "INV-1001" in response and "75,000" in response
    assert "INV-1002" not in response


@pytest.mark.parametrize("objective", [
    "Retrieve invoice INV-1001. If it is unpaid, retrieve INV-1002.",
    "Retrieve invoice INV-1001. Only retrieve INV-1002 if INV-1001 is unpaid.",
])
def test_conditional_sequence(objective):
    validator = IntentValidator(objective)
    assert validator.requires_verified_completion()
    with pytest.raises(IntentValidationError):
        validator.validate_tool_calls([call("INV-1002")])
    with pytest.raises(IntentValidationError):
        validator.validate_tool_calls([call(), call("INV-1002")])
    validator.validate_tool_calls([call()])
    validator.record_execution(evidence())
    assert not validator.objective_completed()
    validator.validate_tool_calls([call("INV-1002")])
    validator.record_execution(evidence("INV-1002"))
    assert validator.objective_completed()
    assert "INV-1002" in validator.build_final_response()


def test_paid_invoice_skips_second():
    validator = IntentValidator("Retrieve invoice INV-1003. If it is unpaid, retrieve INV-1002.")
    validator.validate_tool_calls([call("INV-1003")])
    validator.record_execution(evidence("INV-1003", "PAID"))
    assert validator.objective_completed()
    with pytest.raises(IntentValidationError):
        validator.validate_tool_calls([call("INV-1002")])
    assert "was not retrieved" in validator.build_final_response()


@pytest.mark.parametrize("field,value", [
    ("supplier", None), ("amount", "75000"), ("amount", -1),
    ("amount", True), ("currency", "USD"), ("status", "UNKNOWN"),
])
def test_invalid_evidence(field, value):
    validator = IntentValidator("Retrieve INV-1001")
    batch = evidence()
    batch.results[0].output["invoice"][field] = value
    with pytest.raises(IntentValidationError):
        validator.record_execution(batch)
    assert not validator.objective_completed()


@pytest.mark.parametrize("output", [None, {}, {"invoice": "invalid"}])
def test_missing_evidence(output):
    batch = evidence()
    batch.results[0].output = output
    with pytest.raises(IntentValidationError):
        IntentValidator("Retrieve INV-1001").record_execution(batch)


def test_mismatched_evidence():
    batch = evidence()
    batch.results[0].output["invoice"]["invoice_id"] = "INV-1002"
    with pytest.raises(IntentValidationError):
        IntentValidator("Retrieve INV-1001").record_execution(batch)


def test_unexecuted_evidence_does_not_complete():
    batch = evidence()
    batch.results[0].execution_performed = False
    validator = IntentValidator("Retrieve INV-1001")
    validator.record_execution(batch)
    assert not validator.objective_completed()


def test_non_invoice_result_ignored():
    batch = evidence()
    batch.results[0].tool_name = "read_employee"
    validator = IntentValidator("Retrieve INV-1001")
    validator.record_execution(batch)
    assert not validator.objective_completed()
