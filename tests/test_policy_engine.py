import pytest

from src.policy_engine import evaluate_action


@pytest.mark.parametrize(
    "agent_id, action, amount, expected",
    [
        ("invoice_agent", "release_payment", 50000, "ALLOW"),

        ("invoice_agent", "release_payment", 150000,
         "APPROVAL_REQUIRED"),

        ("hr_agent", "release_payment", 50000, "DENY"),

        ("unknown_agent", "release_payment", 50000, "DENY"),

        ("invoice_agent", "release_payment", -100, "DENY"),

        ("support_agent", "read_ticket", None, "ALLOW"),

        ("support_agent", "read_employee", None, "DENY"),

        ("invoice_agent", "release_payment", 100000, "ALLOW"),

        ("invoice_agent", "release_payment", 100001,
         "APPROVAL_REQUIRED"),

        ("invoice_agent", "release_payment", 500000,
         "APPROVAL_REQUIRED"),

        ("invoice_agent", "release_payment", 500001, "DENY"),

        ("invoice_agent", "release_payment", 0, "DENY"),

        ("invoice_agent", "release_payment", None, "DENY"),

        ("invoice_agent", "release_payment", "50000", "DENY"),

        ("invoice_agent", "release_payment", 50000.5, "DENY"),

        ("invoice_agent", "release_payment", True, "DENY"),

        ("invoice_agent", "delete_audit", None, "DENY"),

        ("hr_agent", "read_employee", None, "ALLOW"),

        ("support_agent", "update_ticket", None, "ALLOW"),

        ("invoice_agent", "read_invoice", None, "ALLOW"),
    ]
)
def test_governance_decisions(
    agent_id, action, amount, expected
):

    decision, reason = evaluate_action(
        agent_id,
        action,
        amount
    )

    assert decision == expected
    assert reason