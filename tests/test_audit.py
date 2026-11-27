import sqlite3

from fastapi.testclient import TestClient

from src.api.app import app
from src.audit_logger import (
    log_decision,
    get_audit_logs
)


client = TestClient(app)


# Helper function to submit a payment request

def submit_payment(
    agent_id="invoice_agent",
    amount=50000
):

    return client.post(
        "/evaluate",
        json={
            "agent_id": agent_id,
            "action": "release_payment",
            "amount": amount
        }
    )


# Test 1: Verify empty audit history

def test_empty_audit_history():

    response = client.get("/audit")

    assert response.status_code == 200
    assert response.json() == []


# Test 2: Verify direct database logging

def test_direct_audit_logging():

    audit_id = log_decision(
        agent_id="invoice_agent",
        action="release_payment",
        amount=50000,
        decision="ALLOW",
        reason="All policies satisfied",
        policy_id="FIN-001",
        policy_version="1.0"
    )

    logs = get_audit_logs()

    assert audit_id == 1
    assert len(logs) == 1
    assert logs[0]["amount"] == 50000
    assert logs[0]["decision"] == "ALLOW"


# Test 3: Verify API creates an audit record

def test_api_creates_audit_record():

    response = submit_payment()

    assert response.status_code == 200

    audit_id = response.json()["audit_id"]

    logs = client.get("/audit").json()

    assert len(logs) == 1
    assert logs[0]["id"] == audit_id
    assert logs[0]["decision"] == "ALLOW"
    assert logs[0]["policy_id"] == "FIN-001"
    assert logs[0]["policy_version"] == "1.0"
    assert logs[0]["timestamp"]


# Test 4: Verify denied actions are recorded

def test_denied_action_is_logged():

    response = submit_payment(
        agent_id="hr_agent"
    )

    assert response.json()["decision"] == "DENY"

    logs = client.get("/audit").json()

    assert logs[0]["decision"] == "DENY"
    assert logs[0]["reason"] == "Action not permitted"


# Test 5: Verify approval-required actions are recorded

def test_approval_required_is_logged():

    response = submit_payment(amount=150000)

    assert response.json()["decision"] == (
        "APPROVAL_REQUIRED"
    )

    logs = client.get("/audit").json()

    assert logs[0]["decision"] == (
        "APPROVAL_REQUIRED"
    )


# Test 6: Verify non-payment actions

def test_non_payment_action():

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "support_agent",
            "action": "read_ticket"
        }
    )

    assert response.status_code == 200

    logs = client.get("/audit").json()

    assert logs[0]["amount"] is None
    assert logs[0]["decision"] == "ALLOW"


# Test 7: Verify newest records appear first

def test_audit_history_order():

    submit_payment(amount=50000)
    submit_payment(amount=150000)

    logs = client.get("/audit").json()

    assert len(logs) == 2
    assert logs[0]["id"] > logs[1]["id"]
    assert logs[0]["amount"] == 150000


# Test 8: Verify audit record limit

def test_audit_history_limit():

    submit_payment(amount=50000)
    submit_payment(amount=60000)
    submit_payment(amount=70000)

    logs = client.get("/audit?limit=2").json()

    assert len(logs) == 2
    assert logs[0]["amount"] == 70000


# Test 9: Verify zero limit is rejected

def test_invalid_audit_limit():

    response = client.get("/audit?limit=0")

    assert response.status_code == 422


# Test 10: Verify excessive limit is rejected

def test_excessive_audit_limit():

    response = client.get("/audit?limit=1001")

    assert response.status_code == 422


# Test 11: Verify malformed requests are not logged

def test_invalid_request_is_not_logged():

    response = client.post(
        "/evaluate",
        json={
            "agent_id": "invoice_agent",
            "action": "release_payment",
            "amount": "50000"
        }
    )

    assert response.status_code == 422
    assert client.get("/audit").json() == []


# Test 12: Simulate database write failure

def test_audit_write_failure(monkeypatch):

    def failing_logger(**kwargs):

        raise sqlite3.OperationalError(
            "Database unavailable"
        )

    monkeypatch.setattr(
        "src.api.app.log_decision",
        failing_logger
    )

    response = submit_payment()

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Audit storage unavailable"
    )


# Test 13: Simulate database read failure

def test_audit_read_failure(monkeypatch):

    def failing_reader(limit):

        raise sqlite3.OperationalError(
            "Database unavailable"
        )

    monkeypatch.setattr(
        "src.api.app.get_audit_logs",
        failing_reader
    )

    response = client.get("/audit")

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Audit storage unavailable"
    )