from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictInt,
    Field
)


class GovernanceRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    agent_id: str
    action: str
    amount: StrictInt | None = None


class GovernanceResponse(BaseModel):

    audit_id: int
    approval_id: int | None = None
    agent_id: str
    action: str

    decision: Literal[
        "ALLOW",
        "DENY",
        "APPROVAL_REQUIRED"
    ]

    reason: str


class AuditRecord(BaseModel):

    id: int
    timestamp: str
    agent_id: str
    action: str
    amount: int | None
    decision: str
    reason: str
    policy_id: str
    policy_version: str


class ApprovalReviewRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    decision: Literal[
        "APPROVED",
        "REJECTED"
    ]

    reviewer: str = Field(
        min_length=1,
        max_length=100
    )

    comments: str = Field(
        min_length=1,
        max_length=1000
    )


class ApprovalRecord(BaseModel):

    id: int
    audit_id: int

    status: Literal[
        "PENDING",
        "APPROVED",
        "REJECTED"
    ]

    created_at: str

    reviewer: str | None
    comments: str | None
    reviewed_at: str | None

    agent_id: str
    action: str
    amount: int | None

    policy_id: str
    policy_version: str