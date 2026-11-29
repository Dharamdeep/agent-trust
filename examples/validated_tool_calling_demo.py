import json

from src.llm.tool_calling_provider import (
    OllamaToolCallingProvider,
    ToolCallingProviderError
)


def main():

    provider = OllamaToolCallingProvider()

    print("=" * 60)

    print(
        "AgentTrust - Validated Native Tool Calling"
    )

    print("=" * 60)

    print("\nModel:", provider.model)

    print("\nType 'exit' to stop.")

    while True:

        prompt = input(
            "\nBusiness instruction: "
        ).strip()

        if prompt.lower() == "exit":

            print("\nExiting demonstration.")

            break

        if not prompt:

            print("Please enter an instruction.")

            continue

        try:

            result = provider.propose_tool_calls(
                prompt
            )

            print("\nValidated model response:")

            print(
                json.dumps(
                    result.model_dump(),
                    indent=4
                )
            )

            if not result.tool_calls:

                print(
                    "\nNo tool selected."
                )

            else:

                print(
                    "\nValidated tool calls:",
                    len(result.tool_calls)
                )

                for tool_call in result.tool_calls:

                    print(
                        "\nTool:",
                        tool_call.name
                    )

                    print(
                        "Arguments:",
                        tool_call.arguments
                    )

            print(
                "\nExecution performed: False"
            )

        except ToolCallingProviderError as error:

            print(
                "\nProposal rejected:",
                error
            )


if __name__ == "__main__":

    main()