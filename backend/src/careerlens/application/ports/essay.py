from typing import Protocol

from careerlens.domain.core import Failure


class AnalysisError(Exception):
    def __init__(self, reason: Failure):
        self.reason = reason
        super().__init__(reason.value)


class EssayLLM(Protocol):
    model: str
    mock: bool

    def assess(self, prompt: str, schema: dict[str, object]) -> object: ...
