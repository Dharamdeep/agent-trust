import pandas as pd
import streamlit as st

from api_client import (
    APIError,
    get_health,
    get_audit_logs,
    get_approvals,
    evaluate_request,
    review_request
)


# -----------------------------------
# Application configuration
# -----------------------------------

st.set_page_config(
    page_title="AgentTrust",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# -----------------------------------
# Sidebar navigation
# -----------------------------------

st.sidebar.title("🛡️ AgentTrust")

st.sidebar.caption(
    "AI Agent Governance Platform"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Policy Playground",
        "Approval Centre",
        "Audit Explorer"
    ]
)

st.sidebar.divider()

try:

    health = get_health()

    if health.get("status") == "healthy":
        st.sidebar.success("Backend API reachable")
    else:
        st.sidebar.warning("Unexpected health status")

except APIError as error:

    st.sidebar.error("Backend API unavailable")

    st.error(str(error))

    st.info(
        "Start the FastAPI server on port 8001."
    )

    st.stop()

st.sidebar.caption("AgentTrust Dashboard v0.4.0")

st.sidebar.caption(
    "Local development prototype"
)

if st.sidebar.button("Refresh data"):
    st.rerun()


# -----------------------------------
# PAGE 1: Executive Overview
# -----------------------------------

def show_overview():

    st.title("Governance Overview")

    st.caption(
        "Monitor AI agent decisions and approval activity."
    )

    logs = get_audit_logs()
    approvals = get_approvals()

    total = len(logs)

    allowed = sum(
        log["decision"] == "ALLOW"
        for log in logs
    )

    denied = sum(
        log["decision"] == "DENY"
        for log in logs
    )

    review_required = sum(
        log["decision"] == "APPROVAL_REQUIRED"
        for log in logs
    )

    pending = sum(
        item["status"] == "PENDING"
        for item in approvals
    )

    st.caption(
        "Decision metrics cover the latest 1,000 audit records."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Requests", total)
    c2.metric("Allowed", allowed)
    c3.metric("Approval Required", review_required)
    c4.metric("Denied", denied)

    st.divider()

    st.metric("Pending Human Approvals", pending)

    left, right = st.columns(2)

    with left:

        st.subheader("Decision Distribution")

        decision_data = pd.DataFrame({
            "Decision": [
                "ALLOW",
                "APPROVAL_REQUIRED",
                "DENY"
            ],
            "Count": [
                allowed,
                review_required,
                denied
            ]
        })

        st.bar_chart(
            decision_data.set_index("Decision")
        )

    with right:

        st.subheader("Requests by Agent")

        if logs:

            df = pd.DataFrame(logs)

            agent_counts = (
                df["agent_id"]
                .value_counts()
                .rename("Requests")
            )

            st.bar_chart(agent_counts)

        else:

            st.info("No agent activity recorded.")

    st.divider()

    st.subheader("Recent Governance Activity")

    if logs:

        df = pd.DataFrame(logs)

        st.dataframe(
            df[
                [
                    "id",
                    "timestamp",
                    "agent_id",
                    "action",
                    "amount",
                    "decision",
                    "reason"
                ]
            ].head(10),
            hide_index=True
        )

    else:

        st.info("No audit records available.")


# -----------------------------------
# PAGE 2: Policy Playground
# -----------------------------------

def show_playground():

    st.title("Policy Playground")

    st.caption(
        "Simulate agent actions and evaluate governance policies."
    )

    with st.form("governance_request"):

        agent_id = st.selectbox(
            "Select Agent",
            [
                "invoice_agent",
                "hr_agent",
                "support_agent",
                "unknown_agent"
            ]
        )

        action = st.selectbox(
            "Requested Action",
            [
                "release_payment",
                "read_invoice",
                "read_employee",
                "read_ticket",
                "update_ticket",
                "delete_audit"
            ]
        )

        amount = st.number_input(
            "Payment Amount (INR)",
            min_value=-1000000,
            max_value=1000000000,
            value=200000,
            step=1000
        )

        st.caption(
            "Amount is ignored for non-payment actions."
        )

        submitted = st.form_submit_button(
            "Evaluate Request"
        )

    if submitted:

        result = evaluate_request(
            agent_id=agent_id,
            action=action,
            amount=(
                int(amount)
                if action == "release_payment"
                else None
            )
        )

        decision = result["decision"]

        if decision == "ALLOW":

            st.success("ALLOW — Action permitted")

        elif decision == "DENY":

            st.error("DENY — Action prohibited")

        else:

            st.warning(
                "APPROVAL REQUIRED — Human review needed"
            )

        st.write("Reason:", result["reason"])

        st.write("Audit ID:", result["audit_id"])

        with st.expander("View API response"):

            st.json(result)

        st.caption(
            "This is a governance decision only. "
            "No actual payment is executed."
        )


# -----------------------------------
# PAGE 3: Human Approval Centre
# -----------------------------------

def show_approvals():

    st.title("Human Approval Centre")

    st.caption(
        "Review proposed high-risk agent actions."
    )

    if "review_message" in st.session_state:

        st.success(
            st.session_state.pop("review_message")
        )

    approvals = get_approvals()

    pending = [
        item for item in approvals
        if item["status"] == "PENDING"
    ]

    approved = [
        item for item in approvals
        if item["status"] == "APPROVED"
    ]

    rejected = [
        item for item in approvals
        if item["status"] == "REJECTED"
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric("Pending", len(pending))
    c2.metric("Approved", len(approved))
    c3.metric("Rejected", len(rejected))

    st.divider()

    st.subheader("Pending Requests")

    if not pending:

        st.info("No pending approval requests.")

    for item in pending:

        approval_id = item["id"]

        with st.expander(
            f"Approval #{approval_id} | "
            f"{item['agent_id']}",
            expanded=True
        ):

            amount = item["amount"]

            if amount is not None:

                st.metric(
                    "Requested Payment",
                    f"₹{amount:,}"
                )

            st.write("Action:", item["action"])
            st.write("Audit ID:", item["audit_id"])
            st.write("Policy:", item["policy_id"])
            st.write(
                "Policy Version:",
                item["policy_version"]
            )

            st.caption(
                f"Created: {item['created_at']}"
            )

            with st.form(
                f"review_form_{approval_id}"
            ):

                reviewer = st.text_input(
                    "Reviewer Name",
                    key=f"reviewer_{approval_id}"
                )

                comments = st.text_area(
                    "Review Comments",
                    key=f"comments_{approval_id}"
                )

                c1, c2 = st.columns(2)

                approve = c1.form_submit_button(
                    "Approve"
                )

                reject = c2.form_submit_button(
                    "Reject"
                )

            if approve or reject:

                if (
                    not reviewer.strip()
                    or not comments.strip()
                ):

                    st.error(
                        "Reviewer and comments are required."
                    )

                else:

                    decision = (
                        "APPROVED"
                        if approve
                        else "REJECTED"
                    )

                    review_request(
                        approval_id=approval_id,
                        decision=decision,
                        reviewer=reviewer.strip(),
                        comments=comments.strip()
                    )

                    st.session_state["review_message"] = (
                        f"Approval #{approval_id}: "
                        f"{decision}"
                    )

                    st.rerun()

    st.divider()

    st.subheader("Approval History")

    completed = [
        item for item in approvals
        if item["status"] != "PENDING"
    ]

    if completed:

        st.dataframe(
            pd.DataFrame(completed),
            hide_index=True
        )

    else:

        st.info("No completed reviews.")


# -----------------------------------
# PAGE 4: Audit Explorer
# -----------------------------------

def show_audit():

    st.title("Audit Explorer")

    st.caption(
        "Search and investigate historical governance decisions."
    )

    logs = get_audit_logs()

    if not logs:

        st.info("No audit records available.")

        return

    df = pd.DataFrame(logs)

    st.caption(
        "Showing up to 1,000 recent audit records."
    )

    c1, c2 = st.columns(2)

    selected_agent = c1.selectbox(
        "Filter by Agent",
        ["All"] + sorted(
            df["agent_id"].unique().tolist()
        )
    )

    selected_decision = c2.selectbox(
        "Filter by Decision",
        [
            "All",
            "ALLOW",
            "DENY",
            "APPROVAL_REQUIRED"
        ]
    )

    if selected_agent != "All":

        df = df[
            df["agent_id"] == selected_agent
        ]

    if selected_decision != "All":

        df = df[
            df["decision"] == selected_decision
        ]

    st.metric("Matching Records", len(df))

    st.dataframe(
        df,
        hide_index=True
    )

    csv = df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Audit Report (CSV)",
        data=csv,
        file_name="agenttrust_audit.csv",
        mime="text/csv"
    )


# -----------------------------------
# Page routing
# -----------------------------------

try:

    if page == "Overview":

        show_overview()

    elif page == "Policy Playground":

        show_playground()

    elif page == "Approval Centre":

        show_approvals()

    elif page == "Audit Explorer":

        show_audit()

except APIError as error:

    st.error(str(error))