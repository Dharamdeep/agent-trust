
import json

import streamlit as st

from dashboard.api_client import (
    APIError,
    run_conditional_payment
)


INVOICES = {
    "INV-1001": "INV-1001 | INR 75,000 | UNPAID",
    "INV-1002": "INV-1002 | INR 250,000 | UNPAID",
    "INV-1003": "INV-1003 | INR 45,000 | PAID"
}


def show_payment_studio():

    st.title("Governed Payment Studio")

    st.caption(
        "Evidence-based conditional payment orchestration "
        "with deterministic financial governance."
    )

    st.warning(
        "SIMULATION ONLY. "
        "No actual funds will be transferred."
    )

    with st.form("conditional_payment_form"):

        invoice_id = st.selectbox(
            "Select Invoice",
            options=list(INVOICES.keys()),
            format_func=lambda value: INVOICES[value]
        )

        authorized = st.checkbox(
            "I explicitly authorize a conditional "
            "simulated payment if this invoice is unpaid.",
            value=False
        )

        submitted = st.form_submit_button(
            "Run Governed Payment",
            use_container_width=True
        )

    if submitted:

        st.session_state.pop(
            "payment_studio_result",
            None
        )

        try:

            with st.spinner(
                "Validating invoice and payment governance..."
            ):

                result = run_conditional_payment(
                    invoice_id,
                    authorized
                )

            st.session_state[
                "payment_studio_result"
            ] = result

        except APIError as error:

            st.error(str(error))
            return

    result = st.session_state.get(
        "payment_studio_result"
    )

    if result is None:

        st.markdown("### Available demonstration scenarios")

        st.table([
            {
                "Invoice": "INV-1001",
                "Amount": "INR 75,000",
                "Expected outcome": "Simulated execution"
            },
            {
                "Invoice": "INV-1002",
                "Amount": "INR 250,000",
                "Expected outcome": "Human approval"
            },
            {
                "Invoice": "INV-1003",
                "Amount": "INR 45,000",
                "Expected outcome": "Already paid - skip"
            }
        ])

        return

    st.divider()

    st.subheader("Payment Workflow Result")

    status = result.get("status", "UNKNOWN")

    reason = result.get("reason", "")

    if status == "COMPLETED":

        st.success(f"{status}: {reason}")

    elif status == "PENDING_APPROVAL":

        st.warning(f"{status}: {reason}")

    elif status == "SKIPPED":

        st.info(f"{status}: {reason}")

    else:

        st.error(f"{status}: {reason}")

    st.caption(
        f"Run ID: {result.get('run_id', 'N/A')}"
    )

    evidence = result.get("invoice_evidence")

    if evidence:

        st.subheader("Trusted Invoice Evidence")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Invoice",
            evidence.get("invoice_id", "N/A")
        )

        amount = evidence.get("amount")

        col2.metric(
            "Invoice Amount",
            f"INR {amount:,}"
            if amount is not None
            else "N/A"
        )

        col3.metric(
            "Invoice Status",
            evidence.get("status", "N/A")
        )

        with st.expander("View trusted evidence"):

            st.json(evidence)

    proposal = result.get("payment_proposal")

    if proposal:

        st.subheader("Payment Proposal")

        st.json(proposal)

    provenance = result.get("provenance")

    if provenance:

        st.subheader("Provenance Validation")

        if provenance.get("valid") is True:

            st.success(
                provenance.get(
                    "reason",
                    "Provenance verified"
                )
            )

        else:

            st.error(
                provenance.get(
                    "reason",
                    "Provenance rejected"
                )
            )

    payment = result.get("payment_execution")

    if payment:

        st.subheader("Financial Governance")

        st.write(
            "Decision:",
            payment.get(
                "governance_decision",
                "N/A"
            )
        )

        with st.expander(
            "View governance and execution details"
        ):

            st.json(payment)

    st.subheader("Audit and Approval Traceability")

    col1, col2, col3 = st.columns(3)

    evidence_id = result.get("evidence_audit_id")
    payment_id = result.get("payment_audit_id")
    approval_id = result.get("approval_id")

    col1.metric(
        "Evidence Audit ID",
        evidence_id
        if evidence_id is not None
        else "N/A"
    )

    col2.metric(
        "Payment Audit ID",
        payment_id
        if payment_id is not None
        else "N/A"
    )

    col3.metric(
        "Approval ID",
        approval_id
        if approval_id is not None
        else "N/A"
    )

    if status == "PENDING_APPROVAL":

        st.info(
            f"Open Approval Centre and locate "
            f"Approval ID #{approval_id}. "
            "Approval review does not automatically "
            "resume payment execution."
        )

    col1, col2 = st.columns(2)

    col1.metric(
        "Simulated Payment Executed",
        "Yes"
        if result.get("payment_execution_performed")
        else "No"
    )

    funds = result.get("actual_funds_transferred")

    col2.metric(
        "Actual Funds Transferred",
        "No" if funds is False
        else "Yes" if funds is True
        else "Unknown"
    )

    with st.expander("Complete API response"):

        st.json(result)

    st.download_button(
        "Download Payment Trace",
        data=json.dumps(result, indent=2),
        file_name="payment_execution_trace.json",
        mime="application/json"
    )
