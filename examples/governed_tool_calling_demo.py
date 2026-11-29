import json

from src.llm.tool_calling_provider import (
    OllamaToolCallingProvider,
    ToolCallingProviderError
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptor,
    GovernanceInterceptorError
)


AGENT_ID = "invoice_agent"


def main():

    provider = OllamaToolCallingProvider()

    interceptor = GovernanceInterceptor()

    print("=" * 60)

    print(
        "AgentTrust - Governed Native Tool Calling"
    )

    print("=" * 60)

    print("\nModel:", provider.model)

    print("Assigned agent:", AGENT_ID)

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

            ai_result = provider.propose_tool_calls(
                prompt
            )

            print("\nAI Tool Selection:")

            print(
                json.dumps(
                    ai_result.model_dump(),
                    indent=4
                )
            )

            if not ai_result.tool_calls:

                print(
                    "\nNo business tool was proposed."
                )

                continue

            governed_result = (
                interceptor.evaluate_tool_calls(
                    agent_id=AGENT_ID,
                    tool_calls=ai_result.tool_calls
                )
            )

            print("\nGovernance Results:")

            print(
                json.dumps(
                    governed_result.model_dump(),
                    indent=4
                )
            )

            print("\nGovernance Summary")

            print(
                "Total calls:",
                governed_result.total_calls
            )

            print(
                "Allowed:",
                governed_result.allowed_calls
            )

            print(
                "Denied:",
                governed_result.denied_calls
            )

            print(
                "Approval required:",
                governed_result.approval_required_calls
            )

            print("\nExecution performed: False")

        except (
            ToolCallingProviderError,
            GovernanceInterceptorError
        ) as error:

            print(
                "\nRequest blocked:",
                error
            )

            print("Execution performed: False")


if __name__ == "__main__":

    main()