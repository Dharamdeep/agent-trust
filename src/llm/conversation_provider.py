import os
import time
from copy import deepcopy

import requests

from src.llm.tool_calling_schemas import (
    ToolCall
)

from src.tools.registry import (
    get_tool_definitions,
    validate_tool_arguments,
    ToolNotFoundError,
    ToolValidationError
)


class ConversationProviderError(Exception):
    pass


class OllamaConversationProvider:

    def __init__(
        self,
        model=None,
        base_url="http://127.0.0.1:11434"
    ):

        self.model = model or os.getenv(
            "OLLAMA_MODEL",
            "qwen2.5:3b"
        )

        self.base_url = base_url.rstrip("/")


    def get_available_tools(self):

        # Only read-only tools are exposed
        # during this lesson.

        allowed_tools = {
            "read_invoice",
            "read_employee"
        }

        return [
            tool
            for tool in get_tool_definitions()
            if tool["function"]["name"]
            in allowed_tools
        ]


    def next_step(self, messages):

        if not isinstance(messages, list) or not messages:

            raise ConversationProviderError(
                "Conversation history is required"
            )

        tools = self.get_available_tools()

        available_names = {
            tool["function"]["name"]
            for tool in tools
        }

        payload = {
            "model": self.model,
            "messages": deepcopy(messages),
            "tools": tools,
            "stream": False,
            "options": {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 512
            }
        }

        start_time = time.perf_counter()

        try:

            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=(10, 180)
            )

            response.raise_for_status()

        except requests.RequestException as error:

            raise ConversationProviderError(
                "Unable to communicate with Ollama"
            ) from error

        try:

            body = response.json()

            message = body["message"]

            content = message.get("content", "")

            raw_calls = message.get(
                "tool_calls",
                []
            )

            if message.get("role") != "assistant":

                raise ValueError(
                    "Invalid assistant role"
                )

            if not isinstance(content, str):

                raise ValueError(
                    "Invalid message content"
                )

            if not isinstance(raw_calls, list):

                raise ValueError(
                    "Invalid tool calls"
                )

            if len(raw_calls) > 5:

                raise ValueError(
                    "Too many tool calls"
                )

            calls = []

            for raw_call in raw_calls:

                function = raw_call["function"]

                name = function["name"]

                arguments = function["arguments"]

                if name not in available_names:

                    raise ValueError(
                        "Tool unavailable in "
                        "this conversation"
                    )

                validated = validate_tool_arguments(
                    name,
                    arguments
                )

                calls.append(
                    ToolCall(
                        name=name,
                        arguments=validated
                    )
                )

            return {

                "message": deepcopy(message),

                "content": content,

                "tool_calls": calls,

                "inference_time_seconds": round(
                    time.perf_counter() - start_time,
                    4
                )

            }

        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            ToolNotFoundError,
            ToolValidationError
        ) as error:

            raise ConversationProviderError(
                "Invalid conversation response"
            ) from error