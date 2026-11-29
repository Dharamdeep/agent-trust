from src.tools.invoice_tools import (
    read_invoice
)

from src.tools.payment_tools import (
    release_payment
)

from src.tools.employee_tools import (
    read_employee
)


class ToolExecutionNotFoundError(Exception):
    pass


_EXECUTION_REGISTRY = {

    "read_invoice": read_invoice,

    "release_payment": release_payment,

    "read_employee": read_employee

}


def get_tool_handler(name):

    if name not in _EXECUTION_REGISTRY:

        raise ToolExecutionNotFoundError(
            f"No execution handler registered "
            f"for tool: {name}"
        )

    return _EXECUTION_REGISTRY[name]