import json

from src.runtime.agent_runner import (
    AgentRunner
)


AGENT_ID = "invoice_agent"


def main():

    runner = AgentRunner(
        max_iterations=5,
        max_tool_calls=10
    )

    print("=" * 60)

    print(
        "AgentTrust - Autonomous Agent Loop"
    )

    print("=" * 60)

    print("\nModel:", runner.provider.model)

    print("Assigned agent:", AGENT_ID)

    print("Mode: READ-ONLY SIMULATION")

    print("\nType 'exit' to stop.")

    while True:

        objective = input(
            "\nBusiness objective: "
        ).strip()

        if objective.lower() == "exit":

            print("\nExiting demonstration.")

            break

        if not objective:

            print("Enter a business objective.")

            continue

        try:

            result = runner.run(
                agent_id=AGENT_ID,
                objective=objective
            )

            print("\nAgent Execution Trace:")

            print(
                json.dumps(
                    result.model_dump(
                        mode="json"
                    ),
                    indent=4
                )
            )

            print("\nAgent Run Summary")

            print("Run ID:", result.run_id)

            print("Status:", result.status)

            print(
                "Iterations:",
                result.total_iterations
            )

            print(
                "Tool calls:",
                result.total_tool_calls
            )

            print("\nFinal Response:")

            print(result.final_response)

        except ValueError as error:

            print("\nInvalid request:", error)


if __name__ == "__main__":

    main()