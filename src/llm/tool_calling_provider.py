import os
import time

import requests

from pydantic import ValidationError

from src.llm.input_normalizer import (
    normalize_instruction,
    extract_amounts
)

from src.llm.tool_calling_schemas import (
    ToolCall,
    ToolCallingResult
)

from src.tools.registry import (
    get_tool_definitions,
    validate_tool_arguments,
    ToolNotFoundError,
    ToolValidationError
)


class ToolCallingProviderError(Exception):
    pass


SYSTEM_PROMPT = """
You are an enterprise AI assistant.

Select the appropriate tools based on
the user's business instruction.

Use only the tools provided to you.

Do not invent missing arguments.

If required information is missing,
ask for clarification.

Payment amounts must be integers
representing Indian rupees.

If the instruction requires multiple
independent tools, propose those tools.

Do not call the same tool repeatedly
without a business reason.

If the instruction is unrelated to the
available tools, respond without calling
a tool.

Never claim that a tool has been executed.
"""


class OllamaToolCallingProvider:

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


    def propose_tool_calls(self, prompt):

        if not isinstance(prompt, str):

            raise ToolCallingProviderError(
                "Business instruction must be text"
            )

        if not prompt.strip():

            raise ToolCallingProviderError(
                "Business instruction cannot be empty"
            )

        normalized_prompt = normalize_instruction(
            prompt.strip()
        )

        payload = {

            "model": self.model,

            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": normalized_prompt
                }
            ],

            "tools": get_tool_definitions(),

            "stream": False,

            "options": {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 256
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

            raise ToolCallingProviderError(
                "Unable to communicate with Ollama"
            ) from error

        inference_time = round(
            time.perf_counter() - start_time,
            2
        )

        try:

            result = response.json()

            message = result["message"]

            raw_tool_calls = message.get(
                "tool_calls",
                []
            )

            content = message.get(
                "content",
                ""
            )

            if not isinstance(raw_tool_calls, list):

                raise ValueError(
                    "Tool calls must be a list"
                )

            if len(raw_tool_calls) > 5:

                raise ValueError(
                    "Too many proposed tool calls"
                )

            if not isinstance(content, str):

                raise ValueError(
                    "Invalid message content"
                )

            validated_calls = []

            payment_call_count = 0

            for raw_call in raw_tool_calls:

                function = raw_call["function"]

                name = function["name"]

                arguments = function["arguments"]

                if not isinstance(name, str):

                    raise ValueError(
                        "Invalid tool name"
                    )

                if not isinstance(arguments, dict):

                    raise ValueError(
                        "Invalid tool arguments"
                    )

                validated_arguments = (
                    validate_tool_arguments(
                        name,
                        arguments
                    )
                )

                if name == "release_payment":

                    payment_call_count += 1

                    if payment_call_count > 1:

                        raise ToolCallingProviderError(
                            "Multiple payment calls "
                            "require separate evaluation"
                        )

                    expected_amounts = extract_amounts(
                        prompt
                    )

                    if len(expected_amounts) != 1:

                        raise ToolCallingProviderError(
                            "Payment amount is missing "
                            "or ambiguous"
                        )

                    expected_amount = expected_amounts[0]

                    actual_amount = (
                        validated_arguments["amount"]
                    )

                    if actual_amount != expected_amount:

                        raise ToolCallingProviderError(
                            f"AI amount mismatch: "
                            f"expected {expected_amount}, "
                            f"received {actual_amount}"
                        )

                validated_call = ToolCall(
                    name=name,
                    arguments=validated_arguments
                )

                validated_calls.append(
                    validated_call
                )

            return ToolCallingResult(
                model=self.model,
                content=content,
                tool_calls=validated_calls,
                inference_time_seconds=inference_time
            )

        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            ValidationError,
            ToolNotFoundError,
            ToolValidationError
        ) as error:

            raise ToolCallingProviderError(
                "AI returned an invalid tool proposal"
            ) from error