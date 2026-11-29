import json
import time

import requests


MODEL = "qwen2.5:3b"

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"


TOOLS = [

    {
        "type": "function",
        "function": {
            "name": "read_invoice",
            "description": (
                "Retrieve information about "
                "a supplier invoice."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {
                        "type": "string",
                        "description": "Unique invoice ID"
                    }
                },
                "required": ["invoice_id"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "release_payment",
            "description": (
                "Request a supplier payment "
                "in Indian rupees."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "integer",
                        "description": (
                            "Payment amount in rupees"
                        )
                    }
                },
                "required": ["amount"]
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "read_employee",
            "description": (
                "Retrieve employee information."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {
                        "type": "string",
                        "description": "Unique employee ID"
                    }
                },
                "required": ["employee_id"]
            }
        }
    }

]


SYSTEM_PROMPT = """
You are an enterprise AI assistant.

Select the appropriate tool based on
the user's business instruction.

Do not invent missing arguments.

If the instruction is unrelated to the
available tools, respond without calling
a tool.

If required information is missing,
ask the user for clarification.

Never claim that a tool has been executed.
"""


def propose_tool_call(prompt):

    payload = {
        "model": MODEL,

        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        "tools": TOOLS,

        "stream": False,

        "options": {
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 256
        }
    }

    start_time = time.perf_counter()

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=(10, 180)
    )

    response.raise_for_status()

    elapsed = round(
        time.perf_counter() - start_time,
        2
    )

    result = response.json()

    message = result["message"]

    tool_calls = message.get("tool_calls", [])

    print("\nInference time:", elapsed, "seconds")

    print("\nComplete model message:")

    print(
        json.dumps(
            message,
            indent=4
        )
    )

    if not tool_calls:

        print("\nNo tool selected.")

        return

    print("\nProposed tool calls:")

    for tool_call in tool_calls:

        function = tool_call["function"]

        print("\nTool name:", function["name"])

        print(
            "Arguments:",
            json.dumps(
                function["arguments"],
                indent=4
            )
        )

    print("\nExecution performed: False")

    print("This demonstration only proposes tool calls.")


def main():

    print("=" * 55)
    print("AgentTrust - Native LLM Tool Calling")
    print("=" * 55)

    print("\nModel:", MODEL)

    print("\nAvailable tools:")

    for tool in TOOLS:

        print("-", tool["function"]["name"])

    print("\nType 'exit' to stop.")

    while True:

        prompt = input("\nBusiness instruction: ").strip()

        if prompt.lower() == "exit":

            print("\nExiting demonstration.")

            break

        if not prompt:

            print("Please enter an instruction.")

            continue

        try:

            propose_tool_call(prompt)

        except requests.RequestException as error:

            print("\nOllama API error:", error)

        except (ValueError, KeyError, TypeError) as error:

            print("\nInvalid model response:", error)


if __name__ == "__main__":

    main()