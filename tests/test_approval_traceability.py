import pytest

from unittest.mock import Mock

from fastapi.testclient import TestClient

from src.api.app import app

from src.llm.schemas import ActionProposal


client = TestClient(app)


def test_approval_response_contains_both_ids():

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment",
            "amount": 250000
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["decision"] == "APPROVAL_REQUIRED"

    assert isinstance(result["audit_id"], int)

    assert isinstance(result["approval_id"], int)


@pytest.mark.parametrize(
    "amount, expected_decision",
    [
        (50000, "ALLOW"),
        (900000, "DENY")
    ]
)
def test_no_approval_id_when_not_required(
    amount,
    expected_decision
):

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment",
            "amount": amount
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["decision"] == expected_decision

    assert result["audit_id"] is not None

    assert result["approval_id"] is None

    approvals_response = client.get("/approvals")

    assert approvals_response.status_code == 200

    approvals = approvals_response.json()

    assert not any(
        item["audit_id"] == result["audit_id"]
        for item in approvals
    )


def test_approval_id_matches_audit_record():

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment",
            "amount": 250000
        }
    )

    assert response.status_code == 200

    result = response.json()

    approval_response = client.get("/approvals")

    assert approval_response.status_code == 200

    approvals = approval_response.json()

    matching = [
        item for item in approvals
        if item["id"] == result["approval_id"]
    ]

    assert len(matching) == 1

    assert matching[0]["audit_id"] == result["audit_id"]

    assert matching[0]["status"] == "PENDING"

    assert matching[0]["amount"] == 250000


def test_ai_endpoint_creates_linked_approval(
    monkeypatch
):

    provider = Mock()

    provider.model = "qwen2.5:3b"

    provider.propose_action.return_value = (
        ActionProposal(
            action="release_payment",
            amount=250000
        )
    )

    monkeypatch.setattr(
        "src.api.ai_routes.OllamaProvider",
        lambda: provider
    )

    response = client.post(
        "/ai/evaluate",
        json={
            "prompt": "Release a payment of 2.5 lakh"
        }
    )

    assert response.status_code == 200

    result = response.json()

    governance = result["governance"]

    assert governance["decision"] == "APPROVAL_REQUIRED"

    assert governance["audit_id"] is not None

    assert governance["approval_id"] is not None

    approvals_response = client.get("/approvals")

    assert approvals_response.status_code == 200

    approvals = approvals_response.json()

    matching = [
        item for item in approvals
        if item["id"] == governance["approval_id"]
    ]

    assert len(matching) == 1

    assert matching[0]["audit_id"] == (
        governance["audit_id"]
    )

    assert matching[0]["amount"] == 250000

    assert matching[0]["status"] == "PENDING"

    assert result["execution_performed"] is False