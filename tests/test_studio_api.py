
from unittest.mock import Mock, AsyncMock

import pytest

from fastapi.testclient import TestClient

from src.api.app import app
from src.mcp_integration.client import MCPClientError


@pytest.fixture
def client():
    return TestClient(app)


# AUTONOMOUS AGENT API TESTS


def test_autonomous_agent_api(client, monkeypatch):

    result = Mock()

    result.model_dump.return_value = {
        "status": "COMPLETED",
        "final_response": "Invoice retrieved",
        "total_tool_calls": 1
    }

    runner = Mock()
    runner.run.return_value = result

    monkeypatch.setattr(
        "src.api.studio_routes.AgentRunner",
        Mock(return_value=runner)
    )

    response = client.post(
        "/agents/run",
        json={
            "objective": "Retrieve invoice INV-1001"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"

    runner.run.assert_called_once_with(
        agent_id="invoice_agent",
        objective="Retrieve invoice INV-1001"
    )


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"objective": ""},
        {"objective": " "},
        {"objective": 123},
        {"objective": "x" * 2001},
        {
            "objective": "Read invoice",
            "agent_id": "admin"
        }
    ]
)
def test_invalid_agent_request(client, body):

    response = client.post(
        "/agents/run",
        json=body
    )

    assert response.status_code == 422


# GOVERNED PAYMENT API TESTS


@pytest.mark.parametrize(
    "invoice_id, authorized, expected",
    [
        ("INV-1001", True, "COMPLETED"),
        ("INV-1002", True, "PENDING_APPROVAL"),
        ("INV-1003", True, "SKIPPED"),
        ("INV-1001", False, "BLOCKED")
    ]
)
def test_conditional_payment_api(
    client,
    invoice_id,
    authorized,
    expected
):

    response = client.post(
        "/payments/conditional",
        json={
            "invoice_id": invoice_id,
            "payment_authorized": authorized
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == expected
    assert result["actual_funds_transferred"] is False

    if expected == "PENDING_APPROVAL":

        assert result["approval_id"] is not None
        assert result["payment_execution_performed"] is False


def test_invalid_payment_request(client):

    response = client.post(
        "/payments/conditional",
        json={
            "invoice_id": "INV-1001",
            "payment_authorized": "yes"
        }
    )

    assert response.status_code == 422


# MCP DISCOVERY API TESTS


def test_mcp_discovery_api(client, monkeypatch):

    mcp_client = Mock()

    mcp_client.discover_tools = AsyncMock(
        return_value=[
            {"name": "get_invoice"},
            {"name": "get_employee"}
        ]
    )

    monkeypatch.setattr(
        "src.api.studio_routes.GovernedMCPClient",
        Mock(return_value=mcp_client)
    )

    response = client.get("/mcp/tools")

    assert response.status_code == 200
    assert response.json()["tool_count"] == 2


def test_mcp_discovery_failure(client, monkeypatch):

    mcp_client = Mock()

    mcp_client.discover_tools = AsyncMock(
        side_effect=MCPClientError(
            "Server unavailable"
        )
    )

    monkeypatch.setattr(
        "src.api.studio_routes.GovernedMCPClient",
        Mock(return_value=mcp_client)
    )

    response = client.get("/mcp/tools")

    assert response.status_code == 503


# MCP EXECUTION API TESTS


def test_mcp_execution_api(client, monkeypatch):

    mcp_client = Mock()

    mcp_client.execute_tool = AsyncMock(
        return_value={
            "status": "EXECUTED",
            "execution_performed": True
        }
    )

    monkeypatch.setattr(
        "src.api.studio_routes.GovernedMCPClient",
        Mock(return_value=mcp_client)
    )

    response = client.post(
        "/mcp/execute",
        json={
            "tool_name": "get_invoice",
            "arguments": {
                "invoice_id": "INV-1001"
            }
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "EXECUTED"

    mcp_client.execute_tool.assert_awaited_once_with(
        agent_id="invoice_agent",
        tool_name="get_invoice",
        arguments={
            "invoice_id": "INV-1001"
        }
    )


def test_unauthorized_mcp_api(client):

    response = client.post(
        "/mcp/execute",
        json={
            "tool_name": "get_employee",
            "arguments": {
                "employee_id": "EMP-101"
            }
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "BLOCKED"
    assert result["execution_performed"] is False
    assert result["governance"]["decision"] == "DENY"


@pytest.mark.parametrize(
    "body",
    [
        {},
        {
            "tool_name": "",
            "arguments": {}
        },
        {
            "tool_name": "get_invoice",
            "arguments": []
        },
        {
            "tool_name": "get_invoice",
            "arguments": {},
            "agent_id": "admin"
        }
    ]
)
def test_invalid_mcp_request(client, body):

    response = client.post(
        "/mcp/execute",
        json=body
    )

    assert response.status_code == 422
