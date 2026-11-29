import pytest

from src.tools.invoice_tools import (
    read_invoice
)

from src.tools.payment_tools import (
    release_payment
)

from src.tools.employee_tools import (
    read_employee
)

from src.tools.execution_registry import (
    get_tool_handler,
    ToolExecutionNotFoundError
)


@pytest.mark.parametrize(
    "invoice_id",
    [
        "INV-1001",
        "INV-1002",
        "INV-1003"
    ]
)
def test_read_valid_invoice(invoice_id):

    result = read_invoice(invoice_id)

    assert result["simulated"] is True

    assert result["invoice"]["invoice_id"] == (
        invoice_id
    )


def test_unknown_invoice():

    with pytest.raises(LookupError):

        read_invoice("INV-9999")


def test_invoice_data_isolation():

    result = read_invoice("INV-1001")

    result["invoice"]["amount"] = 1

    original = read_invoice("INV-1001")

    assert original["invoice"]["amount"] == 75000


def test_simulated_payment():

    result = release_payment(50000)

    assert result["amount"] == 50000

    assert result["simulated"] is True

    assert result["status"] == (
        "SIMULATED_SUCCESS"
    )

    assert result["actual_funds_transferred"] is False

    assert result["transaction_id"].startswith(
        "SIM-PAY-"
    )


def test_unique_transaction_ids():

    first = release_payment(50000)

    second = release_payment(50000)

    assert first["transaction_id"] != (
        second["transaction_id"]
    )


@pytest.mark.parametrize(
    "amount",
    [
        0,
        -100,
        "50000",
        True,
        10.5,
        None
    ]
)
def test_invalid_payment_amount(amount):

    with pytest.raises(ValueError):

        release_payment(amount)


@pytest.mark.parametrize(
    "employee_id",
    [
        "EMP-101",
        "EMP-102"
    ]
)
def test_read_valid_employee(employee_id):

    result = read_employee(employee_id)

    assert result["simulated"] is True

    assert result["employee"]["employee_id"] == (
        employee_id
    )


def test_unknown_employee():

    with pytest.raises(LookupError):

        read_employee("EMP-999")


def test_employee_data_isolation():

    result = read_employee("EMP-101")

    result["employee"]["department"] = "Changed"

    original = read_employee("EMP-101")

    assert original["employee"]["department"] == (
        "Finance"
    )


@pytest.mark.parametrize(
    "name, expected_handler",
    [
        ("read_invoice", read_invoice),

        ("release_payment", release_payment),

        ("read_employee", read_employee)
    ]
)
def test_registered_handlers(
    name,
    expected_handler
):

    assert get_tool_handler(name) is expected_handler


def test_unknown_execution_handler():

    with pytest.raises(
        ToolExecutionNotFoundError
    ):

        get_tool_handler("delete_database")