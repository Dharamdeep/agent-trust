import streamlit as st

from dashboard.api_client import (
    APIError,
    evaluate_ai_request
)


def show_ai_playground():

    st.title("AI Agent Playground")

    st.caption(
        "Convert natural-language business "
        "instructions into governed AI actions."
    )

    st.info(
        "Local AI demonstration. "
        "No real financial transactions "
        "or business actions are executed."
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "AI Provider",
        "Ollama"
    )

    c2.metric(
        "AI API Cost",
        "₹0"
    )

    st.divider()

    with st.form("ai_governance_form"):

        prompt = st.text_area(
            "Business Instruction",
            placeholder=(
                "Release a supplier payment "
                "of 2.5 lakh rupees."
            ),
            height=150,
            max_chars=2000
        )

        submitted = st.form_submit_button(
            "Evaluate AI Request"
        )

    if not submitted:
        return

    if not prompt.strip():

        st.warning(
            "Please enter a business instruction."
        )

        return

    try:

        with st.spinner(
            "Interpreting and validating "
            "your business instruction..."
        ):

            result = evaluate_ai_request(
                prompt.strip()
            )

    except APIError as error:

        st.error(
            "AI request could not be evaluated."
        )

        st.write(str(error))

        return

    proposal = result["proposal"]

    governance = result["governance"]

    st.divider()

    st.subheader("AI Inference Details")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Foundation Model",
        result["model"]
    )

    c2.metric(
        "Inference Time",
        f"{result['inference_time_seconds']}s"
    )

    c3.metric(
        "Assigned Agent",
        result["agent_id"]
    )

    st.divider()

    st.subheader("AI Action Proposal")

    st.json(proposal)

    if proposal["amount"] is not None:

        st.metric(
            "Proposed Payment Amount",
            f"₹{proposal['amount']:,}"
        )

    st.success(
        "Structured proposal validation passed."
    )

    st.caption(
        "Validation does not guarantee that "
        "the AI correctly understood every "
        "aspect of your instruction."
    )

    st.divider()

    st.subheader("Governance Decision")

    decision = governance["decision"]

    if decision == "ALLOW":

        st.success(
            "ALLOW — Action permitted by policy"
        )

    elif decision == "DENY":

        st.error(
            "DENY — Action prohibited by policy"
        )

    elif decision == "APPROVAL_REQUIRED":

        st.warning(
            "APPROVAL REQUIRED — "
            "Human review needed"
        )

        st.info(
            "Open the Approval Centre "
            "to review the request."
        )

    else:

        st.error(
            "Unexpected governance decision."
        )

    st.write(
        "Reason:",
        governance["reason"]
    )

    st.divider()

    st.subheader("Governance Traceability")

    audit_id = governance.get("audit_id")
    approval_id = governance.get("approval_id")

    c1, c2 = st.columns(2)

    c1.metric(
        "Audit ID",
        f"#{audit_id}"
        if audit_id is not None
        else "N/A"
    )

    c2.metric(
        "Approval ID",
        f"#{approval_id}"
        if approval_id is not None
        else "N/A"
    )

    if decision == "APPROVAL_REQUIRED":

        if approval_id is not None:

            st.info(
                f"Open Approval Centre and locate "
                f"Approval ID #{approval_id}."
            )

        else:

            st.warning(
                "Approval ID was not returned "
                "by the backend."
            )

    else:

        st.caption(
            "Human approval is not required "
            "for this governance decision."
        )

    st.caption(
        "Governance evaluation only. "
        "No actual business action was executed."
    )

    with st.expander(
        "View Complete API Response"
    ):

        st.json(result)