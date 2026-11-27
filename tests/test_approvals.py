import sqlite3

import pytest

from fastapi.testclient import TestClient

from src.api.app import app

from src.approval_manager import (
    review_approval,
    format_approval
)


client = TestClient(app)


def create_payment(
    amount=200000,
    agent_id="invoice_agent"
):

    return client.post(
        "/evaluate",
        json={
            "agent_id": agent_id,
            "action": "release_payment",
            "amount": amount
        }
    )


def create_approval():

    response = create_payment()

    assert response.status_code == 200

    assert response.json()["decision"] == (
        "APPROVAL_REQUIRED"
    )

    approvals = client.get(
        "/approvals?status=PENDING"
    ).json()

    return approvals[0]["id"]


def review_request(
    approval_id,
    decision="APPROVED"
):

    return client.post(
        f"/approvals/{approval_id}/review",
        json={
            "decision": decision,
            "reviewer": "finance_manager",
            "comments": "Test review completed"
        }
    )


def test_empty_approvals():

    response = client.get("/approvals")

    assert response.status_code == 200
    assert response.json() == []


def test_pending_approval_created():

    response = create_payment()

    audit_id = response.json()["audit_id"]

    approvals = client.get("/approvals").json()

    assert len(approvals) == 1

    assert approvals[0]["audit_id"] == audit_id
    assert approvals[0]["status"] == "PENDING"
    assert approvals[0]["amount"] == 200000
    assert approvals[0]["reviewer"] is None


def test_allowed_payment_no_approval():

    create_payment(amount=50000)

    assert client.get("/approvals").json() == []


def test_denied_payment_no_approval():

    create_payment(amount=600000)

    assert client.get("/approvals").json() == []


def test_approve_request():

    approval_id = create_approval()

    response = review_request(approval_id)

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "APPROVED"
    assert result["reviewer"] == "finance_manager"
    assert result["reviewed_at"] is not None


def test_reject_request():

    approval_id = create_approval()

    response = review_request(
        approval_id,
        "REJECTED"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "REJECTED"


def test_duplicate_approval():

    approval_id = create_approval()

    review_request(approval_id)

    response = review_request(approval_id)

    assert response.status_code == 409


def test_cannot_reverse_rejection():

    approval_id = create_approval()

    review_request(
        approval_id,
        "REJECTED"
    )

    response = review_request(
        approval_id,
        "APPROVED"
    )

    assert response.status_code == 409


def test_nonexistent_approval():

    response = review_request(99999)

    assert response.status_code == 404


def test_filter_pending_approvals():

    approval_id = create_approval()

    review_request(approval_id)

    create_payment()

    response = client.get(
        "/approvals?status=PENDING"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["status"] == "PENDING"


def test_filter_approved_requests():

    approval_id = create_approval()

    review_request(approval_id)

    response = client.get(
        "/approvals?status=APPROVED"
    )

    assert len(response.json()) == 1


def test_filter_rejected_requests():

    approval_id = create_approval()

    review_request(
        approval_id,
        "REJECTED"
    )

    response = client.get(
        "/approvals?status=REJECTED"
    )

    assert len(response.json()) == 1


def test_invalid_status_filter():

    response = client.get(
        "/approvals?status=INVALID"
    )

    assert response.status_code == 422


def test_invalid_review_decision():

    approval_id = create_approval()

    response = review_request(
        approval_id,
        "INVALID"
    )

    assert response.status_code == 422


def test_empty_reviewer():

    approval_id = create_approval()

    response = client.post(
        f"/approvals/{approval_id}/review",
        json={
            "decision": "APPROVED",
            "reviewer": " ",
            "comments": "Test comment"
        }
    )

    assert response.status_code == 422


def test_original_audit_preserved():

    approval_id = create_approval()

    review_request(approval_id)

    logs = client.get("/audit").json()

    assert logs[0]["decision"] == (
        "APPROVAL_REQUIRED"
    )


def test_direct_invalid_decision():

    with pytest.raises(
        ValueError,
        match="Invalid review decision"
    ):

        review_approval(
            1,
            "INVALID",
            "manager",
            "Test comment"
        )


def test_direct_missing_comments():

    with pytest.raises(
        ValueError,
        match="Reviewer and comments are required"
    ):

        review_approval(
            1,
            "APPROVED",
            "manager",
            ""
        )


def test_format_missing_amount():

    result = format_approval(
        {"amount": None}
    )

    assert result["amount"] is None


def test_approval_read_failure(monkeypatch):

    def failing_reader(status):

        raise sqlite3.OperationalError(
            "Database unavailable"
        )

    monkeypatch.setattr(
        "src.api.app.get_approvals",
        failing_reader
    )

    response = client.get("/approvals")

    assert response.status_code == 503


def test_approval_review_failure(monkeypatch):

    def failing_review(**kwargs):

        raise sqlite3.OperationalError(
            "Database unavailable"
        )

    monkeypatch.setattr(
        "src.api.app.review_approval",
        failing_review
    )

    response = review_request(1)

    assert response.status_code == 503


def test_atomic_approval_creation(monkeypatch):

    from contextlib import closing
    from src.database import (
        get_connection,
        initialize_database
    )

    initialize_database()

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("""
                CREATE TRIGGER reject_approval_insert
                BEFORE INSERT ON approval_requests
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Simulated approval failure'
                    );
                END
            """)

    response = create_payment()

    assert response.status_code == 503

    assert client.get("/audit").json() == []
    assert client.get("/approvals").json() == []