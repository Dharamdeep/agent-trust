import pytest

from pydantic import ValidationError

from src.llm.tool_calling_schemas import ToolCall

from src.runtime.execution_engine import ExecutionEngine

from src.runtime.evidence_store import (
    EvidenceStore,
    EvidenceStoreError
)

from src.runtime.evidence_schemas import InvoiceEvidence


@pytest.fixture
def store():

    return EvidenceStore(
        run_id="test-run-001",
        agent_id="invoice_agent"
    )


@pytest.fixture
def invoice_result():

    return ExecutionEngine().execute_tool_call(
        agent_id="invoice_agent",
        tool_call=ToolCall(
            name="read_invoice",
            arguments={
                "invoice_id": "INV-1002"
            }
        )
    )


def test_create_evidence_store(store):

    assert store.run_id == "test-run-001"
    assert store.agent_id == "invoice_agent"
    assert store.list_invoices() == []


@pytest.mark.parametrize(
    "run_id, agent_id",
    [
        ("", "invoice_agent"),
        ("test-run", ""),
        (None, "invoice_agent"),
        ("test-run", None)
    ]
)
def test_missing_store_identity(run_id, agent_id):

    with pytest.raises(EvidenceStoreError):

        EvidenceStore(run_id, agent_id)


def test_record_trusted_invoice(store, invoice_result):

    evidence = store.record_invoice(invoice_result)

    assert evidence.invoice_id == "INV-1002"
    assert evidence.amount == 250000
    assert evidence.status == "UNPAID"
    assert evidence.currency == "INR"
    assert evidence.source == "read_invoice"
    assert evidence.agent_id == "invoice_agent"
    assert evidence.run_id == store.run_id
    assert evidence.audit_id == invoice_result.audit_id


def test_retrieve_stored_evidence(store, invoice_result):

    original = store.record_invoice(invoice_result)

    retrieved = store.get_invoice("INV-1002")

    assert retrieved == original


def test_list_invoice_evidence(store, invoice_result):

    evidence = store.record_invoice(invoice_result)

    assert store.list_invoices() == [evidence]


def test_unknown_invoice_evidence(store):

    with pytest.raises(
        EvidenceStoreError,
        match="Trusted invoice evidence not found"
    ):

        store.get_invoice("INV-9999")


def test_invalid_execution_result(store):

    with pytest.raises(
        EvidenceStoreError,
        match="Invalid execution result"
    ):

        store.record_invoice({})


def test_agent_identity_mismatch(store, invoice_result):

    result = invoice_result.model_copy(
        update={"agent_id": "hr_agent"}
    )

    with pytest.raises(
        EvidenceStoreError,
        match="Agent identity mismatch"
    ):

        store.record_invoice(result)


@pytest.mark.parametrize(
    "changes",
    [
        {"tool_name": "read_employee"},
        {"governance_decision": "DENY"},
        {"governance_decision": "APPROVAL_REQUIRED"},
        {"status": "FAILED"},
        {"status": "BLOCKED"},
        {"execution_performed": False}
    ]
)
def test_untrusted_execution_results(
    store,
    invoice_result,
    changes
):

    result = invoice_result.model_copy(
        update=changes
    )

    with pytest.raises(
        EvidenceStoreError,
        match="Untrusted invoice execution result"
    ):

        store.record_invoice(result)

    assert store.list_invoices() == []


def test_invoice_identity_mismatch(store, invoice_result):

    result = invoice_result.model_copy(
        update={
            "arguments": {
                "invoice_id": "INV-1001"
            }
        }
    )

    with pytest.raises(
        EvidenceStoreError,
        match="Invoice identity mismatch"
    ):

        store.record_invoice(result)


@pytest.mark.parametrize(
    "output",
    [
        None,
        {},
        {"invoice": {}},
        {
            "invoice": {
                "invoice_id": "INV-1002",
                "amount": "250000",
                "currency": "INR",
                "status": "UNPAID"
            }
        },
        {
            "invoice": {
                "invoice_id": "INV-1002",
                "amount": 0,
                "currency": "INR",
                "status": "UNPAID"
            }
        },
        {
            "invoice": {
                "invoice_id": "INV-1002",
                "amount": 250000,
                "currency": "USD",
                "status": "UNPAID"
            }
        },
        {
            "invoice": {
                "invoice_id": "INV-1002",
                "amount": 250000,
                "currency": "INR",
                "status": "UNKNOWN"
            }
        }
    ]
)
def test_invalid_invoice_evidence(
    store,
    invoice_result,
    output
):

    result = invoice_result.model_copy(
        update={"output": output}
    )

    with pytest.raises(
        EvidenceStoreError,
        match="Invalid invoice evidence"
    ):

        store.record_invoice(result)


def test_evidence_is_immutable(store, invoice_result):

    evidence = store.record_invoice(invoice_result)

    with pytest.raises(ValidationError):

        evidence.amount = 50000


def test_evidence_independent_of_tool_output(
    store,
    invoice_result
):

    evidence = store.record_invoice(invoice_result)

    invoice_result.output["invoice"]["amount"] = 1

    assert evidence.amount == 250000


def test_reserve_payment(store, invoice_result):

    store.record_invoice(invoice_result)

    assert not store.is_payment_reserved("INV-1002")

    store.reserve_payment("INV-1002")

    assert store.is_payment_reserved("INV-1002")


def test_duplicate_payment_reservation(
    store,
    invoice_result
):

    store.record_invoice(invoice_result)

    store.reserve_payment("INV-1002")

    with pytest.raises(
        EvidenceStoreError,
        match="Duplicate payment proposal"
    ):

        store.reserve_payment("INV-1002")


def test_reservation_without_evidence(store):

    with pytest.raises(EvidenceStoreError):

        store.reserve_payment("INV-9999")


def test_evidence_isolation_between_stores(
    store,
    invoice_result
):

    store.record_invoice(invoice_result)

    another_store = EvidenceStore(
        run_id="another-run",
        agent_id="invoice_agent"
    )

    assert another_store.list_invoices() == []


def test_paid_invoice_evidence(store):

    result = ExecutionEngine().execute_tool_call(
        agent_id="invoice_agent",
        tool_call=ToolCall(
            name="read_invoice",
            arguments={
                "invoice_id": "INV-1003"
            }
        )
    )

    evidence = store.record_invoice(result)

    assert evidence.status == "PAID"
    assert evidence.amount == 45000