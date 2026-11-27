import pytest

from fastapi.testclient import TestClient
from src.api.app import app


client = TestClient(app)


def test_root():

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["service"] == "AgentTrust"
    assert response.json()["status"] == "running"


def test_health_check():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.parametrize(
    "agent_id, action, amount, expected",
    [
        (
            "invoice_agent",
            "release_payment",
            50000,
            "ALLOW"
        ),
        (
            "invoice_agent",
            "release_payment",
            150000,
            "APPROVAL_REQUIRED"
        ),
        (
            "invoice_agent",
            "release_payment",
            600000,
            "DENY"
        ),
        (
            "hr_agent",
            "release_payment",
            50000,
            "DENY"
        ),
        (
            "unknown_agent",
            "release_payment",
            50000,
            "DENY"
        ),
        (
            "support_agent",
            "read_ticket",
            None,
            "ALLOW"
        )
    ]
)
def test_evaluate_api(
    agent_id, action, amount, expected
):

    response = client.post(
        "/evaluate",
        json={
            "agent_id": agent_id,
            "action": action,
            "amount": amount
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["agent_id"] == agent_id
    assert result["action"] == action
    assert result["decision"] == expected
    assert result["reason"]


def test_missing_agent_id():

    response = client.post(
        "/evaluate",
        json={
            "action": "release_payment",
            "amount": 50000
        }
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "invalid_amount",
    [
        "50000",
        50000.5,
        True
    ]
)
def test_invalid_amount_type(invalid_amount):

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment",
            "amount": invalid_amount
        }
    )

    assert response.status_code == 422


def test_unexpected_request_field():

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment",
            "amount": 50000,
            "bypass_approval": True
        }
    )

    assert response.status_code == 422


def test_payment_without_amount():

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment"
        }
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "DENY"