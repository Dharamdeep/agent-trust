AGENTS = {
    "invoice_agent": {
        "name": "Invoice Processing Agent",
        "permissions": [
            "read_invoice",
            "release_payment"
        ]
    },

    "hr_agent": {
        "name": "Human Resources Agent",
        "permissions": [
            "read_employee"
        ]
    },

    "support_agent": {
        "name": "Customer Support Agent",
        "permissions": [
            "read_ticket",
            "update_ticket"
        ]
    }
}