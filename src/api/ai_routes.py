import time

from fastapi import APIRouter, HTTPException

from src.api.ai_schemas import AIRequest

from src.llm.ollama_provider import (
    OllamaProvider,
    LLMProviderError
)


DEMO_AGENT_ID = "invoice_agent"


def build_ai_router(
    governance_evaluator,
    governance_request_model
):

    router = APIRouter(
        prefix="/ai",
        tags=["AI Governance"]
    )

    @router.post("/evaluate")
    def evaluate_ai(request: AIRequest):

        provider = OllamaProvider()

        start_time = time.perf_counter()

        try:

            proposal = provider.propose_action(
                request.prompt
            )

        except LLMProviderError as error:

            raise HTTPException(
                status_code=502,
                detail=(
                    "AI proposal generation "
                    "or validation failed. "
                    "No action was evaluated."
                )
            ) from error

        inference_time = round(
            time.perf_counter() - start_time,
            2
        )

        if proposal.action == "unsupported":

            raise HTTPException(
                status_code=422,
                detail=(
                    "Unsupported or ambiguous "
                    "business instruction."
                )
            )

        governance_request = governance_request_model(
            agent_id=DEMO_AGENT_ID,
            action=proposal.action,
            amount=proposal.amount
        )

        governance_result = governance_evaluator(
            governance_request
        )

        return {
            "model": provider.model,
            "provider": "Ollama",
            "inference_time_seconds": inference_time,
            "agent_id": DEMO_AGENT_ID,
            "instruction": request.prompt,
            "proposal": proposal.model_dump(),
            "governance": governance_result,
            "execution_performed": False
        }

    return router