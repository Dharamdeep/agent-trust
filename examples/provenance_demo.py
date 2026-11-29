import json

from uuid import uuid4

from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.runtime.execution_engine import (
    ExecutionEngine
)

from src.runtime.evidence_store import (
    EvidenceStore,
    EvidenceStoreError
)

from src.runtime.evidence_schemas import (
    PaymentIntent,
    InvoicePaymentProposal
)

from src.runtime.provenance_validator import (
    ProvenanceValidator
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptorError
)


AGENT_ID = "invoice_agent"


def main():

    engine = ExecutionEngine()

    validator = ProvenanceValidator()

    print("=" * 60)

    print(
        "AgentTrust - Trusted Data Provenance"
    )

    print("=" * 60)

    print("\nMode: VALIDATION ONLY")

    print("No payment will be executed.")

    print("\nAvailable invoices:")

    print("INV-1001 - UNPAID - INR 75000")
    print("INV-1002 - UNPAID - INR 250000")
    print("INV-1003 - PAID   - INR 45000")

    print("\nType 'exit' to stop.")

    while True:

        invoice_id = input(
            "\nEnter invoice ID: "
        ).strip().upper()

        if invoice_id == "EXIT":

            break

        try:

            run_id = uuid4().hex

            store = EvidenceStore(
                run_id=run_id,
                agent_id=AGENT_ID
            )

            execution = engine.execute_tool_call(

                agent_id=AGENT_ID,

                tool_call=ToolCall(
                    name="read_invoice",
                    arguments={
                        "invoice_id": invoice_id
                    }
                )

            )

            evidence = store.record_invoice(
                execution
            )

            print("\nTrusted Invoice Evidence:")

            print(
                json.dumps(
                    evidence.model_dump(),
                    indent=4
                )
            )

            confirmation = input(
                "\nDo you explicitly authorize "
                "a payment proposal for this "
                "invoice if unpaid? (yes/no): "
            ).strip().lower()

            intent = None

            if confirmation == "yes":

                intent = PaymentIntent(
                    run_id=run_id,
                    agent_id=AGENT_ID,
                    invoice_id=invoice_id,
                    operation="PAY_IF_UNPAID"
                )

            amount = int(
                input(
                    "\nEnter proposed payment amount: "
                )
            )

            proposal = InvoicePaymentProposal(

                invoice_id=invoice_id,

                amount=amount,

                currency="INR"

            )

            result = validator.validate_payment(

                intent=intent,

                proposal=proposal,

                evidence_store=store

            )

            print("\nProvenance Validation:")

            print(
                json.dumps(
                    result.model_dump(),
                    indent=4
                )
            )

            if result.valid:

                print(
                    "\nProvenance verified. "
                    "Eligible for financial "
                    "governance evaluation."
                )

                store.reserve_payment(
                    invoice_id
                )

                # Deliberately attempt to validate
                # the same proposal again.

                duplicate = (
                    validator.validate_payment(
                        intent=intent,
                        proposal=proposal,
                        evidence_store=store
                    )
                )

                print("\nDuplicate Proposal Check:")

                print(
                    json.dumps(
                        duplicate.model_dump(),
                        indent=4
                    )
                )

            else:

                print("\nPayment proposal blocked.")

        except (
            ValueError,
            EvidenceStoreError,
            GovernanceInterceptorError
        ) as error:

            print("\nRequest rejected:", error)

        print("\nPayment execution performed: False")


if __name__ == "__main__":

    main()