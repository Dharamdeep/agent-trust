import pytest

from pathlib import Path

from streamlit.testing.v1 import AppTest

from dashboard import api_client


APP_PATH = (
    Path(__file__).resolve().parent.parent
    / "dashboard"
    / "app.py"
)


@pytest.fixture
def mock_backend(monkeypatch):

    monkeypatch.setattr(
        api_client,
        "get_health",
        lambda: {"status": "healthy"}
    )

    monkeypatch.setattr(
        api_client,
        "get_audit_logs",
        lambda: []
    )

    monkeypatch.setattr(
        api_client,
        "get_approvals",
        lambda: []
    )

    monkeypatch.setattr(
        api_client,
        "evaluate_request",
        lambda **kwargs: {
            "audit_id": 1,
            "agent_id": kwargs["agent_id"],
            "action": kwargs["action"],
            "decision": "ALLOW",
            "reason": "All policies satisfied"
        }
    )


def test_dashboard_loads(mock_backend):

    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()

    assert len(app.exception) == 0


def test_overview_title(mock_backend):

    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()

    assert app.title[0].value == (
        "Governance Intelligence"
    )


def test_empty_dashboard_metrics(mock_backend):

    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()

    metrics = {
        item.label: item.value
        for item in app.metric
    }

    assert metrics["Total Requests"] == "0"
    assert metrics["Allowed"] == "0"
    assert metrics["Denied"] == "0"


@pytest.mark.parametrize(
    "page, expected_title",
    [
        (
            "Policy Playground",
            "Policy Playground"
        ),
        (
            "Approval Centre",
            "Human Approval Centre"
        ),
        (
            "Audit Explorer",
            "Audit Explorer"
        )
    ]
)
def test_navigation(
    mock_backend,
    page,
    expected_title
):

    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()

    app.sidebar.radio[0].set_value(
        page
    ).run()

    assert len(app.exception) == 0

    assert app.title[0].value == (
        expected_title
    )


def test_backend_unavailable(
    mock_backend,
    monkeypatch
):

    def failing_health():

        raise api_client.APIError(
            "Backend unavailable"
        )

    monkeypatch.setattr(
        api_client,
        "get_health",
        failing_health
    )

    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30
    ).run()

    assert len(app.exception) == 0

    assert len(app.error) > 0