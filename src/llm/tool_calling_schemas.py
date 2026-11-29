from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class ToolCall(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    name: str = Field(
        min_length=1,
        max_length=100
    )

    arguments: dict[str, Any]


class ToolCallingResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    model: str

    content: str = ""

    tool_calls: list[ToolCall] = Field(
        default_factory=list
    )

    inference_time_seconds: float