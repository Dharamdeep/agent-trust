import sqlite3
from pathlib import Path
from contextlib import closing


DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "agenttrust.db"
)


def get_connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    amount TEXT,
                    decision TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    policy_id TEXT NOT NULL,
                    policy_version TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS approval_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    audit_id INTEGER NOT NULL UNIQUE,

                    status TEXT NOT NULL
                        CHECK (
                            status IN (
                                'PENDING',
                                'APPROVED',
                                'REJECTED'
                            )
                        ),

                    created_at TEXT NOT NULL,
                    reviewer TEXT,
                    comments TEXT,
                    reviewed_at TEXT,

                    FOREIGN KEY (audit_id)
                        REFERENCES audit_logs(id)
                )
            """)