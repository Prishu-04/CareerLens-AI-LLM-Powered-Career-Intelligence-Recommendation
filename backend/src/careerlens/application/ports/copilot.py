from dataclasses import dataclass
from datetime import date
from typing import Literal, Protocol
from uuid import UUID

from careerlens.domain.core import Actor, Job


@dataclass(frozen=True)
class Card:
    chunk_id: UUID
    document_id: str
    version: str
    title: str
    effective_date: date
    start: int
    end: int
    quote: str
    synthetic: bool


@dataclass(frozen=True)
class Answer:
    status: Literal["answered", "abstained", "unavailable"]
    reason: str
    model: str
    answer: str | None = None
    citations: tuple[Card, ...] = ()


@dataclass(frozen=True)
class Turn:
    id: UUID
    question: str
    result: Answer


class CopilotError(Exception):
    def __init__(self, status: int, code: str):
        self.status = status
        self.code = code
        super().__init__(code)


class Generator(Protocol):
    model: str

    def generate(self, question: str, cards: list[Card]) -> object: ...


class Copilot(Protocol):
    def demo(self, question: str, address: str, consent: bool = False) -> Answer: ...
    def create(self, owner: UUID) -> UUID: ...
    def sessions(self, owner: UUID, offset: int = 0, limit: int = 20) -> list[UUID]: ...
    def history(self, owner: UUID, sid: UUID, offset: int = 0, limit: int = 20) -> list[Turn]: ...
    def delete(self, owner: UUID, sid: UUID) -> None: ...
    def ask(self, owner: UUID, sid: UUID, question: str, key: str, consent: bool) -> Turn: ...
    def submit(self, actor: Actor, key: str, action: str) -> Job: ...
    def withdraw(self, actor: Actor, sid: str) -> None: ...
    def logs(
        self, actor: Actor, jobs: bool, offset: int = 0, limit: int = 20
    ) -> list[dict[str, object]]: ...
