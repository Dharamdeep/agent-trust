import requests
import json
import time
import os


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:3b"
)


def ask_ai(prompt):

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an AI governance expert. "
                    "Answer directly in simple language. "
                    "Keep your answers concise."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": True,
        "options": {
            "temperature": 0.1,
            "num_predict": 128,
            "num_ctx": 2048
        }
    }

    start_time = time.perf_counter()

    print(f"\nModel: {MODEL}")
    print("Connecting to local AI...\n", flush=True)

    with requests.post(
        OLLAMA_URL,
        json=payload,
        stream=True,
        timeout=(10, 600)
    ) as response:

        response.raise_for_status()

        print("AI Response:\n", flush=True)

        for line in response.iter_lines():

            if not line:
                continue

            chunk = json.loads(line)

            if "error" in chunk:
                raise RuntimeError(chunk["error"])

            content = chunk.get(
                "message", {}
            ).get("content", "")

            print(content, end="", flush=True)

            if chunk.get("done"):
                break

    elapsed_time = time.perf_counter() - start_time

    print(
        f"\n\nResponse time: "
        f"{elapsed_time:.2f} seconds"
    )


if __name__ == "__main__":

    question = input("Ask your AI: ")

    try:

        ask_ai(question)

    except requests.exceptions.Timeout:

        print("\nAI response timed out.")

    except requests.RequestException as error:

        print(f"\nOllama API error: {error}")

    except (RuntimeError, ValueError) as error:

        print(f"\nModel response error: {error}")