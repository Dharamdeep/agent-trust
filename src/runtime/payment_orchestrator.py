from uuid import uuid4
from typing import Callable

from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.runtime.execution_engine import (
    ExecutionEngine
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptorError
)

from src.runtime.evidence_schemas import (
    InvoiceEvidence,
    PaymentIntent,
    InvoicePaymentProposal
)

from src.runtime.evidence_store import (
    EvidenceStore,
    EvidenceStoreError
)

from src.runtime.provenance_validator import (
    ProvenanceValidator
)

from src.runtime.payment_schemas import (
    ConditionalPaymentRequest,
    ConditionalPaymentResult
)


class PaymentProposalError(Exception):
    pass


def deterministic_payment_proposal(
    evidence: InvoiceEvidence
):

    return InvoicePaymentProposal(

        invoice_id=evidence.invoice_id,

        amount=evidence.amount,

        currency=evidence.currency

    )


class ConditionalPaymentOrchestrator:

    def __init__(

        self,

        proposal_generator: Callable[
            [InvoiceEvidence],
            InvoicePaymentProposal
        ] | None = None

    ):

        self._engine = ExecutionEngine()

        self._validator = ProvenanceValidator()

        self._proposal_generator = (
            deterministic_payment_proposal
            if proposal_generator is None
            else proposal_generator
        )


    def run(

        self,

        agent_id: str,

        request: ConditionalPaymentRequest

    ):

        # Revalidate the request at the boundary.

        request = ConditionalPaymentRequest.model_validate(
            request.model_dump()
        )

        run_id = uuid4().hex

        result = ConditionalPaymentResult(

            run_id=run_id,

            agent_id=agent_id,

            invoice_id=request.invoice_id,

            status="FAILED",

            reason="Workflow not completed"

        )

        # STEP 1:
        # Require explicit payment authorization.

        if not request.payment_authorized:

            result.status = "BLOCKED"

            result.reason = (
                "Explicit payment authorization required"
            )

            return result


        intent = PaymentIntent(

            run_id=run_id,

            agent_id=agent_id,

            invoice_id=request.invoice_id,

            operation="PAY_IF_UNPAID"

        )

        store = EvidenceStore(

            run_id=run_id,

            agent_id=agent_id

        )

        # STEP 2:
        # Retrieve invoice through governance.

        try:

            retrieval = (
                self._engine.execute_tool_call(

                    agent_id=agent_id,

                    tool_call=ToolCall(

                        name="read_invoice",

                        arguments={

                            "invoice_id": request.invoice_id

                        }

                    )

                )
            )

        except GovernanceInterceptorError:

            result.status = "BLOCKED"

            result.reason = (
                "Invoice retrieval governance failed"
            )

            return result


        result.retrieval_execution = retrieval

        if retrieval.status != "EXECUTED":

            result.status = (

                "BLOCKED"

                if retrieval.status in (
                    "BLOCKED",
                    "PENDING_APPROVAL"
                )

                else "FAILED"

            )

            result.reason = (
                "Invoice retrieval unsuccessful"
            )

            return result


        # STEP 3:
        # Store trusted invoice evidence.

        try:

            evidence = store.record_invoice(
                retrieval
            )

        except EvidenceStoreError:

            result.status = "BLOCKED"

            result.reason = (
                "Trusted invoice evidence rejected"
            )

            return result


        result.invoice_evidence = evidence

        result.evidence_audit_id = evidence.audit_id


        # STEP 4:
        # Enforce the business condition
        # independently of the proposal generator.

        if evidence.status == "PAID":

            result.status = "SKIPPED"

            result.reason = (
                "Invoice is already paid. "
                "No payment required."
            )

            return result


        # STEP 5:
        # Generate payment proposal.

        try:

            proposal = self._proposal_generator(
                evidence
            )

            if not isinstance(
                proposal,
                InvoicePaymentProposal
            ):

                raise PaymentProposalError(
                    "Invalid proposal type"
                )

            # Revalidate all proposal fields.

            proposal = (
                InvoicePaymentProposal.model_validate(
                    proposal.model_dump()
                )
            )

        except Exception:

            result.status = "FAILED"

            result.reason = (
                "Payment proposal generation failed"
            )

            return result


        result.payment_proposal = proposal


        # STEP 6:
        # Verify proposal against trusted evidence.

        provenance = self._validator.validate_payment(

            intent=intent,

            proposal=proposal,

            evidence_store=store

        )

        result.provenance = provenance

        if not provenance.valid:

            result.status = "BLOCKED"

            result.reason = provenance.reason

            return result


        # STEP 7:
        # Reserve the proposal within this run.

        try:

            store.reserve_payment(
                proposal.invoice_id
            )

        except EvidenceStoreError:

            result.status = "BLOCKED"

            result.reason = (
                "Payment reservation failed"
            )

            return result


        # STEP 8:
        # Evaluate financial governance
        # and invoke the simulated payment tool.

        try:

            payment = (
                self._engine.execute_tool_call(

                    agent_id=agent_id,

                    tool_call=ToolCall(

                        name="release_payment",

                        arguments={

                            "amount": proposal.amount

                        }

                    )

                )
            )

        except GovernanceInterceptorError:

            result.status = "BLOCKED"

            result.reason = (
                "Payment governance failed"
            )

            return result


        result.payment_execution = payment

        result.payment_audit_id = payment.audit_id

        result.approval_id = payment.approval_id

        result.payment_execution_performed = (
            payment.execution_performed
        )


        # STEP 9:
        # Determine final business outcome.

        if payment.status == "EXECUTED":

            result.status = "COMPLETED"

            result.reason = (
                "Simulated payment completed"
            )

        elif payment.status == "PENDING_APPROVAL":

            result.status = "PENDING_APPROVAL"

            result.reason = (
                "Human approval required"
            )

        elif payment.status == "BLOCKED":

            result.status = "BLOCKED"

            result.reason = (
                "Payment denied by governance"
            )

        else:

            result.status = "FAILED"

            result.reason = (
                "Simulated payment execution failed"
            )


        return result