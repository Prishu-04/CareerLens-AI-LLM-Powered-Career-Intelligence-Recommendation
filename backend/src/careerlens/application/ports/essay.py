from typing import Protocol
from uuid import UUID

from careerlens.domain.core import Failure, Job


class DraftError(Exception):
    def __init__(self, status: int, code: str):
        self.status = status
        self.code = code
        super().__init__(code)


class Drafts(Protocol):
    def create(self, owner: UUID, key: str, body: str, role: str | None) -> UUID: ...
    def listing(self, owner: UUID, offset: int = 0, limit: int = 20) -> list[dict[str, object]]: ...
    def read(self, owner: UUID, eid: UUID) -> dict[str, object]: ...
    def update(self, owner: UUID, eid: UUID, version: int, body: str, role: str | None) -> None: ...
    def delete(self, owner: UUID, eid: UUID) -> None: ...
    def enqueue(
        self, owner: UUID, eid: UUID, key: str, version: int, mode: str, consent: bool
    ) -> Job: ...


class AnalysisError(Exception):
    def __init__(self, reason: Failure):
        self.reason = reason
        super().__init__(reason.value)


class EssayLLM(Protocol):
    model: str
    mock: bool

    def assess(self, prompt: str, schema: dict[str, object]) -> object: ...
