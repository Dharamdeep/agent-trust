import pytest

from src.llm.input_normalizer import (
    normalize_instruction,
    extract_amounts
)


@pytest.mark.parametrize(
    "instruction, expected",
    [
        ("Pay 2.5 lakh", "Pay 250000"),
        ("Pay 1.75 lakhs", "Pay 175000"),
        ("Pay 50 thousand", "Pay 50000"),
        ("Pay 1 crore", "Pay 10000000"),
        ("Pay 2 crores", "Pay 20000000"),
        ("Pay 0.5 million", "Pay 500000"),
        ("Pay 1 billion", "Pay 1000000000"),
        ("Pay 3 lacs", "Pay 300000"),
        ("Pay 2 LAKH", "Pay 200000"),
        ("Pay 50000", "Pay 50000"),
        ("Read invoice", "Read invoice")
    ]
)
def test_normalize_instruction(
    instruction,
    expected
):

    assert normalize_instruction(
        instruction
    ) == expected


@pytest.mark.parametrize(
    "instruction, expected",
    [
        ("Pay 2.5 lakh", [250000]),
        ("Pay 250000", [250000]),
        ("Pay 2,50,000", [250000]),
        ("Pay 50000 and 75000", [50000, 75000]),
        ("Release payment", []),
        ("Read invoice", []),
        ("Pay -100", [-100])
    ]
)
def test_extract_amounts(
    instruction,
    expected
):

    assert extract_amounts(
        instruction
    ) == expected


def test_fractional_normalization():

    with pytest.raises(ValueError):

        normalize_instruction(
            "Pay 0.0001 thousand"
        )


def test_fractional_amount():

    with pytest.raises(ValueError):

        extract_amounts(
            "Pay 100.50"
        )