import json

from src.llm.tool_calling_provider import (
    OllamaToolCallingProvider,
    ToolCallingProviderError
)

from src.runtime.governance_interceptor import (
    GovernanceInterceptorError
)

from src.runtime.execution_engine import (
    ExecutionEngine
)


AGENT_ID = "invoice_agent"


def main():

    provider = OllamaToolCallingProvider()

    engine = ExecutionEngine()

    print("=" * 60)

    print(
        "AgentTrust - Governed Tool Execution"
    )

    print("=" * 60)

    print("\nModel:", provider.model)

    print("Assigned agent:", AGENT_ID)

    print("Execution mode: SIMULATION")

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

            ai_result = (
                provider.propose_tool_calls(
                    prompt
                )
            )

            print("\nAI Tool Selection:")

            print(
                json.dumps(
                    ai_result.model_dump(),
                    indent=4
                )
            )

            if not ai_result.tool_calls:

                print("\nNo tool selected.")

                continue

            execution_result = (
                engine.execute_tool_calls(
                    agent_id=AGENT_ID,
                    tool_calls=ai_result.tool_calls
                )
            )

            print("\nExecution Results:")

            print(
                json.dumps(
                    execution_result.model_dump(),
                    indent=4
                )
            )

            print("\nExecution Summary")

            print(
                "Total calls:",
                execution_result.total_calls
            )

            print(
                "Executed:",
                execution_result.executed_calls
            )

            print(
                "Blocked:",
                execution_result.blocked_calls
            )

            print(
                "Pending approval:",
                execution_result.pending_approval_calls
            )

            print(
                "Failed:",
                execution_result.failed_calls
            )

            print(
                "\nAll business operations "
                "are simulated."
            )

        except (
            ToolCallingProviderError,
            GovernanceInterceptorError
        ) as error:

            print("\nRequest blocked:", error)


if __name__ == "__main__":

    main()