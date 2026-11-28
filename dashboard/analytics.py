DECISION_TYPES = (
    "ALLOW",
    "APPROVAL_REQUIRED",
    "DENY"
)


def calculate_metrics(logs, approvals):

    total = len(logs)

    allowed = sum(
        item["decision"] == "ALLOW"
        for item in logs
    )

    denied = sum(
        item["decision"] == "DENY"
        for item in logs
    )

    approval_required = sum(
        item["decision"] == "APPROVAL_REQUIRED"
        for item in logs
    )

    pending = sum(
        item["status"] == "PENDING"
        for item in approvals
    )

    approved = sum(
        item["status"] == "APPROVED"
        for item in approvals
    )

    rejected = sum(
        item["status"] == "REJECTED"
        for item in approvals
    )

    return {
        "total": total,
        "allowed": allowed,
        "denied": denied,
        "approval_required": approval_required,
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
        "allow_rate": (
            round(allowed / total * 100, 2)
            if total else 0.0
        ),
        "deny_rate": (
            round(denied / total * 100, 2)
            if total else 0.0
        )
    }


def calculate_agent_activity(logs):

    activity = {}

    for item in logs:

        agent = item["agent_id"]

        if agent not in activity:

            activity[agent] = {
                "agent_id": agent,
                "total": 0,
                "allowed": 0,
                "denied": 0,
                "approval_required": 0
            }

        activity[agent]["total"] += 1

        if item["decision"] == "ALLOW":

            activity[agent]["allowed"] += 1

        elif item["decision"] == "DENY":

            activity[agent]["denied"] += 1

        elif item["decision"] == "APPROVAL_REQUIRED":

            activity[agent]["approval_required"] += 1

    return sorted(
        activity.values(),
        key=lambda item: item["total"],
        reverse=True
    )


def filter_audit_logs(
    logs,
    agent="All",
    decision="All"
):

    return [
        item for item in logs
        if (
            agent == "All"
            or item["agent_id"] == agent
        )
        and (
            decision == "All"
            or item["decision"] == decision
        )
    ]