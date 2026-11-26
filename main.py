from src.policy_engine import evaluate_action
from src.policy_loader import load_finance_policy


policy = load_finance_policy()

print("Welcome to AgentTrust")
print("=====================")

print("Policy:", policy["policy_name"])
print("Version:", policy["version"])


test_requests = [
    ("invoice_agent", "release_payment", 50000),
    ("invoice_agent", "release_payment", 150000),
    ("hr_agent", "release_payment", 50000),
    ("unknown_agent", "release_payment", 50000),
    ("invoice_agent", "release_payment", -100),
    ("support_agent", "read_ticket", None),
    ("support_agent", "read_employee", None),
    ("invoice_agent", "release_payment", 100000),
    ("invoice_agent", "release_payment", 500000),
    ("invoice_agent", "release_payment", 600000),
    ("invoice_agent", "release_payment", 0),
    ("invoice_agent", "release_payment", None)
]


for agent_id, action, amount in test_requests:

    decision, reason = evaluate_action(
        agent_id,
        action,
        amount
    )

    print("\nAgent:", agent_id)
    print("Action:", action)
    print("Amount:", amount)
    print("Decision:", decision)
    print("Reason:", reason)
    print("---------------------")