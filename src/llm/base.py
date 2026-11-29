from abc import ABC, abstractmethod

from src.llm.schemas import ActionProposal


class LLMProvider(ABC):

    @abstractmethod
    def propose_action(
        self,
        prompt: str
    ) -> ActionProposal:

        pass