def evaluate_payment(amount):

    if amount <= 0:
        return "DENY"

    elif amount > 100000:
        return "APPROVAL_REQUIRED"

    else:
        return "ALLOW"


print(evaluate_payment(50000))
print(evaluate_payment(150000))
print(evaluate_payment(-100))