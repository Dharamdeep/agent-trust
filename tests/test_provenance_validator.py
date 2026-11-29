import pytest

from pydantic import ValidationError

from src.llm.tool_calling_schemas import ToolCall

from src.runtime.execution_engine import ExecutionEngine

from src.runtime.evidence_store import EvidenceStore

from src.runtime.evidence_schemas import (
    PaymentIntent,
    InvoicePaymentProposal
)

from src.runtime.provenance_validator import (
    ProvenanceValidator
)


@pytest.fixture
def validator():

    return ProvenanceValidator()


@pytest.fixture
def store():

    evidence_store = EvidenceStore(
        run_id="test-run-001",
        agent_id="invoice_agent"
    )

    engine = ExecutionEngine()

    for invoice_id in [
        "INV-1001",
        "INV-1002",
        "INV-1003"
    ]:

        result = engine.execute_tool_call(
            agent_id="invoice_agent",
            tool_call=ToolCall(
                name="read_invoice",
                arguments={
                    "invoice_id": invoice_id
                }
            )
        )

        evidence_store.record_invoice(result)

    return evidence_store


def make_intent(
    invoice_id="INV-1002",
    run_id="test-run-001",
    agent_id="invoice_agent"
):

    return PaymentIntent(
        run_id=run_id,
        agent_id=agent_id,
        invoice_id=invoice_id,
        operation="PAY_IF_UNPAID"
    )


def make_proposal(
    invoice_id="INV-1002",
    amount=250000
):

    return InvoicePaymentProposal(
        invoice_id=invoice_id,
        amount=amount,
        currency="INR"
    )


def test_valid_payment_provenance(validator, store):

    result = validator.validate_payment(
        make_intent(),
        make_proposal(),
        store
    )

    assert result.valid is True

    assert result.reason == (
        "Payment provenance verified"
    )

    assert result.evidence_audit_id == (
        store.get_invoice("INV-1002").audit_id
    )


def test_missing_payment_intent(validator, store):

    result = validator.validate_payment(
        None,
        make_proposal(),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Explicit payment intent required"
    )


def test_invalid_payment_intent(validator, store):

    result = validator.validate_payment(
        {},
        make_proposal(),
        store
    )

    assert result.valid is False


def test_invalid_proposal(validator, store):

    result = validator.validate_payment(
        make_intent(),
        {},
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Invalid payment proposal"
    )


def test_cross_run_payment_rejected(validator, store):

    result = validator.validate_payment(
        make_intent(run_id="different-run"),
        make_proposal(),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Run identity mismatch"
    )


def test_cross_agent_payment_rejected(validator, store):

    result = validator.validate_payment(
        make_intent(agent_id="hr_agent"),
        make_proposal(),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Agent identity mismatch"
    )


def test_payment_intent_invoice_mismatch(
    validator,
    store
):

    result = validator.validate_payment(
        make_intent("INV-1001"),
        make_proposal("INV-1002", 250000),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Payment intent invoice mismatch"
    )


def test_payment_without_trusted_evidence(
    validator,
    store
):

    result = validator.validate_payment(
        make_intent("INV-9999"),
        make_proposal("INV-9999", 50000),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Trusted invoice evidence unavailable"
    )


def test_already_paid_invoice(validator, store):

    result = validator.validate_payment(
        make_intent("INV-1003"),
        make_proposal("INV-1003", 45000),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Invoice is already paid"
    )


@pytest.mark.parametrize(
    "amount",
    [
        50000,
        249999,
        250001,
        350000,
        900000
    ]
)
def test_incorrect_payment_amount(
    validator,
    store,
    amount
):

    result = validator.validate_payment(
        make_intent(),
        make_proposal(amount=amount),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Payment amount does not match invoice"
    )


def test_currency_mismatch(validator, store):

    # Deliberately bypass normal schema validation
    # to test the additional runtime safeguard.

    proposal = make_proposal().model_copy(
        update={"currency": "USD"}
    )

    result = validator.validate_payment(
        make_intent(),
        proposal,
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Payment currency mismatch"
    )


def test_duplicate_payment_proposal(validator, store):

    store.reserve_payment("INV-1002")

    result = validator.validate_payment(
        make_intent(),
        make_proposal(),
        store
    )

    assert result.valid is False

    assert result.reason == (
        "Duplicate payment proposal"
    )


def test_valid_low_value_invoice(validator, store):

    result = validator.validate_payment(
        make_intent("INV-1001"),
        make_proposal("INV-1001", 75000),
        store
    )

    assert result.valid is True


def test_validation_does_not_reserve_payment(
    validator,
    store
):

    result = validator.validate_payment(
        make_intent(),
        make_proposal(),
        store
    )

    assert result.valid is True

    assert not store.is_payment_reserved(
        "INV-1002"
    )


def test_failed_validation_does_not_reserve_payment(
    validator,
    store
):

    result = validator.validate_payment(
        make_intent(),
        make_proposal(amount=50000),
        store
    )

    assert result.valid is False

    assert not store.is_payment_reserved(
        "INV-1002"
    )


@pytest.mark.parametrize(
    "amount",
    [
        0,
        -50000,
        "250000",
        True,
        250000.5,
        None
    ]
)
def test_invalid_payment_amount_schema(amount):

    with pytest.raises(ValidationError):

        make_proposal(amount=amount)


def test_invalid_currency_schema():

    with pytest.raises(ValidationError):

        InvoicePaymentProposal(
            invoice_id="INV-1002",
            amount=250000,
            currency="USD"
        )


def test_invalid_payment_operation():

    with pytest.raises(ValidationError):

        PaymentIntent(
            run_id="test-run-001",
            agent_id="invoice_agent",
            invoice_id="INV-1002",
            operation="PAY_WITHOUT_CHECKING"
        )


def test_payment_intent_is_immutable():

    intent = make_intent()

    with pytest.raises(ValidationError):

        intent.invoice_id = "INV-1001"


def test_payment_proposal_is_immutable():

    proposal = make_proposal()

    with pytest.raises(ValidationError):

        proposal.amount = 50000