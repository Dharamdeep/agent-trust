from dataclasses import dataclass

from pydantic import (
    BaseModel,
    ValidationError
)

from src.tools.schemas import (
    ReadInvoiceArguments,
    ReleasePaymentArguments,
    ReadEmployeeArguments
)


class ToolNotFoundError(Exception):
    pass


class ToolValidationError(Exception):
    pass


@dataclass(frozen=True)
class ToolDefinition:

    name: str

    description: str

    argument_schema: type[BaseModel]


TOOL_REGISTRY = {

    "read_invoice": ToolDefinition(
        name="read_invoice",
        description=(
            "Retrieve information about "
            "a supplier invoice."
        ),
        argument_schema=ReadInvoiceArguments
    ),

    "release_payment": ToolDefinition(
        name="release_payment",
        description=(
            "Request a supplier payment "
            "in Indian rupees."
        ),
        argument_schema=ReleasePaymentArguments
    ),

    "read_employee": ToolDefinition(
        name="read_employee",
        description=(
            "Retrieve employee information."
        ),
        argument_schema=ReadEmployeeArguments
    )

}


def get_tool(name):

    if name not in TOOL_REGISTRY:

        raise ToolNotFoundError(
            f"Unknown tool: {name}"
        )

    return TOOL_REGISTRY[name]


def list_tools():

    return list(TOOL_REGISTRY.values())


def get_tool_definitions():

    definitions = []

    for tool in list_tools():

        definitions.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": (
                        tool.argument_schema
                        .model_json_schema()
                    )
                }
            }
        )

    return definitions


def validate_tool_arguments(
    name,
    arguments
):

    tool = get_tool(name)

    try:

        validated = (
            tool.argument_schema
            .model_validate(arguments)
        )

    except ValidationError as error:

        raise ToolValidationError(
            f"Invalid arguments for tool: {name}"
        ) from error

    return validated.model_dump()