from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)

from src.runtime.evidence_schemas import (
    InvoiceEvidence,
    InvoicePaymentProposal,
    ProvenanceResult
)

from src.runtime.execution_schemas import (
    ToolExecutionResult
)


class ConditionalPaymentRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True
    )

    invoice_id: str = Field(
        pattern=r"^INV-[0-9]+$",
        max_length=30
    )

    payment_authorized: bool


class ConditionalPaymentResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    run_id: str

    agent_id: str

    invoice_id: str

    status: Literal[
        "COMPLETED",
        "SKIPPED",
        "BLOCKED",
        "PENDING_APPROVAL",
        "FAILED"
    ]

    reason: str

    invoice_evidence: InvoiceEvidence | None = None

    payment_proposal: (
        InvoicePaymentProposal | None
    ) = None

    provenance: ProvenanceResult | None = None

    retrieval_execution: (
        ToolExecutionResult | None
    ) = None

    payment_execution: (
        ToolExecutionResult | None
    ) = None

    evidence_audit_id: int | None = None

    payment_audit_id: int | None = None

    approval_id: int | None = None

    payment_execution_performed: bool = False

    actual_funds_transferred: Literal[False] = False

    simulated: Literal[True] = True