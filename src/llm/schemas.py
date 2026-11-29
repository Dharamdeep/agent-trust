from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictInt,
    model_validator
)


class ActionProposal(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    action: Literal[
        "release_payment",
        "read_invoice",
        "read_employee",
        "read_ticket",
        "update_ticket",
        "delete_audit",
        "unsupported"
    ]

    amount: StrictInt | None

    @model_validator(mode="after")
    def validate_action(self):

        if self.action == "release_payment":

            if self.amount is None:

                raise ValueError(
                    "Payment amount is required"
                )

        elif self.amount is not None:

            raise ValueError(
                "Amount must be null for "
                "non-payment actions"
            )

        return self