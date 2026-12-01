
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class AutonomousAgentRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )

    objective: str = Field(
        min_length=1,
        max_length=2000
    )


class MCPExecutionRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )

    tool_name: str = Field(
        min_length=1,
        max_length=100
    )

    arguments: dict[str, Any]
