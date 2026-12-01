
import json

import streamlit as st

from dashboard.api_client import (
    APIError,
    discover_mcp_tools,
    execute_mcp_tool
)


def show_mcp_studio():

    st.title("MCP Governance Studio")

    st.caption(
        "Discover and invoke external MCP tools "
        "through centralized AgentTrust governance."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Protocol", "MCP")

    col2.metric("Transport", "stdio")

    col3.metric("Mode", "Read-only")

    st.info(
        "Active demo identity: invoice_agent. "
        "Discovery does not authorize execution."
    )

    st.subheader("Dynamic Tool Discovery")

    if st.button(
        "Discover MCP Tools",
        use_container_width=True
    ):

        st.session_state.pop(
            "mcp_discovery_result",
            None
        )

        st.session_state.pop(
            "mcp_execution_result",
            None
        )

        try:

            with st.spinner(
                "Connecting to local MCP server..."
            ):

                result = discover_mcp_tools()

            st.session_state[
                "mcp_discovery_result"
            ] = result

        except APIError as error:

            st.error(str(error))

    discovery = st.session_state.get(
        "mcp_discovery_result"
    )

    if discovery:

        st.success(
            f"Discovered "
            f"{discovery.get('tool_count', 0)} tools."
        )

        for tool in discovery.get("tools", []):

            with st.expander(
                tool.get("name", "Unknown tool")
            ):

                st.write(
                    tool.get("description", "")
                )

                st.markdown("**Input Schema**")

                st.json(
                    tool.get("inputSchema", {})
                )

    st.divider()

    st.subheader("Governed Tool Execution")

    scenario = st.selectbox(
        "Select Demonstration Scenario",
        [
            "Authorized invoice retrieval",
            "Unauthorized employee retrieval",
            "Unregistered tool attempt",
            "Nonexistent invoice"
        ]
    )

    if scenario == "Authorized invoice retrieval":

        tool_name = "get_invoice"

        invoice_id = st.text_input(
            "Invoice ID",
            value="INV-1001"
        )

        arguments = {
            "invoice_id": invoice_id
        }

    elif scenario == "Unauthorized employee retrieval":

        tool_name = "get_employee"

        employee_id = st.text_input(
            "Employee ID",
            value="EMP-101"
        )

        arguments = {
            "employee_id": employee_id
        }

    elif scenario == "Unregistered tool attempt":

        tool_name = "delete_database"

        arguments = {}

    else:

        tool_name = "get_invoice"

        arguments = {
            "invoice_id": "INV-9999"
        }

    st.markdown("**Proposed MCP tool call**")

    st.json({
        "tool_name": tool_name,
        "arguments": arguments
    })

    if st.button(
        "Execute Governed MCP Tool",
        use_container_width=True
    ):

        st.session_state.pop(
            "mcp_execution_result",
            None
        )

        try:

            with st.spinner(
                "Evaluating governance and invoking MCP..."
            ):

                result = execute_mcp_tool(
                    tool_name,
                    arguments
                )

            st.session_state[
                "mcp_execution_result"
            ] = result

        except APIError as error:

            st.error(str(error))

    result = st.session_state.get(
        "mcp_execution_result"
    )

    if result is None:

        return

    st.divider()

    st.subheader("Last MCP Execution Result")

    st.caption(
        f"Executed request: "
        f"{result.get('mcp_tool', 'N/A')}"
    )

    status = result.get(
        "status",
        "UNKNOWN"
    )

    governance = result.get(
        "governance"
    ) or {}

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Execution Status",
        status
    )

    col2.metric(
        "Governance Decision",
        governance.get("decision", "N/A")
    )

    col3.metric(
        "Audit ID",
        governance.get("audit_id")
        if governance.get("audit_id") is not None
        else "N/A"
    )

    if status == "EXECUTED":

        st.success(
            "Authorized MCP invocation successful."
        )

    elif status == "BLOCKED":

        st.error(
            "MCP invocation blocked by AgentTrust."
        )

    elif status == "PENDING_APPROVAL":

        st.warning(
            "Human approval is required."
        )

    else:

        st.error(
            "MCP invocation unsuccessful."
        )

    if result.get("error"):

        st.write(
            "Reason:",
            result["error"]
        )

    st.write(
        "Invocation attempted:",
        "Yes"
        if result.get("execution_performed")
        else "No"
    )

    if governance:

        with st.expander(
            "Governance Evaluation",
            expanded=True
        ):

            st.json(governance)

    output = result.get("output")

    if output is not None:

        st.subheader("MCP Tool Output")

        structured = output.get(
            "structuredContent"
        )

        if structured is not None:

            st.json(structured)

        else:

            st.json(output)

    with st.expander("Complete API response"):

        st.json(result)

    st.download_button(
        "Download MCP Execution Trace",
        data=json.dumps(result, indent=2),
        file_name="mcp_execution_trace.json",
        mime="application/json"
    )
