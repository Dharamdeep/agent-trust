
import asyncio
import sys
from unittest.mock import Mock, AsyncMock

import pytest

from src.mcp_integration.client import (
    EnterpriseMCPClient,
    MCPClientError
)

from src.mcp_integration.governed_client import (
    GovernedMCPClient
)

from src.mcp_integration.server import (
    get_invoice,
    get_employee
)

from src.audit_logger import get_audit_logs


@pytest.fixture
def client():
    return GovernedMCPClient()


def execute(
    client,
    tool_name,
    arguments,
    agent_id="invoice_agent"
):
    return asyncio.run(
        client.execute_tool(
            agent_id=agent_id,
            tool_name=tool_name,
            arguments=arguments
        )
    )


def test_server_invoice_tool():
    result = get_invoice("INV-1001")
    assert result["invoice"]["invoice_id"] == "INV-1001"
    assert result["invoice"]["amount"] == 75000


def test_server_employee_tool():
    result = get_employee("EMP-101")
    assert isinstance(result, dict)
    assert result["simulated"] is True


def test_server_parameters():
    client = EnterpriseMCPClient()
    parameters = client._server_parameters()

    assert parameters.command == sys.executable
    assert parameters.args == [
        "-m",
        "src.mcp_integration.server"
    ]


def test_live_mcp_discovery():
    client = EnterpriseMCPClient()
    tools = asyncio.run(client.discover_tools())

    assert {tool["name"] for tool in tools} == {
        "get_invoice",
        "get_employee"
    }


def test_live_governed_discovery(client):
    tools = asyncio.run(client.discover_tools())

    assert len(tools) == 2

    for tool in tools:
        assert "inputSchema" in tool


def test_discovery_filters_unregistered_tools(client):
    client._client.discover_tools = AsyncMock(
        return_value=[
            {"name": "get_invoice"},
            {"name": "get_employee"},
            {"name": "delete_database"}
        ]
    )

    tools = asyncio.run(client.discover_tools())

    assert {tool["name"] for tool in tools} == {
        "get_invoice",
        "get_employee"
    }


def test_authorized_invoice_execution(client):
    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-1001"}
    )

    assert result["status"] == "EXECUTED"
    assert result["execution_performed"] is True
    assert result["governance"]["decision"] == "ALLOW"
    assert result["governance"]["execution_permitted"] is True
    assert result["output"] is not None
    assert "75000" in str(result["output"])
    assert "INV-1001" in str(result["output"])


def test_unauthorized_employee_execution(client):
    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "get_employee",
        {"employee_id": "EMP-101"}
    )

    assert result["status"] == "BLOCKED"
    assert result["governance"]["decision"] == "DENY"
    assert result["execution_performed"] is False
    assert result["output"] is None

    client._client._call_tool.assert_not_called()


def test_unregistered_tool_blocked(client):
    client._client._call_tool = AsyncMock()

    result = execute(client, "delete_database", {})

    assert result["status"] == "BLOCKED"
    assert result["error"] == "Unregistered MCP tool"
    assert result["execution_performed"] is False

    client._client._call_tool.assert_not_called()


def test_payment_not_exposed_through_mcp(client):
    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "release_payment",
        {"amount": 50000}
    )

    assert result["status"] == "BLOCKED"

    client._client._call_tool.assert_not_called()


def test_unknown_agent_blocked(client):
    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-1001"},
        agent_id="unknown_agent"
    )

    assert result["status"] == "BLOCKED"
    assert result["execution_performed"] is False

    client._client._call_tool.assert_not_called()


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"invoice_id": ""},
        {"invoice_id": 1001},
        {"invoice_id": "INV-1001", "admin": True}
    ]
)
def test_invalid_arguments_blocked(client, arguments):
    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "get_invoice",
        arguments
    )

    assert result["status"] == "BLOCKED"
    assert result["execution_performed"] is False

    client._client._call_tool.assert_not_called()


