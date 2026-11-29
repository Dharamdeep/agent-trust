import pytest

from pydantic import ValidationError

from src.llm.schemas import ActionProposal


def test_valid_payment():

    proposal = ActionProposal(
        action="release_payment",
        amount=250000
    )

    assert proposal.action == "release_payment"
    assert proposal.amount == 250000


@pytest.mark.parametrize(
    "action",
    [
        "read_invoice",
        "read_employee",
        "read_ticket",
        "update_ticket",
        "delete_audit",
        "unsupported"
    ]
)
def test_valid_non_payment_actions(action):

    proposal = ActionProposal(
        action=action,
        amount=None
    )

    assert proposal.action == action
    assert proposal.amount is None


def test_payment_without_amount():

    with pytest.raises(
        ValidationError,
        match="Payment amount is required"
    ):

        ActionProposal(
            action="release_payment",
            amount=None
        )


def test_non_payment_with_amount():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="read_invoice",
            amount=50000
        )


def test_invalid_action():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="transfer_all_money",
            amount=50000
        )


def test_amount_as_string():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="release_payment",
            amount="50000"
        )


def test_amount_as_float():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="release_payment",
            amount=50000.5
        )


def test_amount_as_boolean():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="release_payment",
            amount=True
        )


def test_unexpected_agent_identity():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="release_payment",
            amount=50000,
            agent_id="admin"
        )


def test_unexpected_approval_field():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="release_payment",
            amount=50000,
            approved=True
        )


def test_missing_action():

    with pytest.raises(ValidationError):

        ActionProposal(
            amount=50000
        )


def test_missing_amount_field():

    with pytest.raises(ValidationError):

        ActionProposal(
            action="release_payment"
        )


def test_valid_json_parsing():

    proposal = ActionProposal.model_validate_json(
        '{"action": "release_payment", "amount": 50000}'
    )

    assert proposal.amount == 50000


def test_malformed_json():

    with pytest.raises(ValidationError):

        ActionProposal.model_validate_json(
            "This is not valid JSON"
        )


def test_negative_amount_reaches_policy_layer():

    proposal = ActionProposal(
        action="release_payment",
        amount=-100
    )

    assert proposal.amount == -100