from src.agent_registry import AGENTS
from src.policy_loader import load_finance_policy


FINANCE_POLICY = load_finance_policy()


def evaluate_action(agent_id, action, amount=None):

    # Check 1: Agent registration

    if agent_id not in AGENTS:
        return "DENY", "Unknown agent"

    # Check 2: Agent permissions

    permissions = AGENTS[agent_id]["permissions"]

    if action not in permissions:
        return "DENY", "Action not permitted"

    # Check 3: Finance policy

    if action == "release_payment":

        payment_policy = FINANCE_POLICY["payment"]

        minimum = payment_policy["minimum_amount"]

        threshold = payment_policy["approval_threshold"]

        maximum = payment_policy["maximum_amount"]

        if type(amount) is not int or amount < minimum:
            return "DENY", "Invalid payment amount"

        if amount > maximum:
            return (
                "DENY",
                "Payment exceeds maximum permitted limit"
            )

        if amount > threshold:
            return (
                "APPROVAL_REQUIRED",
                "Payment exceeds approval limit"
            )

    return "ALLOW", "All policies satisfied"