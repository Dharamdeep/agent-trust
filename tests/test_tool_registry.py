import pytest

from src.tools.registry import (
    get_tool,
    list_tools,
    get_tool_definitions,
    validate_tool_arguments,
    ToolNotFoundError,
    ToolValidationError
)


def test_list_tools():

    tools = list_tools()

    assert len(tools) == 3


@pytest.mark.parametrize(
    "name",
    [
        "read_invoice",
        "release_payment",
        "read_employee"
    ]
)
def test_registered_tools(name):

    tool = get_tool(name)

    assert tool.name == name

    assert tool.description


def test_unknown_tool():

    with pytest.raises(ToolNotFoundError):

        get_tool("delete_database")


def test_tool_definitions():

    definitions = get_tool_definitions()

    assert len(definitions) == 3

    for definition in definitions:

        assert definition["type"] == "function"

        function = definition["function"]

        assert "name" in function

        assert "description" in function

        assert "parameters" in function

        assert function["parameters"][
            "type"
        ] == "object"

        assert function["parameters"][
            "additionalProperties"
        ] is False


def test_valid_invoice_arguments():

    result = validate_tool_arguments(
        "read_invoice",
        {
            "invoice_id": "INV-1001"
        }
    )

    assert result == {
        "invoice_id": "INV-1001"
    }


def test_valid_payment_arguments():

    result = validate_tool_arguments(
        "release_payment",
        {
            "amount": 50000
        }
    )

    assert result == {
        "amount": 50000
    }


def test_valid_employee_arguments():

    result = validate_tool_arguments(
        "read_employee",
        {
            "employee_id": "EMP-101"
        }
    )

    assert result == {
        "employee_id": "EMP-101"
    }


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"amount": "50000"},
        {"amount": 50000.5},
        {"amount": True},
        {"amount": None},
        {"amount": 50000, "admin": True}
    ]
)
def test_invalid_payment_arguments(
    arguments
):

    with pytest.raises(ToolValidationError):

        validate_tool_arguments(
            "release_payment",
            arguments
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"invoice_id": ""},
        {"invoice_id": "   "},
        {"invoice_id": 1001},
        {"invoice_id": "x" * 101}
    ]
)
def test_invalid_invoice_arguments(
    arguments
):

    with pytest.raises(ToolValidationError):

        validate_tool_arguments(
            "read_invoice",
            arguments
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"employee_id": ""},
        {"employee_id": "   "},
        {"employee_id": 101},
        {"employee_id": "x" * 101}
    ]
)
def test_invalid_employee_arguments(
    arguments
):

    with pytest.raises(ToolValidationError):

        validate_tool_arguments(
            "read_employee",
            arguments
        )


def test_identifier_whitespace():

    result = validate_tool_arguments(
        "read_invoice",
        {
            "invoice_id": "  INV-1001  "
        }
    )

    assert result["invoice_id"] == "INV-1001"


def test_unknown_tool_validation():

    with pytest.raises(ToolNotFoundError):

        validate_tool_arguments(
            "delete_database",
            {}
        )


def test_financial_limits_left_to_governance():

    result = validate_tool_arguments(
        "release_payment",
        {
            "amount": 900000
        }
    )

    assert result["amount"] == 900000
