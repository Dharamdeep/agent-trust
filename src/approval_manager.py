from datetime import datetime, timezone
from contextlib import closing

from src.database import (
    get_connection,
    initialize_database
)


class ApprovalNotFoundError(Exception):
    pass


class ApprovalAlreadyReviewedError(Exception):
    pass


APPROVAL_QUERY = """
    SELECT
        approval_requests.*,
        audit_logs.agent_id,
        audit_logs.action,
        audit_logs.amount,
        audit_logs.policy_id,
        audit_logs.policy_version
    FROM approval_requests
    JOIN audit_logs
        ON approval_requests.audit_id = audit_logs.id
"""


def format_approval(row):

    record = dict(row)

    if record["amount"] is not None:
        record["amount"] = int(record["amount"])

    return record


def get_approvals(status=None):

    initialize_database()

    with closing(get_connection()) as connection:

        if status is None:

            rows = connection.execute(
                APPROVAL_QUERY +
                " ORDER BY approval_requests.id DESC"
            ).fetchall()

        else:

            rows = connection.execute(
                APPROVAL_QUERY +
                """
                WHERE approval_requests.status = ?
                ORDER BY approval_requests.id DESC
                """,
                (status,)
            ).fetchall()

    return [
        format_approval(row)
        for row in rows
    ]


def review_approval(
    approval_id,
    decision,
    reviewer,
    comments
):

    if decision not in ("APPROVED", "REJECTED"):
        raise ValueError("Invalid review decision")

    if not reviewer.strip() or not comments.strip():
        raise ValueError("Reviewer and comments are required")

    initialize_database()

    reviewed_at = datetime.now(
        timezone.utc
    ).isoformat()

    with closing(get_connection()) as connection:

        with connection:

            cursor = connection.execute(
                """
                UPDATE approval_requests
                SET
                    status = ?,
                    reviewer = ?,
                    comments = ?,
                    reviewed_at = ?
                WHERE id = ?
                    AND status = 'PENDING'
                """,
                (
                    decision,
                    reviewer,
                    comments,
                    reviewed_at,
                    approval_id
                )
            )

            if cursor.rowcount == 0:

                existing = connection.execute(
                    """
                    SELECT id
                    FROM approval_requests
                    WHERE id = ?
                    """,
                    (approval_id,)
                ).fetchone()

                if existing is None:
                    raise ApprovalNotFoundError(
                        "Approval request not found"
                    )

                raise ApprovalAlreadyReviewedError(
                    "Approval request already reviewed"
                )

            row = connection.execute(
                APPROVAL_QUERY +
                " WHERE approval_requests.id = ?",
                (approval_id,)
            ).fetchone()

    return format_approval(row)