from uuid import uuid4

from datetime import datetime, timezone


def release_payment(amount):

    if type(amount) is not int or amount <= 0:

        raise ValueError(
            "Payment amount must be "
            "a positive integer"
        )

    transaction_id = (
        f"SIM-PAY-{uuid4().hex[:12].upper()}"
    )

    return {

        "source": "Simulated Payment System",

        "simulated": True,

        "transaction_id": transaction_id,

        "amount": amount,

        "currency": "INR",

        "status": "SIMULATED_SUCCESS",

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "actual_funds_transferred": False

    }