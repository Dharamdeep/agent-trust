from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class ToolExecutionResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    agent_id: str

    tool_name: str

    arguments: dict[str, Any]

    governance_decision: Literal[
        "ALLOW",
        "DENY",
        "APPROVAL_REQUIRED"
    ]

    audit_id: int

    approval_id: int | None = None

    status: Literal[
        "EXECUTED",
        "BLOCKED",
        "PENDING_APPROVAL",
        "FAILED"
    ]

    execution_performed: bool

    simulated: Literal[True] = True

    output: dict[str, Any] | None = None

    error: str | None = None

    execution_time_seconds: float = 0.0


class ExecutionBatchResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    agent_id: str

    results: list[ToolExecutionResult] = Field(
        default_factory=list
    )

    total_calls: int

    executed_calls: int

    blocked_calls: int

    pending_approval_calls: int

    failed_calls: int

    simulated: Literal[True] = True