import pytest
import requests

from unittest.mock import Mock

from src.llm.conversation_provider import (
    OllamaConversationProvider,
    ConversationProviderError
)


def make_tool_call(name, arguments):

    return {
        "function": {
            "name": name,
            "arguments": arguments
        }
    }


@pytest.fixture
def conversation():

    return [
        {
            "role": "system",
            "content": "You are an invoice assistant."
        },
        {
            "role": "user",
            "content": "Retrieve invoice INV-1001."
        }
    ]


@pytest.fixture
def setup_provider(monkeypatch):

    response = Mock()

    response.json.return_value = {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                make_tool_call(
                    "read_invoice",
                    {"invoice_id": "INV-1001"}
                )
            ]
        }
    }

    post = Mock(return_value=response)

    monkeypatch.setattr(
        "src.llm.conversation_provider.requests.post",
        post
    )

    provider = OllamaConversationProvider(
        model="qwen2.5:3b"
    )

    return provider, post, response


def test_read_only_tool_scope(setup_provider):

    provider, _, _ = setup_provider

    names = {
        tool["function"]["name"]
        for tool in provider.get_available_tools()
    }

    assert names == {
        "read_invoice",
        "read_employee"
    }

    assert "release_payment" not in names


def test_valid_tool_call(
    setup_provider,
    conversation
):

    provider, _, _ = setup_provider

    result = provider.next_step(conversation)

    assert len(result["tool_calls"]) == 1

    assert result["tool_calls"][0].name == (
        "read_invoice"
    )

    assert result["tool_calls"][0].arguments == {
        "invoice_id": "INV-1001"
    }


def test_conversation_history_sent(
    setup_provider,
    conversation
):

    provider, post, _ = setup_provider

    provider.next_step(conversation)

    payload = post.call_args.kwargs["json"]

    assert payload["messages"] == conversation

    assert payload["stream"] is False

    assert payload["model"] == "qwen2.5:3b"


def test_assistant_message_preserved(
    setup_provider,
    conversation
):

    provider, _, response = setup_provider

    result = provider.next_step(conversation)

    assert result["message"] == (
        response.json.return_value["message"]
    )


def test_final_text_response(
    setup_provider,
    conversation
):

    provider, _, response = setup_provider

    response.json.return_value = {
        "message": {
            "role": "assistant",
            "content": "Invoice is unpaid."
        }
    }

    result = provider.next_step(conversation)

    assert result["tool_calls"] == []

    assert result["content"] == (
        "Invoice is unpaid."
    )


def test_multiple_tool_calls(
    setup_provider,
    conversation
):

    provider, _, response = setup_provider

    response.json.return_value = {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                make_tool_call(
                    "read_invoice",
                    {"invoice_id": "INV-1001"}
                ),
                make_tool_call(
                    "read_invoice",
                    {"invoice_id": "INV-1002"}
                )
            ]
        }
    }

    result = provider.next_step(conversation)

    assert len(result["tool_calls"]) == 2


@pytest.mark.parametrize(
    "messages",
    [None, [], "", {}]
)
def test_invalid_conversation(
    setup_provider,
    messages
):

    provider, post, _ = setup_provider

    with pytest.raises(
        ConversationProviderError
    ):

        provider.next_step(messages)

    post.assert_not_called()


@pytest.mark.parametrize(
    "name, arguments",
    [
        (
            "release_payment",
            {"amount": 50000}
        ),
        (
            "delete_database",
            {}
        ),
        (
            "read_invoice",
            {}
        ),
        (
            "read_invoice",
            {"invoice_id": ""}
        ),
        (
            "read_employee",
            {"employee_id": 101}
        )
    ]
)
def test_invalid_tool_proposals(
    setup_provider,
    conversation,
    name,
    arguments
):

    provider, _, response = setup_provider

    response.json.return_value = {
        "message": {
            "role": "assistant",
            "tool_calls": [
                make_tool_call(name, arguments)
            ]
        }
    }

    with pytest.raises(
        ConversationProviderError
    ):

        provider.next_step(conversation)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"message": None},
        {
            "message": {
                "role": "user",
                "content": "Invalid role"
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": 123
            }
        },
        {
            "message": {
                "role": "assistant",
                "tool_calls": None
            }
        },
        {
            "message": {
                "role": "assistant",
                "tool_calls": [{}]
            }
        }
    ]
)
def test_malformed_response(
    setup_provider,
    conversation,
    body
):

    provider, _, response = setup_provider

    response.json.return_value = body

    with pytest.raises(
        ConversationProviderError
    ):

        provider.next_step(conversation)


def test_excessive_tool_calls(
    setup_provider,
    conversation
):

    provider, _, response = setup_provider

    response.json.return_value = {
        "message": {
            "role": "assistant",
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
        ConversationProviderError
    ):

        provider.next_step(conversation)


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
    conversation,
    error
):

    provider, post, _ = setup_provider

    post.side_effect = error

    with pytest.raises(
        ConversationProviderError,
        match="Unable to communicate"
    ):

        provider.next_step(conversation)


def test_invalid_json(
    setup_provider,
    conversation
):

    provider, _, response = setup_provider

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    with pytest.raises(
        ConversationProviderError
    ):

        provider.next_step(conversation)


def test_inference_time(
    setup_provider,
    conversation
):

    provider, _, _ = setup_provider

    result = provider.next_step(conversation)

    assert result["inference_time_seconds"] >= 0


def test_custom_model_and_url():

    provider = OllamaConversationProvider(
        model="custom-model",
        base_url="http://localhost:11434/"
    )

    assert provider.model == "custom-model"

    assert provider.base_url == (
        "http://localhost:11434"
    )


def test_environment_model(monkeypatch):

    monkeypatch.setenv(
        "OLLAMA_MODEL",
        "environment-model"
    )

    provider = OllamaConversationProvider()

    assert provider.model == "environment-model"