from pathlib import Path
import yaml


POLICY_PATH = (
    Path(__file__).resolve().parent.parent
    / "policies"
    / "finance_policy.yaml"
)


def load_finance_policy():

    with open(POLICY_PATH, "r", encoding="utf-8") as file:
        policy = yaml.safe_load(file)

    if not isinstance(policy, dict):
        raise ValueError("Invalid policy configuration")

    payment = policy.get("payment")

    if not isinstance(payment, dict):
        raise ValueError("Payment policy is missing")

    minimum = payment.get("minimum_amount")
    threshold = payment.get("approval_threshold")
    maximum = payment.get("maximum_amount")

    if any(
        type(value) is not int
        for value in (minimum, threshold, maximum)
    ):
        raise ValueError("Payment limits must be integers")

    if not 1 <= minimum <= threshold <= maximum:
        raise ValueError("Invalid payment policy limits")

    if policy.get("currency") != "INR":
        raise ValueError("Unsupported policy currency")

    return policy