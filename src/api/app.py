from fastapi import FastAPI

from src.api.schemas import (
    GovernanceRequest,
    GovernanceResponse
)

from src.policy_engine import evaluate_action


app = FastAPI(
    title="AgentTrust",
    description=(
        "Enterprise AI Agent Governance API. "
        "Evaluates agent permissions and business policies."
    ),
    version="0.1.0"
)


@app.get("/")
def root():

    return {
        "service": "AgentTrust",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


@app.post(
    "/evaluate",
    response_model=GovernanceResponse
)
def evaluate(request: GovernanceRequest):

    decision, reason = evaluate_action(
        agent_id=request.agent_id,
        action=request.action,
        amount=request.amount
    )

    return GovernanceResponse(
        agent_id=request.agent_id,
        action=request.action,
        decision=decision,
        reason=reason
    )