def test_nonexistent_invoice(client):
    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-9999"}
    )

    assert result["status"] == "FAILED"
    assert result["governance"]["decision"] == "ALLOW"
    assert result["output"] is None


@pytest.mark.parametrize(
    "tool_name, arguments, action, decision",
    [
        (
            "get_invoice",
            {"invoice_id": "INV-1001"},
            "read_invoice",
            "ALLOW"
        ),
        (
            "get_employee",
            {"employee_id": "EMP-101"},
            "read_employee",
            "DENY"
        )
    ]
)
def test_persistent_governance_audit(
    client, tool_name, arguments, action, decision
):
    client._client._call_tool = AsyncMock(
        return_value={"content": []}
    )

    result = execute(client, tool_name, arguments)
    audit_id = result["governance"]["audit_id"]

    logs = {
        record["id"]: record
        for record in get_audit_logs(1000)
    }

    assert audit_id in logs
    assert logs[audit_id]["action"] == action
    assert logs[audit_id]["decision"] == decision
    assert logs[audit_id]["agent_id"] == "invoice_agent"


def test_governance_failure(client):
    client._interceptor.evaluate_tool_calls = Mock(
        side_effect=RuntimeError("Governance unavailable")
    )

    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-1001"}
    )

    assert result["status"] == "BLOCKED"
    assert result["error"] == "MCP governance validation failed"

    client._client._call_tool.assert_not_called()


def test_mcp_invocation_failure(client):
    client._client._call_tool = AsyncMock(
        side_effect=MCPClientError("MCP server unavailable")
    )

    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-1001"}
    )

    assert result["status"] == "FAILED"
    assert result["error"] == "Authorized MCP invocation failed"
    assert result["output"] is None


def test_discovery_connection_failure(monkeypatch):
    monkeypatch.setattr(
        "src.mcp_integration.client.stdio_client",
        Mock(side_effect=RuntimeError("Server unavailable"))
    )

    client = EnterpriseMCPClient()

    with pytest.raises(
        MCPClientError,
        match="MCP tool discovery failed"
    ):
        asyncio.run(client.discover_tools())


def test_tool_connection_failure(monkeypatch):
    monkeypatch.setattr(
        "src.mcp_integration.client.stdio_client",
        Mock(side_effect=RuntimeError("Server unavailable"))
    )

    client = EnterpriseMCPClient()

    with pytest.raises(
        MCPClientError,
        match="MCP tool invocation failed"
    ):
        asyncio.run(
            client._call_tool(
                "get_invoice",
                {"invoice_id": "INV-1001"}
            )
        )


def test_pending_approval_prevents_invocation(client):
    governance = Mock()
    governance.decision = "APPROVAL_REQUIRED"
    governance.execution_permitted = False
    governance.model_dump.return_value = {
        "decision": "APPROVAL_REQUIRED"
    }

    batch = Mock()
    batch.tool_calls = [governance]

    client._interceptor.evaluate_tool_calls = Mock(
        return_value=batch
    )

    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-1001"}
    )

    assert result["status"] == "PENDING_APPROVAL"
    assert result["execution_performed"] is False

    client._client._call_tool.assert_not_called()


def test_allow_without_execution_permission(client):
    governance = Mock()
    governance.decision = "ALLOW"
    governance.execution_permitted = False
    governance.reason = "Execution not permitted"

    governance.model_dump.return_value = {
        "decision": "ALLOW",
        "execution_permitted": False
    }

    batch = Mock()
    batch.tool_calls = [governance]

    client._interceptor.evaluate_tool_calls = Mock(
        return_value=batch
    )

    client._client._call_tool = AsyncMock()

    result = execute(
        client,
        "get_invoice",
        {"invoice_id": "INV-1001"}
    )

    assert result["status"] == "BLOCKED"
    assert result["execution_performed"] is False

    client._client._call_tool.assert_not_called()
