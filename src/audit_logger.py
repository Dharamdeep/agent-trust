from datetime import datetime, timezone
from contextlib import closing

from src.database import (
    get_connection,
    initialize_database
)


def log_decision(
    agent_id,
    action,
    amount,
    decision,
    reason,
    policy_id,
    policy_version,
    return_approval_id=False
):

    initialize_database()

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    stored_amount = (
        str(amount)
        if amount is not None
        else None
    )

    approval_id = None

    with closing(get_connection()) as connection:

        with connection:

            cursor = connection.execute(
                """
                INSERT INTO audit_logs (
                    timestamp,
                    agent_id,
                    action,
                    amount,
                    decision,
                    reason,
                    policy_id,
                    policy_version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp,
                    agent_id,
                    action,
                    stored_amount,
                    decision,
                    reason,
                    policy_id,
                    policy_version
                )
            )

            audit_id = cursor.lastrowid

            # Automatically create an approval request

            if decision == "APPROVAL_REQUIRED":

                approval_cursor = connection.execute(
                    """
                    INSERT INTO approval_requests (
                        audit_id,
                        status,
                        created_at
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        audit_id,
                        "PENDING",
                        timestamp
                    )
                )

                approval_id = approval_cursor.lastrowid

    # Return both IDs when requested

    if return_approval_id:

        return audit_id, approval_id

    # Preserve compatibility with existing callers

    return audit_id


def get_audit_logs(limit=100):

    initialize_database()

    with closing(get_connection()) as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM audit_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    logs = []

    for row in rows:

        record = dict(row)

        if record["amount"] is not None:
            record["amount"] = int(record["amount"])

        logs.append(record)

    return logs