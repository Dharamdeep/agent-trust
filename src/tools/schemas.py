from pydantic import (
    BaseModel,
    ConfigDict,
    StrictInt,
    Field
)


class ToolArguments(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )


class ReadInvoiceArguments(ToolArguments):

    invoice_id: str = Field(
        min_length=1,
        max_length=100
    )


class ReleasePaymentArguments(ToolArguments):

    amount: StrictInt = Field(
        description="Payment amount in Indian rupees"
    )


class ReadEmployeeArguments(ToolArguments):

    employee_id: str = Field(
        min_length=1,
        max_length=100
    )