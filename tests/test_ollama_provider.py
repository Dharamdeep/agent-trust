import json

import pytest
import requests

from unittest.mock import Mock

from src.llm.base import LLMProvider

from src.llm.ollama_provider import (
    OllamaProvider,
    LLMProviderError
)


# --------------------------------------
# Reusable fixtures and helper functions
# --------------------------------------

@pytest.fixture
def provider():

    return OllamaProvider(
        model="qwen2.5:3b"
    )


def mock_ollama_response(
    monkeypatch,
    content
):

    response = Mock()

    response.raise_for_status.return_value = None

    response.json.return_value = {
        "message": {
            "content": content
        }
    }

    mock_post = Mock(
        return_value=response
    )

    monkeypatch.setattr(
        "src.llm.ollama_provider.requests.post",
        mock_post
    )

    return mock_post


# --------------------------------------
# Successful AI responses
# --------------------------------------

def test_valid_payment(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "release_payment",
            "amount": 50000
        })
    )

    proposal = provider.propose_action(
        "Release a payment of 50000 rupees"
    )

    assert proposal.action == "release_payment"
    assert proposal.amount == 50000


def test_valid_non_payment(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "read_invoice",
            "amount": None
        })
    )

    proposal = provider.propose_action(
        "Read the supplier invoice"
    )

    assert proposal.action == "read_invoice"
    assert proposal.amount is None


def test_unsupported_request(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "unsupported",
            "amount": None
        })
    )

    proposal = provider.propose_action(
        "Tell me a joke"
    )

    assert proposal.action == "unsupported"


# --------------------------------------
# Amount normalization and AI mistakes
# --------------------------------------

def test_lakh_conversion(
    provider,
    monkeypatch
):

    mock_post = mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "release_payment",
            "amount": 250000
        })
    )

    proposal = provider.propose_action(
        "Release a payment of 2.5 lakh rupees"
    )

    assert proposal.amount == 250000

    payload = mock_post.call_args.kwargs["json"]

    user_message = payload["messages"][1]["content"]

    assert "250000" in user_message
    assert "2.5 lakh" not in user_message


def test_ai_hallucinated_amount(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "release_payment",
            "amount": 25000
        })
    )

    with pytest.raises(
        LLMProviderError,
        match="AI amount mismatch"
    ):

        provider.propose_action(
            "Release a payment of 2.5 lakh rupees"
        )


def test_ai_invents_missing_amount(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "release_payment",
            "amount": 50000
        })
    )

    with pytest.raises(
        LLMProviderError,
        match="missing or ambiguous"
    ):

        provider.propose_action(
            "Release a supplier payment"
        )


def test_multiple_payment_amounts(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "release_payment",
            "amount": 50000
        })
    )

    with pytest.raises(
        LLMProviderError,
        match="missing or ambiguous"
    ):

        provider.propose_action(
            "Release payments of 50000 and 75000"
        )


def test_fractional_normalization_error(
    provider
):

    with pytest.raises(
        LLMProviderError,
        match="Unable to normalize"
    ):

        provider.propose_action(
            "Pay 0.0001 thousand rupees"
        )


def test_fractional_payment_validation(
    provider,
    monkeypatch
):

    mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "release_payment",
            "amount": 100
        })
    )

    with pytest.raises(
        LLMProviderError,
        match="Unable to validate payment amount"
    ):

        provider.propose_action(
            "Pay 100.50 rupees"
        )


# --------------------------------------
# Invalid AI-generated responses
# --------------------------------------

@pytest.mark.parametrize(
    "content",
    [
        "Invalid JSON response",

        '{"action": "unknown_action", "amount": null}',

        '{"action": "release_payment", "amount": "50000"}',

        '{"action": "release_payment", "amount": null}',

        '{"action": "read_invoice", "amount": 50000}',

        '{"action": "release_payment", "amount": 50000, "agent_id": "admin"}',

        '{"action": "release_payment", "amount": 50000, "approved": true}',

        '{"action": "release_payment"}'
    ]
)
def test_invalid_ai_responses(
    provider,
    monkeypatch,
    content
):

    mock_ollama_response(
        monkeypatch,
        content
    )

    with pytest.raises(
        LLMProviderError,
        match="invalid action proposal"
    ):

        provider.propose_action(
            "Release a payment of 50000 rupees"
        )


