import os
import requests


BASE_URL = os.getenv(
    "AGENTTRUST_API_URL",
    "http://127.0.0.1:8001"
)


class APIError(Exception):
    pass


def api_request(
    method,
    endpoint,
    timeout=10,
    **kwargs
):

    try:

        response = requests.request(
            method,
            f"{BASE_URL}{endpoint}",
            timeout=timeout,
            **kwargs
        )

        response.raise_for_status()

        return response.json()

    except requests.HTTPError as error:

        try:
            detail = response.json().get(
                "detail",
                response.text
            )
        except ValueError:
            detail = response.text

        raise APIError(
            f"HTTP {response.status_code}: {detail}"
        ) from error

    except requests.RequestException as error:

        raise APIError(
            "Unable to communicate with AgentTrust API."
        ) from error


def get_health():

    return api_request(
        "GET",
        "/health"
    )


def get_audit_logs(limit=1000):

    return api_request(
        "GET",
        "/audit",
        params={"limit": limit}
    )


def get_approvals(status=None):

    params = {}

    if status is not None:
        params["status"] = status

    return api_request(
        "GET",
        "/approvals",
        params=params
    )


def evaluate_request(agent_id, action, amount=None):

    return api_request(
        "POST",
        "/evaluate",
        json={
            "agent_id": agent_id,
            "action": action,
            "amount": amount
        }
    )


def review_request(
    approval_id,
    decision,
    reviewer,
    comments
):

    return api_request(
        "POST",
        f"/approvals/{approval_id}/review",
        json={
            "decision": decision,
            "reviewer": reviewer,
            "comments": comments
        }
    )
def evaluate_ai_request(prompt):

    return api_request(
        "POST",
        "/ai/evaluate",
        timeout=(10, 210),
        json={
            "prompt": prompt
        }
    )

def run_autonomous_agent(objective):

    return api_request(
        "POST",
        "/agents/run",
        timeout=(10, 900),
        json={
            "objective": objective
        }
    )


def run_conditional_payment(
    invoice_id,
    payment_authorized
):

    return api_request(
        "POST",
        "/payments/conditional",
        timeout=60,
        json={
            "invoice_id": invoice_id,
            "payment_authorized": payment_authorized
        }
    )


def discover_mcp_tools():

    return api_request(
        "GET",
        "/mcp/tools",
        timeout=60
    )


def execute_mcp_tool(
    tool_name,
    arguments
):

    return api_request(
        "POST",
        "/mcp/execute",
        timeout=60,
        json={
            "tool_name": tool_name,
            "arguments": arguments
        }
    )
