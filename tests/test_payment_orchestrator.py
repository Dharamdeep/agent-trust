import pytest

from unittest.mock import Mock

from pydantic import ValidationError

from src.runtime.payment_schemas import (
    ConditionalPaymentRequest
)

from src.runtime.payment_orchestrator import (
    ConditionalPaymentOrchestrator,
    deterministic_payment_proposal,
    PaymentProposalError
)

from src.runtime.evidence_schemas import (
    InvoicePaymentProposal
)

from src.runtime.evidence_store import (
    EvidenceStoreError
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptorError
)

from src.runtime.execution_schemas import (
    ToolExecutionResult
)

from src.approval_manager import (
    get_approvals
)

from src.audit_logger import (
    get_audit_logs
)


@pytest.fixture
def orchestrator():

    return ConditionalPaymentOrchestrator()


def make_request(
    invoice_id="INV-1001",
    authorized=True
):

    return ConditionalPaymentRequest(

        invoice_id=invoice_id,

        payment_authorized=authorized

    )


def test_successful_simulated_payment(
    orchestrator
):

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1001")

    )

    assert result.status == "COMPLETED"

    assert result.provenance.valid is True

    assert result.payment_execution_performed is True

    assert result.actual_funds_transferred is False

    assert result.payment_execution.output[
        "amount"
    ] == 75000

    assert result.payment_execution.output[
        "actual_funds_transferred"
    ] is False


def test_high_value_payment_requires_approval(
    orchestrator
):

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1002")

    )

    assert result.status == "PENDING_APPROVAL"

    assert result.approval_id is not None

    assert result.payment_execution_performed is False

    assert result.provenance.valid is True


def test_linked_approval_record(
    orchestrator
):

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1002")

    )

    approvals = get_approvals()

    matching = [

        item for item in approvals

        if item["id"] == result.approval_id

    ]

    assert len(matching) == 1

    assert matching[0]["audit_id"] == (
        result.payment_audit_id
    )

    assert matching[0]["status"] == "PENDING"

    assert matching[0]["amount"] == 250000


def test_evidence_and_payment_audit_records(
    orchestrator
):

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1002")

    )

    assert result.evidence_audit_id is not None

    assert result.payment_audit_id is not None

    assert result.evidence_audit_id != (
        result.payment_audit_id
    )

    logs = {

        item["id"]: item

        for item in get_audit_logs(1000)

    }

    assert logs[result.evidence_audit_id][
        "action"
    ] == "read_invoice"

    assert logs[result.payment_audit_id][
        "action"
    ] == "release_payment"


def test_paid_invoice_skipped():

    generator = Mock()

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1003")

    )

    assert result.status == "SKIPPED"

    assert result.payment_proposal is None

    assert result.payment_execution is None

    assert result.payment_audit_id is None

    assert result.approval_id is None

    assert result.payment_execution_performed is False

    generator.assert_not_called()


def test_missing_authorization():

    generator = Mock()

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    orchestrator._engine = Mock()

    result = orchestrator.run(

        "invoice_agent",

        make_request(
            authorized=False
        )

    )

    assert result.status == "BLOCKED"

    assert result.evidence_audit_id is None

    generator.assert_not_called()

    orchestrator._engine.execute_tool_call.assert_not_called()


def test_unknown_invoice(orchestrator):

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-9999")

    )

    assert result.status == "FAILED"

    assert result.payment_execution is None

    assert result.payment_execution_performed is False


def test_unknown_agent(orchestrator):

    result = orchestrator.run(

        "unknown_agent",

        make_request()

    )

    assert result.status == "BLOCKED"

    assert result.payment_execution is None


@pytest.mark.parametrize(
    "amount",
    [50000, 249999, 250001, 900000]
)
def test_incorrect_payment_amount(amount):

    generator = Mock(

        return_value=InvoicePaymentProposal(

            invoice_id="INV-1002",

            amount=amount,

            currency="INR"

        )

    )

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    before = len(get_audit_logs(1000))

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1002")

    )

    assert result.status == "BLOCKED"

    assert result.provenance.valid is False

    assert result.reason == (
        "Payment amount does not match invoice"
    )

    assert result.payment_audit_id is None

    assert result.payment_execution is None

    after = len(get_audit_logs(1000))

    # Only the invoice retrieval is audited.

    assert after == before + 1


def test_wrong_invoice_proposal():

    generator = Mock(

        return_value=InvoicePaymentProposal(

            invoice_id="INV-1001",

            amount=250000,

            currency="INR"

        )

    )

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request("INV-1002")

    )

    assert result.status == "BLOCKED"

    assert result.reason == (
        "Payment intent invoice mismatch"
    )

    assert result.payment_execution is None


def test_invalid_proposal_type():

    generator = Mock(

        return_value={

            "invoice_id": "INV-1001",

            "amount": 75000

        }

    )

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "FAILED"

    assert result.payment_execution is None


