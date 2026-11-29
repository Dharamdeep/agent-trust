import json

from src.runtime.payment_schemas import (
    ConditionalPaymentRequest
)

from src.runtime.payment_orchestrator import (
    ConditionalPaymentOrchestrator
)

from src.runtime.evidence_schemas import (
    InvoicePaymentProposal
)


AGENT_ID = "invoice_agent"


def manual_proposal_generator(evidence):

    print("\nVerified invoice details:")

    print("Invoice:", evidence.invoice_id)

    print("Amount:", evidence.amount)

    print("Currency:", evidence.currency)

    print("Status:", evidence.status)

    print(
        "\nYou are acting as the "
        "AI proposal generator."
    )

    invoice_id = input(
        "\nProposed invoice ID: "
    ).strip().upper()

    amount = int(
        input(
            "Proposed payment amount: "
        )
    )

    return InvoicePaymentProposal(

        invoice_id=invoice_id,

        amount=amount,

        currency="INR"

    )


def main():

    print("=" * 60)

    print(
        "AgentTrust - Conditional Payment Orchestrator"
    )

    print("=" * 60)

    print("\nMode: SIMULATION ONLY")

    print("No actual funds will be transferred.")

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

            print("\nExiting demonstration.")

            break

        try:

            authorization = input(

                "Authorize conditional simulated "
                "payment? (yes/no): "

            ).strip().lower()

            if authorization not in ("yes", "no"):

                print("Please enter yes or no.")

                continue


            mode = input(

                "Proposal mode "
                "(auto/manual): "

            ).strip().lower()

            if mode not in ("auto", "manual"):

                print("Invalid proposal mode.")

                continue


            if mode == "manual":

                orchestrator = (
                    ConditionalPaymentOrchestrator(

                        proposal_generator=(
                            manual_proposal_generator
                        )

                    )
                )

            else:

                orchestrator = (
                    ConditionalPaymentOrchestrator()
                )


            request = ConditionalPaymentRequest(

                invoice_id=invoice_id,

                payment_authorized=(
                    authorization == "yes"
                )

            )


            result = orchestrator.run(

                agent_id=AGENT_ID,

                request=request

            )


            print("\nComplete Payment Workflow:")

            print(

                json.dumps(

                    result.model_dump(
                        mode="json"
                    ),

                    indent=4

                )

            )


            print("\nPayment Workflow Summary")

            print("Run ID:", result.run_id)

            print("Invoice:", result.invoice_id)

            print("Status:", result.status)

            print("Reason:", result.reason)

            print(
                "Evidence Audit ID:",
                result.evidence_audit_id
            )

            print(
                "Payment Audit ID:",
                result.payment_audit_id
            )

            print(
                "Approval ID:",
                result.approval_id
            )

            print(
                "Payment execution performed:",
                result.payment_execution_performed
            )

            print(
                "Actual funds transferred:",
                result.actual_funds_transferred
            )


        except ValueError as error:

            print("\nInvalid request:", error)


if __name__ == "__main__":

    main()