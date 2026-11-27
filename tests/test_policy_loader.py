import pytest
import yaml

from src import policy_loader


# Test 1: Validate the original finance policy

def test_valid_finance_policy():

    policy = policy_loader.load_finance_policy()

    assert policy["policy_id"] == "FIN-001"
    assert policy["currency"] == "INR"
    assert policy["payment"]["approval_threshold"] == 100000


# Tests 2-5: Validate incorrect payment limits

@pytest.mark.parametrize(
    "minimum, threshold, maximum",
    [
        (1, 600000, 500000),
        (0, 100000, 500000),
        (1, "100000", 500000),
        (200000, 100000, 500000),
    ]
)
def test_invalid_policy_limits(
    tmp_path, monkeypatch,
    minimum, threshold, maximum
):

    invalid_policy = {
        "policy_id": "FIN-TEST",
        "currency": "INR",
        "payment": {
            "minimum_amount": minimum,
            "approval_threshold": threshold,
            "maximum_amount": maximum
        }
    }

    temporary_file = tmp_path / "test_policy.yaml"

    temporary_file.write_text(
        yaml.safe_dump(invalid_policy),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        policy_loader,
        "POLICY_PATH",
        temporary_file
    )

    with pytest.raises(ValueError):
        policy_loader.load_finance_policy()


# Test 6: Validate empty policy configuration

def test_empty_policy(tmp_path, monkeypatch):

    temporary_file = tmp_path / "empty_policy.yaml"

    temporary_file.write_text(
        "",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        policy_loader,
        "POLICY_PATH",
        temporary_file
    )

    with pytest.raises(
        ValueError,
        match="Invalid policy configuration"
    ):
        policy_loader.load_finance_policy()


# Test 7: Validate missing payment section

def test_missing_payment_section(tmp_path, monkeypatch):

    invalid_policy = {
        "policy_id": "FIN-TEST",
        "currency": "INR"
    }

    temporary_file = tmp_path / "missing_payment.yaml"

    temporary_file.write_text(
        yaml.safe_dump(invalid_policy),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        policy_loader,
        "POLICY_PATH",
        temporary_file
    )

    with pytest.raises(
        ValueError,
        match="Payment policy is missing"
    ):
        policy_loader.load_finance_policy()


# Test 8: Validate unsupported currency

def test_unsupported_currency(tmp_path, monkeypatch):

    invalid_policy = {
        "policy_id": "FIN-TEST",
        "currency": "USD",
        "payment": {
            "minimum_amount": 1,
            "approval_threshold": 100000,
            "maximum_amount": 500000
        }
    }

    temporary_file = tmp_path / "invalid_currency.yaml"

    temporary_file.write_text(
        yaml.safe_dump(invalid_policy),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        policy_loader,
        "POLICY_PATH",
        temporary_file
    )

    with pytest.raises(
        ValueError,
        match="Unsupported policy currency"
    ):
        policy_loader.load_finance_policy()