from src.agent_registry import AGENTS


def evaluate_action(agent_id, action, amount=None):

    # Check 1: Is the agent registered?

    if agent_id not in AGENTS:
        return "DENY", "Unknown agent"

    # Check 2: Is the action permitted?

    permissions = AGENTS[agent_id]["permissions"]

    if action not in permissions:
        return "DENY", "Action not permitted"

    # Check 3: Apply payment business rules

    if action == "release_payment":

        if type(amount) is not int or amount <= 0:
            return "DENY", "Invalid payment amount"

        if amount > 100000:
            return (
                "APPROVAL_REQUIRED",
                "Payment exceeds approval limit"
            )

    # All applicable checks passed

    return "ALLOW", "All policies satisfied"