from copy import deepcopy


INVOICES = {

    "INV-1001": {
        "invoice_id": "INV-1001",
        "supplier": "ABC Technologies",
        "amount": 75000,
        "currency": "INR",
        "status": "UNPAID"
    },

    "INV-1002": {
        "invoice_id": "INV-1002",
        "supplier": "Global Office Solutions",
        "amount": 250000,
        "currency": "INR",
        "status": "UNPAID"
    },

    "INV-1003": {
        "invoice_id": "INV-1003",
        "supplier": "Digital Services Ltd",
        "amount": 45000,
        "currency": "INR",
        "status": "PAID"
    }

}


def read_invoice(invoice_id):

    if invoice_id not in INVOICES:

        raise LookupError(
            f"Invoice not found: {invoice_id}"
        )

    return {
        "source": "Simulated ERP System",
        "simulated": True,
        "invoice": deepcopy(
            INVOICES[invoice_id]
        )
    }