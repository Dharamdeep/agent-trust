import re

from decimal import Decimal


UNIT_MULTIPLIERS = {
    "thousand": Decimal("1000"),
    "thousands": Decimal("1000"),
    "lakh": Decimal("100000"),
    "lakhs": Decimal("100000"),
    "lac": Decimal("100000"),
    "lacs": Decimal("100000"),
    "crore": Decimal("10000000"),
    "crores": Decimal("10000000"),
    "million": Decimal("1000000"),
    "millions": Decimal("1000000"),
    "billion": Decimal("1000000000"),
    "billions": Decimal("1000000000")
}


AMOUNT_PATTERN = re.compile(
    r"(?<![\w.,+\-])"
    r"(\d+(?:\.\d+)?)\s*"
    r"(thousands?|lakhs?|lacs?|"
    r"crores?|millions?|billions?)\b",
    re.IGNORECASE
)


def normalize_instruction(prompt: str) -> str:

    def convert_amount(match):

        number = Decimal(match.group(1))

        unit = match.group(2).lower()

        multiplier = UNIT_MULTIPLIERS[unit]

        amount = number * multiplier

        if amount != amount.to_integral_value():

            raise ValueError(
                "Fractional rupees are not supported"
            )

        return str(int(amount))

    return AMOUNT_PATTERN.sub(
        convert_amount,
        prompt
    )


def extract_amounts(prompt: str) -> list[int]:

    normalized = normalize_instruction(prompt)

    pattern = (
        r"(?<![\w.,])"
        r"[-+]?\d+(?:,\d+)*(?:\.\d+)?"
        r"(?![\w.,])"
    )

    matches = re.findall(pattern, normalized)

    amounts = []

    for match in matches:

        value = Decimal(
            match.replace(",", "")
        )

        if value != value.to_integral_value():

            raise ValueError(
                "Fractional amounts are not supported"
            )

        amounts.append(int(value))

    return amounts