def test_invalid_proposal_fields():

    valid = InvoicePaymentProposal(

        invoice_id="INV-1001",

        amount=75000,

        currency="INR"

    )

    invalid = valid.model_copy(

        update={"amount": True}

    )

    orchestrator = (
        ConditionalPaymentOrchestrator(

            proposal_generator=Mock(
                return_value=invalid
            )

        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "FAILED"

    assert result.payment_execution is None


def test_proposal_generator_failure():

    generator = Mock(

        side_effect=PaymentProposalError(
            "Provider unavailable"
        )

    )

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "FAILED"

    assert result.reason == (
        "Payment proposal generation failed"
    )


def test_retrieval_governance_failure(
    orchestrator
):

    orchestrator._engine = Mock()

    orchestrator._engine.execute_tool_call.side_effect = (
        GovernanceInterceptorError(
            "Storage unavailable"
        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "BLOCKED"

    assert result.reason == (
        "Invoice retrieval governance failed"
    )


def test_evidence_recording_failure(
    orchestrator,
    monkeypatch
):

    monkeypatch.setattr(

        "src.runtime.payment_orchestrator."
        "EvidenceStore.record_invoice",

        Mock(
            side_effect=EvidenceStoreError(
                "Evidence rejected"
            )
        )

    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "BLOCKED"

    assert result.reason == (
        "Trusted invoice evidence rejected"
    )

    assert result.payment_execution is None


def test_payment_reservation_failure(
    orchestrator,
    monkeypatch
):

    monkeypatch.setattr(

        "src.runtime.payment_orchestrator."
        "EvidenceStore.reserve_payment",

        Mock(
            side_effect=EvidenceStoreError(
                "Duplicate proposal"
            )
        )

    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "BLOCKED"

    assert result.reason == (
        "Payment reservation failed"
    )

    assert result.payment_execution is None


def test_payment_governance_failure(
    orchestrator
):

    real_engine = orchestrator._engine

    def execute(agent_id, tool_call):

        if tool_call.name == "release_payment":

            raise GovernanceInterceptorError(
                "Storage unavailable"
            )

        return real_engine.execute_tool_call(
            agent_id,
            tool_call
        )

    orchestrator._engine = Mock()

    orchestrator._engine.execute_tool_call.side_effect = (
        execute
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == "BLOCKED"

    assert result.reason == (
        "Payment governance failed"
    )


@pytest.mark.parametrize(

    "execution_status, decision, expected_status",

    [

        ("BLOCKED", "DENY", "BLOCKED"),

        ("FAILED", "ALLOW", "FAILED")

    ]

)
def test_payment_execution_outcomes(

    orchestrator,

    execution_status,

    decision,

    expected_status

):

    real_engine = orchestrator._engine

    def execute(agent_id, tool_call):

        if tool_call.name == "release_payment":

            return ToolExecutionResult(

                agent_id=agent_id,

                tool_name="release_payment",

                arguments=tool_call.arguments,

                governance_decision=decision,

                audit_id=999,

                status=execution_status,

                execution_performed=(
                    execution_status == "FAILED"
                )

            )

        return real_engine.execute_tool_call(

            agent_id,

            tool_call

        )


    orchestrator._engine = Mock()

    orchestrator._engine.execute_tool_call.side_effect = (
        execute
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    assert result.status == expected_status

    assert result.actual_funds_transferred is False


def test_generator_receives_trusted_evidence():

    generator = Mock(

        side_effect=deterministic_payment_proposal

    )

    orchestrator = (
        ConditionalPaymentOrchestrator(
            proposal_generator=generator
        )
    )

    result = orchestrator.run(

        "invoice_agent",

        make_request()

    )

    generator.assert_called_once_with(
        result.invoice_evidence
    )

    assert result.invoice_evidence.amount == 75000

    assert result.invoice_evidence.status == "UNPAID"


def test_unique_run_ids(orchestrator):

    first = orchestrator.run(

        "invoice_agent",

        make_request("INV-1003")

    )

    second = orchestrator.run(

        "invoice_agent",

        make_request("INV-1003")

    )

    assert first.run_id != second.run_id


@pytest.mark.parametrize(

    "invoice_id",

    ["", "1001", "EMP-101", "INV-ABC", "inv-1001"]

)
def test_invalid_invoice_id(invoice_id):

    with pytest.raises(ValidationError):

        make_request(invoice_id)


@pytest.mark.parametrize(

    "authorization",

    ["yes", 1, None]

)
def test_invalid_authorization_type(
    authorization
):

    with pytest.raises(ValidationError):

        make_request(
            authorized=authorization
        )


def test_request_is_immutable():

    request = make_request()

    with pytest.raises(ValidationError):

        request.payment_authorized = False


def test_modified_request_rejected(
    orchestrator
):

    request = make_request().model_copy(

        update={"payment_authorized": "yes"}

    )

    with pytest.raises(ValidationError):

        orchestrator.run(

            "invoice_agent",

            request

        )