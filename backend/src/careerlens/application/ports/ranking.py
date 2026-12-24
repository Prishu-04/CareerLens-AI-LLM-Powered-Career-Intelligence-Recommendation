from typing import Protocol
from uuid import UUID

from careerlens.domain.core import Actor
from careerlens.domain.ranking import Gap, Ranking, RoleCard


class Encoder(Protocol):
    version: str

    def encode(self, texts: list[str]) -> list[list[float]]: ...


class Reranker(Protocol):
    """Optional shortlisting only; never introduces outside candidates or changes scores."""

    def order(self, query: str, candidates: list[RoleCard]) -> list[str]: ...


class Recommendations(Protocol):
    def roles(
        self,
        q: str,
        family: str,
        company: str,
        skill: str,
        location: str,
        work_mode: str,
        experience: str,
        offset: int,
        limit: int,
    ) -> list[RoleCard]: ...
    def detail(self, rid: str) -> RoleCard: ...
    def skill_gap(self, actor: Actor | None, rid: str) -> Gap: ...
    def recommend(self, actor: Actor | None, limit: int) -> Ranking: ...
    def saved(self, actor: Actor, key: UUID) -> Ranking: ...
