from dashboard.analytics import (
    calculate_metrics,
    calculate_agent_activity,
    filter_audit_logs
)


SAMPLE_LOGS = [
    {
        "agent_id": "invoice_agent",
        "decision": "ALLOW"
    },
    {
        "agent_id": "invoice_agent",
        "decision": "APPROVAL_REQUIRED"
    },
    {
        "agent_id": "hr_agent",
        "decision": "DENY"
    },
    {
        "agent_id": "support_agent",
        "decision": "ALLOW"
    }
]


SAMPLE_APPROVALS = [
    {"status": "PENDING"},
    {"status": "APPROVED"},
    {"status": "REJECTED"}
]


def test_empty_metrics():

    metrics = calculate_metrics([], [])

    assert metrics["total"] == 0
    assert metrics["allow_rate"] == 0
    assert metrics["deny_rate"] == 0


def test_total_requests():

    metrics = calculate_metrics(
        SAMPLE_LOGS,
        SAMPLE_APPROVALS
    )

    assert metrics["total"] == 4


def test_decision_counts():

    metrics = calculate_metrics(
        SAMPLE_LOGS,
        SAMPLE_APPROVALS
    )

    assert metrics["allowed"] == 2
    assert metrics["denied"] == 1
    assert metrics["approval_required"] == 1


def test_approval_counts():

    metrics = calculate_metrics(
        SAMPLE_LOGS,
        SAMPLE_APPROVALS
    )

    assert metrics["pending"] == 1
    assert metrics["approved"] == 1
    assert metrics["rejected"] == 1


def test_allow_rate():

    metrics = calculate_metrics(
        SAMPLE_LOGS,
        []
    )

    assert metrics["allow_rate"] == 50.0


def test_deny_rate():

    metrics = calculate_metrics(
        SAMPLE_LOGS,
        []
    )

    assert metrics["deny_rate"] == 25.0


def test_agent_activity():

    activity = calculate_agent_activity(
        SAMPLE_LOGS
    )

    assert len(activity) == 3
    assert activity[0]["agent_id"] == "invoice_agent"
    assert activity[0]["total"] == 2


def test_agent_decision_counts():

    activity = calculate_agent_activity(
        SAMPLE_LOGS
    )

    invoice = activity[0]

    assert invoice["allowed"] == 1
    assert invoice["approval_required"] == 1
    assert invoice["denied"] == 0


def test_empty_agent_activity():

    assert calculate_agent_activity([]) == []


def test_filter_by_agent():

    result = filter_audit_logs(
        SAMPLE_LOGS,
        agent="invoice_agent"
    )

    assert len(result) == 2


def test_filter_by_decision():

    result = filter_audit_logs(
        SAMPLE_LOGS,
        decision="DENY"
    )

    assert len(result) == 1
    assert result[0]["agent_id"] == "hr_agent"


def test_combined_filter():

    result = filter_audit_logs(
        SAMPLE_LOGS,
        agent="invoice_agent",
        decision="ALLOW"
    )

    assert len(result) == 1


def test_filter_no_matches():

    result = filter_audit_logs(
        SAMPLE_LOGS,
        agent="unknown_agent"
    )

    assert result == []


def test_filter_all():

    result = filter_audit_logs(
        SAMPLE_LOGS
    )

    assert result == SAMPLE_LOGS