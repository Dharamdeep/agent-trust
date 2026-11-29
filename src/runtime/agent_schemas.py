from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

from src.runtime.execution_schemas import (
    ExecutionBatchResult
)

from src.llm.tool_calling_schemas import (
    ToolCall
)


class AgentIteration(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    iteration: int

    assistant_message: str

    proposed_calls: int

    proposed_tool_calls: list[ToolCall] = Field(
        default_factory=list
    )

    inference_time_seconds: float

    execution: ExecutionBatchResult | None = None


class AgentRunResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    run_id: str

    agent_id: str

    objective: str

    model: str

    status: Literal[
        "COMPLETED",
        "LIMIT_REACHED",
        "BLOCKED",
        "PENDING_APPROVAL",
        "FAILED"
    ]

    final_response: str

    iterations: list[AgentIteration] = Field(
        default_factory=list
    )

    total_iterations: int

    total_tool_calls: int

    simulated: Literal[True] = True