from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictInt


class GovernanceRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    agent_id: str
    action: str
    amount: StrictInt | None = None


class GovernanceResponse(BaseModel):

    agent_id: str
    action: str

    decision: Literal[
        "ALLOW",
        "DENY",
        "APPROVAL_REQUIRED"
    ]

    reason: str