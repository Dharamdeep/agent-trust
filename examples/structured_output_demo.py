import time

from src.llm.ollama_provider import (
    OllamaProvider,
    LLMProviderError
)


def main():

    provider = OllamaProvider()

    print("=" * 50)
    print("AgentTrust - AI Action Extraction")
    print("=" * 50)

    print(f"Model: {provider.model}")

    print(
        "\nEnter a business instruction."
        "\nType 'exit' to quit.\n"
    )

    while True:

        prompt = input("Business instruction: ")

        if prompt.strip().lower() == "exit":

            print("Goodbye!")
            break

        start_time = time.perf_counter()

        try:

            proposal = provider.propose_action(
                prompt
            )

            print("\nAI-generated action proposal:")

            print(
                proposal.model_dump_json(
                    indent=2
                )
            )

            print("\nValidation: PASSED")

            if proposal.action == "unsupported":

                print(
                    "Request is unsupported or "
                    "requires clarification."
                )

            else:

                print(
                    "Proposal created. "
                    "Governance evaluation is pending."
                )

            elapsed = (
                time.perf_counter() - start_time
            )

            print(
                f"Response time: {elapsed:.2f} seconds"
            )

        except LLMProviderError as error:

            print(f"\nError: {error}")

        print("-" * 50)


if __name__ == "__main__":

    main()