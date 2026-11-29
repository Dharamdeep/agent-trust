from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt
)


class InvoiceEvidence(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True
    )

    run_id: str = Field(min_length=1)

    agent_id: str = Field(min_length=1)

    invoice_id: str = Field(min_length=1)

    amount: StrictInt = Field(gt=0)

    currency: Literal["INR"]

    status: Literal[
        "PAID",
        "UNPAID"
    ]

    source: Literal["read_invoice"]

    audit_id: StrictInt = Field(gt=0)


class PaymentIntent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True
    )

    run_id: str = Field(min_length=1)

    agent_id: str = Field(min_length=1)

    invoice_id: str = Field(min_length=1)

    operation: Literal["PAY_IF_UNPAID"]


class InvoicePaymentProposal(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True
    )

    invoice_id: str = Field(min_length=1)

    amount: StrictInt = Field(gt=0)

    currency: Literal["INR"]


class ProvenanceResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True
    )

    valid: bool

    reason: str

    evidence_audit_id: int | None = None