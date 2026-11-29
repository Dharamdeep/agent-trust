from pydantic import ValidationError

from src.runtime.evidence_schemas import (
    InvoiceEvidence
)

from src.runtime.execution_schemas import (
    ToolExecutionResult
)


class EvidenceStoreError(Exception):
    pass


class EvidenceStore:

    def __init__(self, run_id, agent_id):

        if not run_id or not agent_id:

            raise EvidenceStoreError(
                "Run and agent identity are required"
            )

        self.run_id = run_id

        self.agent_id = agent_id

        self._invoices = {}

        self._reserved_payments = set()


    def record_invoice(
        self,
        result: ToolExecutionResult
    ):

        # Accept only expected runtime results.

        if not isinstance(
            result,
            ToolExecutionResult
        ):

            raise EvidenceStoreError(
                "Invalid execution result"
            )

        if result.agent_id != self.agent_id:

            raise EvidenceStoreError(
                "Agent identity mismatch"
            )

        # Only successfully executed and authorized
        # invoice retrieval operations are accepted.

        if (
            result.tool_name != "read_invoice"
            or result.governance_decision != "ALLOW"
            or result.status != "EXECUTED"
            or not result.execution_performed
        ):

            raise EvidenceStoreError(
                "Untrusted invoice execution result"
            )

        try:

            invoice = result.output["invoice"]

            if invoice["invoice_id"] != (
                result.arguments["invoice_id"]
            ):

                raise EvidenceStoreError(
                    "Invoice identity mismatch"
                )

            evidence = InvoiceEvidence(

                run_id=self.run_id,

                agent_id=self.agent_id,

                invoice_id=invoice["invoice_id"],

                amount=invoice["amount"],

                currency=invoice["currency"],

                status=invoice["status"],

                source="read_invoice",

                audit_id=result.audit_id

            )

        except (
            KeyError,
            TypeError,
            ValidationError
        ) as error:

            raise EvidenceStoreError(
                "Invalid invoice evidence"
            ) from error

        self._invoices[
            evidence.invoice_id
        ] = evidence

        return evidence


    def get_invoice(self, invoice_id):

        if invoice_id not in self._invoices:

            raise EvidenceStoreError(
                "Trusted invoice evidence not found"
            )

        return self._invoices[invoice_id]


    def list_invoices(self):

        return list(
            self._invoices.values()
        )


    def is_payment_reserved(self, invoice_id):

        return (
            invoice_id in self._reserved_payments
        )


    def reserve_payment(self, invoice_id):

        # Ensure evidence exists.

        self.get_invoice(invoice_id)

        if self.is_payment_reserved(invoice_id):

            raise EvidenceStoreError(
                "Duplicate payment proposal"
            )

        self._reserved_payments.add(
            invoice_id
        )