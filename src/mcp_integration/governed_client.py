from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptor
)

from src.mcp_integration.client import (
    EnterpriseMCPClient,
    MCPClientError
)


TOOL_ACTION_MAPPING = {

    "get_invoice": "read_invoice",

    "get_employee": "read_employee"

}


class GovernedMCPClient:

    def __init__(self):

        self._client = EnterpriseMCPClient()

        self._interceptor = GovernanceInterceptor()


    async def discover_tools(self):

        tools = await self._client.discover_tools()

        # Discovery does not automatically
        # authorize execution.

        return [

            tool

            for tool in tools

            if tool["name"] in TOOL_ACTION_MAPPING

        ]


    async def execute_tool(
        self,
        agent_id,
        tool_name,
        arguments
    ):

        result = {

            "agent_id": agent_id,

            "mcp_tool": tool_name,

            "arguments": arguments,

            "transport": "stdio",

            "governance": None,

            "status": "BLOCKED",

            "execution_performed": False,

            "output": None,

            "error": None,

            "simulated": True

        }

        # Only explicitly mapped tools are allowed.

        action = TOOL_ACTION_MAPPING.get(
            tool_name
        )

        if action is None:

            result["error"] = (
                "Unregistered MCP tool"
            )

            return result


        # Evaluate governance before contacting
        # the MCP server for tool execution.

        try:

            governance_batch = (
                self._interceptor.evaluate_tool_calls(

                    agent_id=agent_id,

                    tool_calls=[

                        ToolCall(

                            name=action,

                            arguments=arguments

                        )

                    ]

                )
            )

            governance = (
                governance_batch.tool_calls[0]
            )

        except Exception:

            result["error"] = (
                "MCP governance validation failed"
            )

            return result


        result["governance"] = (
            governance.model_dump(
                mode="json"
            )
        )


        if governance.decision == (
            "APPROVAL_REQUIRED"
        ):

            result["status"] = (
                "PENDING_APPROVAL"
            )

            return result


        if (
            governance.decision != "ALLOW"
            or not governance.execution_permitted
        ):

            result["error"] = governance.reason

            return result


        # Execute only the approved MCP tool
        # with validated arguments.

        try:

            result["execution_performed"] = True

            output = await self._client._call_tool(

                name=tool_name,

                arguments=governance.arguments

            )

            result["output"] = output

            result["status"] = "EXECUTED"

        except MCPClientError:

            result["status"] = "FAILED"

            result["error"] = (
                "Authorized MCP invocation failed"
            )


        return result