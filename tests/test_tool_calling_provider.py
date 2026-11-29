import pytest
import requests

from unittest.mock import Mock

from src.llm.tool_calling_provider import (
    OllamaToolCallingProvider,
    ToolCallingProviderError
)


def make_tool_call(name, arguments):

    return {
        "function": {
            "name": name,
            "arguments": arguments
        }
    }


@pytest.fixture
def setup_provider(monkeypatch):

    response = Mock()

    response.json.return_value = {
        "message": {
            "content": "",
            "tool_calls": [
                make_tool_call(
                    "release_payment",
                    {"amount": 50000}
                )
            ]
        }
    }

    post = Mock(return_value=response)

    monkeypatch.setattr(
        "src.llm.tool_calling_provider.requests.post",
        post
    )

    provider = OllamaToolCallingProvider(
        model="qwen2.5:3b"
    )

    return provider, post, response


def test_valid_payment_call(setup_provider):

    provider, post, response = setup_provider

    result = provider.propose_tool_calls(
        "Release 50000 rupees"
    )

    assert len(result.tool_calls) == 1

    assert result.tool_calls[0].name == (
        "release_payment"
    )

    assert result.tool_calls[0].arguments == {
        "amount": 50000
    }


def test_dynamic_tool_definitions(setup_provider):

    provider, post, response = setup_provider

    provider.propose_tool_calls(
        "Release 50000 rupees"
    )

    payload = post.call_args.kwargs["json"]

    tools = payload["tools"]

    names = {
        tool["function"]["name"]
        for tool in tools
    }

    assert names == {
        "read_invoice",
        "release_payment",
        "read_employee"
    }

    assert payload["stream"] is False


def test_normalized_payment_prompt(setup_provider):

    provider, post, response = setup_provider

    response.json.return_value = {
        "message": {
            "tool_calls": [
                make_tool_call(
                    "release_payment",
                    {"amount": 250000}
                )
            ]
        }
    }

    result = provider.propose_tool_calls(
        "Release 2.5 lakh rupees"
    )

    assert result.tool_calls[0].arguments[
        "amount"
    ] == 250000

    payload = post.call_args.kwargs["json"]

    assert "250000" in (
        payload["messages"][1]["content"]
    )


def test_payment_amount_mismatch(setup_provider):

    provider, post, response = setup_provider

    with pytest.raises(
        ToolCallingProviderError,
        match="AI amount mismatch"
    ):

        provider.propose_tool_calls(
            "Release 2.5 lakh rupees"
        )


@pytest.mark.parametrize(
    "prompt",
    [
        "Release a payment",
        "Release 50000 or 60000 rupees"
    ]
)
def test_missing_or_ambiguous_amount(
    setup_provider,
    prompt
):

    provider, post, response = setup_provider

    with pytest.raises(
        ToolCallingProviderError,
        match="missing or ambiguous"
    ):

        provider.propose_tool_calls(prompt)


@pytest.mark.parametrize(
    "prompt",
    [
        "",
        " ",
        None,
        123
    ]
)
def test_invalid_prompt(
    setup_provider,
    prompt
):

    provider, post, response = setup_provider

    with pytest.raises(
        ToolCallingProviderError
    ):

        provider.propose_tool_calls(prompt)

    post.assert_not_called()


def test_multiple_tool_calls(setup_provider):

    provider, post, response = setup_provider

    response.json.return_value = {
        "message": {
            "tool_calls": [
                make_tool_call(
                    "read_invoice",
                    {"invoice_id": "INV-1001"}
                ),
                make_tool_call(
                    "read_employee",
                    {"employee_id": "EMP-101"}
                )
            ]
        }
    }

    result = provider.propose_tool_calls(
        "Retrieve invoice INV-1001 "
        "and employee EMP-101"
    )

    assert len(result.tool_calls) == 2

    assert result.tool_calls[0].name == (
        "read_invoice"
    )

    assert result.tool_calls[1].name == (
        "read_employee"
    )


def test_no_tool_selected(setup_provider):

    provider, post, response = setup_provider

    response.json.return_value = {
        "message": {
            "content": "Please provide an amount."
        }
    }

    result = provider.propose_tool_calls(
        "Release a payment"
    )

    assert result.tool_calls == []

    assert result.content == (
        "Please provide an amount."
    )


