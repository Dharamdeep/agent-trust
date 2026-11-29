from src.runtime.evidence_store import (
    EvidenceStore,
    EvidenceStoreError
)

from src.runtime.evidence_schemas import (
    PaymentIntent,
    InvoicePaymentProposal,
    ProvenanceResult
)


class ProvenanceValidator:

    def validate_payment(
        self,
        intent: PaymentIntent | None,
        proposal: InvoicePaymentProposal,
        evidence_store: EvidenceStore
    ):

        # Payment must be explicitly requested.

        if not isinstance(intent, PaymentIntent):

            return ProvenanceResult(
                valid=False,
                reason="Explicit payment intent required"
            )

        if not isinstance(
            proposal,
            InvoicePaymentProposal
        ):

            return ProvenanceResult(
                valid=False,
                reason="Invalid payment proposal"
            )

        # Prevent cross-run evidence usage.

        if intent.run_id != evidence_store.run_id:

            return ProvenanceResult(
                valid=False,
                reason="Run identity mismatch"
            )

        # Prevent cross-agent evidence usage.

        if intent.agent_id != evidence_store.agent_id:

            return ProvenanceResult(
                valid=False,
                reason="Agent identity mismatch"
            )

        # Payment must refer to the authorized invoice.

        if intent.invoice_id != proposal.invoice_id:

            return ProvenanceResult(
                valid=False,
                reason="Payment intent invoice mismatch"
            )

        # Retrieve verified business evidence.

        try:

            evidence = evidence_store.get_invoice(
                proposal.invoice_id
            )

        except EvidenceStoreError:

            return ProvenanceResult(
                valid=False,
                reason="Trusted invoice evidence unavailable"
            )

        # Only unpaid invoices are eligible.

        if evidence.status != "UNPAID":

            return ProvenanceResult(

                valid=False,

                reason="Invoice is already paid",

                evidence_audit_id=evidence.audit_id

            )

        # AI-proposed amount must match evidence.

        if proposal.amount != evidence.amount:

            return ProvenanceResult(

                valid=False,

                reason="Payment amount does not match invoice",

                evidence_audit_id=evidence.audit_id

            )

        if proposal.currency != evidence.currency:

            return ProvenanceResult(

                valid=False,

                reason="Payment currency mismatch",

                evidence_audit_id=evidence.audit_id

            )

        # Prevent repeat proposals within a run.

        if evidence_store.is_payment_reserved(
            proposal.invoice_id
        ):

            return ProvenanceResult(

                valid=False,

                reason="Duplicate payment proposal",

                evidence_audit_id=evidence.audit_id

            )

        return ProvenanceResult(

            valid=True,

            reason="Payment provenance verified",

            evidence_audit_id=evidence.audit_id

        )