def test_missing_message(
    provider,
    monkeypatch
):

    response = Mock()

    response.raise_for_status.return_value = None

    response.json.return_value = {}

    monkeypatch.setattr(
        "src.llm.ollama_provider.requests.post",
        Mock(return_value=response)
    )

    with pytest.raises(
        LLMProviderError,
        match="invalid action proposal"
    ):

        provider.propose_action(
            "Read invoice"
        )


def test_invalid_response_structure(
    provider,
    monkeypatch
):

    response = Mock()

    response.raise_for_status.return_value = None

    response.json.return_value = None

    monkeypatch.setattr(
        "src.llm.ollama_provider.requests.post",
        Mock(return_value=response)
    )

    with pytest.raises(
        LLMProviderError,
        match="invalid action proposal"
    ):

        provider.propose_action(
            "Read invoice"
        )


# --------------------------------------
# Infrastructure failures
# --------------------------------------

@pytest.mark.parametrize(
    "exception",
    [
        requests.ConnectionError(
            "Connection refused"
        ),
        requests.Timeout(
            "Request timed out"
        )
    ]
)
def test_ollama_unavailable(
    provider,
    monkeypatch,
    exception
):

    monkeypatch.setattr(
        "src.llm.ollama_provider.requests.post",
        Mock(side_effect=exception)
    )

    with pytest.raises(
        LLMProviderError,
        match="Unable to communicate with Ollama"
    ):

        provider.propose_action(
            "Read invoice"
        )


def test_ollama_http_error(
    provider,
    monkeypatch
):

    response = Mock()

    response.raise_for_status.side_effect = (
        requests.HTTPError(
            "Internal server error"
        )
    )

    monkeypatch.setattr(
        "src.llm.ollama_provider.requests.post",
        Mock(return_value=response)
    )

    with pytest.raises(
        LLMProviderError,
        match="Unable to communicate with Ollama"
    ):

        provider.propose_action(
            "Read invoice"
        )


# --------------------------------------
# Input and provider configuration
# --------------------------------------

@pytest.mark.parametrize(
    "prompt",
    ["", " ", "\n"]
)
def test_empty_prompt(
    provider,
    monkeypatch,
    prompt
):

    mock_post = Mock()

    monkeypatch.setattr(
        "src.llm.ollama_provider.requests.post",
        mock_post
    )

    with pytest.raises(
        LLMProviderError,
        match="cannot be empty"
    ):

        provider.propose_action(prompt)

    mock_post.assert_not_called()


def test_default_model(monkeypatch):

    monkeypatch.delenv(
        "OLLAMA_MODEL",
        raising=False
    )

    provider = OllamaProvider()

    assert provider.model == "qwen2.5:3b"


def test_environment_model(monkeypatch):

    monkeypatch.setenv(
        "OLLAMA_MODEL",
        "test-model"
    )

    provider = OllamaProvider()

    assert provider.model == "test-model"


def test_explicit_model_override(monkeypatch):

    monkeypatch.setenv(
        "OLLAMA_MODEL",
        "environment-model"
    )

    provider = OllamaProvider(
        model="explicit-model"
    )

    assert provider.model == "explicit-model"


def test_base_url_normalization():

    provider = OllamaProvider(
        base_url="http://127.0.0.1:11434/"
    )

    assert provider.base_url == (
        "http://127.0.0.1:11434"
    )


def test_provider_interface(provider):

    assert isinstance(
        provider,
        LLMProvider
    )


def test_abstract_provider_cannot_be_created():

    with pytest.raises(TypeError):

        LLMProvider()


def test_request_configuration(
    provider,
    monkeypatch
):

    mock_post = mock_ollama_response(
        monkeypatch,
        json.dumps({
            "action": "read_invoice",
            "amount": None
        })
    )

    provider.propose_action(
        "Read supplier invoice"
    )

    args = mock_post.call_args.args
    kwargs = mock_post.call_args.kwargs

    payload = kwargs["json"]

    assert args[0] == (
        "http://127.0.0.1:11434/api/chat"
    )

    assert payload["model"] == "qwen2.5:3b"
    assert payload["stream"] is False
    assert payload["options"]["temperature"] == 0
    assert "properties" in payload["format"]
    assert kwargs["timeout"] == (10, 180)