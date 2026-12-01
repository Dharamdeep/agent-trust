
import json

import streamlit as st

from dashboard.api_client import (
    APIError,
    run_autonomous_agent
)


def show_agent_studio():

    st.title("Autonomous Agent Studio")

    st.caption(
        "Execute multi-step AI workflows with "
        "governed tool invocation and runtime safeguards."
    )

    st.info(
        "Local AI model | Governed execution | "
        "Read-only autonomous workflow | Simulation"
    )

    with st.form("autonomous_agent_form"):

        objective = st.text_area(
            "Business Objective",
            value=(
                "Retrieve invoice INV-1001 "
                "and summarize its details."
            ),
            height=150,
            max_chars=2000
        )

        submitted = st.form_submit_button(
            "Run Autonomous Agent",
            use_container_width=True
        )

    if submitted:

        if not objective.strip():

            st.warning("Enter a business objective.")
            return

        st.session_state.pop(
            "agent_studio_result",
            None
        )

        try:

            with st.spinner(
                "Agent is processing the objective..."
            ):

                result = run_autonomous_agent(
                    objective.strip()
                )

            st.session_state[
                "agent_studio_result"
            ] = result

        except APIError as error:

            st.error(str(error))
            return

    result = st.session_state.get(
        "agent_studio_result"
    )

    if result is None:

        st.markdown("### Example business objectives")

        st.code(
            "Retrieve invoice INV-1001 "
            "and summarize its details."
        )

        st.code(
            "Retrieve invoice INV-1001. "
            "If it is unpaid, retrieve INV-1002."
        )

        st.code(
            "Retrieve invoice INV-1003. "
            "Only retrieve INV-1002 if INV-1003 is unpaid."
        )

        st.code(
            "Retrieve employee EMP-101."
        )

        return

    st.divider()

    st.subheader("Agent Execution Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Status",
        result.get("status", "UNKNOWN")
    )

    col2.metric(
        "Iterations",
        result.get("total_iterations", 0)
    )

    col3.metric(
        "Tool Calls",
        result.get("total_tool_calls", 0)
    )

    st.caption(
        f"Run ID: {result.get('run_id', 'N/A')}"
    )

    status = result.get("status")

    if status == "COMPLETED":

        st.success("Agent workflow completed.")

    elif status == "BLOCKED":

        st.error(
            "Agent workflow blocked by runtime safeguards."
        )

    else:

        st.warning(
            f"Workflow ended with status: {status}"
        )

    st.subheader("Final Agent Response")

    st.markdown(
        result.get("final_response")
        or "No final response returned."
    )

    st.divider()

    st.subheader("Execution Trace")

    iterations = result.get("iterations", [])

    for iteration in iterations:

        number = iteration.get(
            "iteration",
            "N/A"
        )

        proposed = iteration.get(
            "proposed_calls",
            0
        )

        with st.expander(
            f"Iteration {number} | "
            f"{proposed} proposed tool calls",
            expanded=True
        ):

            st.metric(
                "Inference time",
                f"{iteration.get('inference_time_seconds', 0)}s"
            )

            message = iteration.get(
                "assistant_message"
            )

            if message:

                st.markdown("**Assistant response**")
                st.write(message)

            calls = iteration.get(
                "proposed_tool_calls",
                []
            )

            if calls:

                st.markdown("**Proposed tool calls**")
                st.json(calls)

            execution = iteration.get(
                "execution"
            )

            if execution is not None:

                st.markdown(
                    "**Governance and execution results**"
                )

                st.json(execution)

    with st.expander("Complete API response"):

        st.json(result)

    st.download_button(
        "Download Execution Trace",
        data=json.dumps(result, indent=2),
        file_name="agent_execution_trace.json",
        mime="application/json"
    )

    st.caption(
        "All business data and tool operations "
        "are part of the AgentTrust simulation."
    )
