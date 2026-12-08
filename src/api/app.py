import sqlite3

from typing import Literal
from src.api.ai_routes import build_ai_router
from src.api.studio_routes import router as studio_router

from fastapi import (
    FastAPI,
    HTTPException,
    Query
)

from src.api.schemas import (
    GovernanceRequest,
    GovernanceResponse,
    AuditRecord,
    ApprovalReviewRequest,
    ApprovalRecord
)

from src.policy_engine import (
    evaluate_action,
    FINANCE_POLICY
)

from src.audit_logger import (
    log_decision,
    get_audit_logs
)

from src.approval_manager import (
    get_approvals,
    review_approval,
    ApprovalNotFoundError,
    ApprovalAlreadyReviewedError
)


app = FastAPI(
    title="AgentTrust",
    description=(
        "Enterprise AI Agent Governance API. "
        "Policy enforcement, audit logging "
        "and human approval workflows."
    ),
    version="1.0.0",
)


@app.get("/")
def root():

    return {
        "service": "AgentTrust",
        "version": "1.0.0",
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

    try:

        audit_id, approval_id = log_decision(
            agent_id=request.agent_id,
            action=request.action,
            amount=request.amount,
            decision=decision,
            reason=reason,
            policy_id=FINANCE_POLICY["policy_id"],
            policy_version=FINANCE_POLICY["version"],
            return_approval_id=True
        )

    except (sqlite3.Error, OSError):

        raise HTTPException(
            status_code=503,
            detail="Audit storage unavailable"
        )

    return GovernanceResponse(
        audit_id=audit_id,
        approval_id=approval_id,
        agent_id=request.agent_id,
        action=request.action,
        decision=decision,
        reason=reason
    )


@app.get(
    "/audit",
    response_model=list[AuditRecord]
)
def audit_history(
    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    )
):

    try:

        return get_audit_logs(limit)

    except (sqlite3.Error, OSError):

        raise HTTPException(
            status_code=503,
            detail="Audit storage unavailable"
        )


@app.get(
    "/approvals",
    response_model=list[ApprovalRecord]
)
def approval_history(
    status: Literal[
        "PENDING",
        "APPROVED",
        "REJECTED"
    ] | None = None
):

    try:

        return get_approvals(status)

    except (sqlite3.Error, OSError):

        raise HTTPException(
            status_code=503,
            detail="Approval storage unavailable"
        )


@app.post(
    "/approvals/{approval_id}/review",
    response_model=ApprovalRecord
)
def review(
    approval_id: int,
    request: ApprovalReviewRequest
):

    try:

        return review_approval(
            approval_id=approval_id,
            decision=request.decision,
            reviewer=request.reviewer,
            comments=request.comments
        )

    except ApprovalNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ApprovalAlreadyReviewedError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except (sqlite3.Error, OSError):

        raise HTTPException(
            status_code=503,
            detail="Approval storage unavailable"
        )


app.include_router(
    build_ai_router(
        evaluate,
        GovernanceRequest
    )
)
app.include_router(studio_router)