@pytest.mark.parametrize(
    "name, arguments",
    [
        ("delete_database", {}),
        ("release_payment", {}),
        ("release_payment", {"amount": "50000"}),
        ("release_payment", {"amount": True}),
        ("read_invoice", {"invoice_id": ""}),
        ("read_employee", {"employee_id": 101}),
        ("release_payment", {"amount": 50000,
                             "admin": True})
    ]
)
def test_invalid_tool_proposals(
    setup_provider,
    name,
    arguments
):

    provider, post, response = setup_provider

    response.json.return_value = {
        "message": {
            "tool_calls": [
                make_tool_call(name, arguments)
            ]
        }
    }

    with pytest.raises(
        ToolCallingProviderError,
        match="invalid tool proposal"
    ):

        provider.propose_tool_calls(
            "Release 50000 rupees"
        )


def test_multiple_payments_rejected(
    setup_provider
):

    provider, post, response = setup_provider

    response.json.return_value = {
        "message": {
            "tool_calls": [
                make_tool_call(
                    "release_payment",
                    {"amount": 50000}
                ),
                make_tool_call(
                    "release_payment",
                    {"amount": 50000}
                )
            ]
        }
    }

    with pytest.raises(
        ToolCallingProviderError,
        match="Multiple payment calls"
    ):

        provider.propose_tool_calls(
            "Release 50000 rupees"
        )


def test_excessive_tool_calls(setup_provider):

    provider, post, response = setup_provider

    response.json.return_value = {
        "message": {
            "tool_calls": [
                make_tool_call(
                    "read_invoice",
                    {"invoice_id": "INV-1001"}
                )
                for _ in range(6)
            ]
        }
    }

    with pytest.raises(
        ToolCallingProviderError
    ):

        provider.propose_tool_calls(
            "Retrieve invoice INV-1001"
        )


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"message": None},
        {"message": {"content": 123}},
        {"message": {"tool_calls": None}},
        {"message": {"tool_calls": [{}]}},
        {
            "message": {
                "tool_calls": [
                    make_tool_call(
                        123,
                        {}
                    )
                ]
            }
        },
        {
            "message": {
                "tool_calls": [
                    make_tool_call(
                        "release_payment",
                        "50000"
                    )
                ]
            }
        }
    ]
)
def test_malformed_model_response(
    setup_provider,
    body
):

    provider, post, response = setup_provider

    response.json.return_value = body

    with pytest.raises(
        ToolCallingProviderError
    ):

        provider.propose_tool_calls(
            "Release 50000 rupees"
        )


def test_invalid_json_response(setup_provider):

    provider, post, response = setup_provider

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    with pytest.raises(
        ToolCallingProviderError
    ):

        provider.propose_tool_calls(
            "Release 50000 rupees"
        )


@pytest.mark.parametrize(
    "error",
    [
        requests.ConnectionError(),
        requests.Timeout(),
        requests.HTTPError()
    ]
)
def test_ollama_unavailable(
    setup_provider,
    error
):

    provider, post, response = setup_provider

    post.side_effect = error

    with pytest.raises(
        ToolCallingProviderError,
        match="Unable to communicate with Ollama"
    ):

        provider.propose_tool_calls(
            "Release 50000 rupees"
        )


def test_response_metadata(setup_provider):

    provider, post, response = setup_provider

    result = provider.propose_tool_calls(
        "Release 50000 rupees"
    )

    assert result.model == "qwen2.5:3b"

    assert result.inference_time_seconds >= 0


def test_custom_model_and_url():

    provider = OllamaToolCallingProvider(
        model="custom-model",
        base_url="http://localhost:11434/"
    )

    assert provider.model == "custom-model"

    assert provider.base_url == (
        "http://localhost:11434"
    )


def test_model_from_environment(monkeypatch):

    monkeypatch.setenv(
        "OLLAMA_MODEL",
        "environment-model"
    )

    provider = OllamaToolCallingProvider()

    assert provider.model == "environment-model"