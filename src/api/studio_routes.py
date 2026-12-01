
from fastapi import APIRouter, HTTPException

from src.api.studio_schemas import (
    AutonomousAgentRequest,
    MCPExecutionRequest
)

from src.runtime.agent_runner import (
    AgentRunner
)

from src.runtime.payment_schemas import (
    ConditionalPaymentRequest
)

from src.runtime.payment_orchestrator import (
    ConditionalPaymentOrchestrator
)

from src.mcp_integration.governed_client import (
    GovernedMCPClient
)

from src.mcp_integration.client import (
    MCPClientError
)


router = APIRouter()

DEMO_AGENT_ID = "invoice_agent"


@router.post(
    "/agents/run",
    tags=["Autonomous Agent Studio"]
)
def run_agent(request: AutonomousAgentRequest):

    runner = AgentRunner()

    result = runner.run(
        agent_id=DEMO_AGENT_ID,
        objective=request.objective
    )

    return result.model_dump(mode="json")


@router.post(
    "/payments/conditional",
    tags=["Governed Payment Studio"]
)
def run_conditional_payment(
    request: ConditionalPaymentRequest
):

    orchestrator = ConditionalPaymentOrchestrator()

    result = orchestrator.run(
        agent_id=DEMO_AGENT_ID,
        request=request
    )

    return result.model_dump(mode="json")


@router.get(
    "/mcp/tools",
    tags=["MCP Governance Studio"]
)
async def discover_mcp_tools():

    client = GovernedMCPClient()

    try:

        tools = await client.discover_tools()

    except MCPClientError as error:

        raise HTTPException(
            status_code=503,
            detail="MCP tool discovery unavailable"
        ) from error

    return {
        "transport": "stdio",
        "simulated": True,
        "tool_count": len(tools),
        "tools": tools
    }


@router.post(
    "/mcp/execute",
    tags=["MCP Governance Studio"]
)
async def execute_mcp_tool(
    request: MCPExecutionRequest
):

    client = GovernedMCPClient()

    result = await client.execute_tool(
        agent_id=DEMO_AGENT_ID,
        tool_name=request.tool_name,
        arguments=request.arguments
    )

    return result
