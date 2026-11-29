from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class GovernedToolCall(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    agent_id: str

    tool_name: str

    arguments: dict[str, Any]

    decision: Literal[
        "ALLOW",
        "DENY",
        "APPROVAL_REQUIRED"
    ]

    reason: str

    audit_id: int

    approval_id: int | None = None

    execution_permitted: bool

    execution_performed: Literal[False] = False


class GovernanceBatchResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    agent_id: str

    tool_calls: list[GovernedToolCall] = Field(
        default_factory=list
    )

    total_calls: int

    allowed_calls: int

    denied_calls: int

    approval_required_calls: int

    execution_performed: Literal[False] = False