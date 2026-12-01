from mcp.server.fastmcp import FastMCP

from src.tools.invoice_tools import (
    read_invoice
)

from src.tools.employee_tools import (
    read_employee
)


mcp = FastMCP(
    "AgentTrust Enterprise Tools"
)


@mcp.tool()
def get_invoice(invoice_id: str) -> dict:
    """
    Retrieve invoice information from
    the simulated enterprise ERP system.
    """

    return read_invoice(
        invoice_id=invoice_id
    )


@mcp.tool()
def get_employee(employee_id: str) -> dict:
    """
    Retrieve employee information from
    the simulated enterprise HR system.
    """

    return read_employee(
        employee_id=employee_id
    )


if __name__ == "__main__":

    mcp.run(
        transport="stdio"
    )