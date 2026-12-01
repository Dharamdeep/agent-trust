from unittest.mock import Mock

from streamlit.testing.v1 import AppTest

import dashboard.agent_studio as agent_studio
import dashboard.payment_studio as payment_studio
import dashboard.mcp_studio as mcp_studio


def agent_page():
    from dashboard.agent_studio import show_agent_studio
    show_agent_studio()


def payment_page():
    from dashboard.payment_studio import show_payment_studio
    show_payment_studio()


def mcp_page():
    from dashboard.mcp_studio import show_mcp_studio
    show_mcp_studio()


def test_agent_studio_loads():
    app = AppTest.from_function(agent_page).run()
    assert len(app.exception) == 0
    assert app.title[0].value == 'Autonomous Agent Studio'


def test_payment_studio_loads():
    app = AppTest.from_function(payment_page).run()
    assert len(app.exception) == 0
    assert app.title[0].value == 'Governed Payment Studio'


def test_mcp_studio_loads():
    app = AppTest.from_function(mcp_page).run()
    assert len(app.exception) == 0
    assert app.title[0].value == 'MCP Governance Studio'


def test_agent_execution(monkeypatch):
    mock_run = Mock(return_value={
        'run_id': 'test-run',
        'status': 'COMPLETED',
        'total_iterations': 1,
        'total_tool_calls': 1,
        'final_response': 'Verified Invoice Summary: INV-1001',
        'iterations': [],
    })
    monkeypatch.setattr(agent_studio, 'run_autonomous_agent', mock_run)
    app = AppTest.from_function(agent_page).run()
    app.button[0].click().run()
    assert len(app.exception) == 0
    mock_run.assert_called_once_with(
        'Retrieve invoice INV-1001 and summarize its details.'
    )
    assert any(metric.value == 'COMPLETED' for metric in app.metric)
    app.run()
    assert len(app.exception) == 0
    mock_run.assert_called_once()


def test_payment_approval(monkeypatch):
    mock_run = Mock(return_value={
        'run_id': 'payment-test',
        'status': 'PENDING_APPROVAL',
        'reason': 'Human approval required',
        'approval_id': 25,
        'evidence_audit_id': 40,
        'payment_audit_id': 41,
        'payment_execution_performed': False,
        'actual_funds_transferred': False,
    })
    monkeypatch.setattr(payment_studio, 'run_conditional_payment', mock_run)
    app = AppTest.from_function(payment_page).run()
    app.selectbox[0].select('INV-1002')
    app.checkbox[0].check()
    app.button[0].click().run()
    assert len(app.exception) == 0
    mock_run.assert_called_once_with('INV-1002', True)
    assert any('PENDING_APPROVAL' in item.value for item in app.warning)
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics['Approval ID'] == '25'
    assert metrics['Payment Audit ID'] == '41'
    assert metrics['Evidence Audit ID'] == '40'
    assert metrics['Actual Funds Transferred'] == 'No'


def test_mcp_discovery(monkeypatch):
    mock_discovery = Mock(return_value={
        'tool_count': 2,
        'tools': [{'name': 'get_invoice'}, {'name': 'get_employee'}],
    })
    monkeypatch.setattr(mcp_studio, 'discover_mcp_tools', mock_discovery)
    app = AppTest.from_function(mcp_page).run()
    app.button[0].click().run()
    assert len(app.exception) == 0
    mock_discovery.assert_called_once()
    assert any('Discovered 2 tools' in item.value for item in app.success)


def test_mcp_unauthorized_execution(monkeypatch):
    mock_execute = Mock(return_value={
        'mcp_tool': 'get_employee',
        'status': 'BLOCKED',
        'governance': {'decision': 'DENY', 'audit_id': 51},
        'execution_performed': False,
        'output': None,
        'error': 'Action not permitted',
    })
    monkeypatch.setattr(mcp_studio, 'execute_mcp_tool', mock_execute)
    app = AppTest.from_function(mcp_page).run()
    app.selectbox[0].select('Unauthorized employee retrieval').run()
    app.button[1].click().run()
    assert len(app.exception) == 0
    mock_execute.assert_called_once_with('get_employee', {'employee_id': 'EMP-101'})
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics['Execution Status'] == 'BLOCKED'
    assert metrics['Governance Decision'] == 'DENY'
    assert metrics['Audit ID'] == '51'
