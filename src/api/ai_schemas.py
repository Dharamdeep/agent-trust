from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class AIRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    prompt: str = Field(
        min_length=1,
        max_length=2000
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value):

        value = value.strip()

        if not value:

            raise ValueError(
                "Business instruction cannot be empty"
            )

        return value