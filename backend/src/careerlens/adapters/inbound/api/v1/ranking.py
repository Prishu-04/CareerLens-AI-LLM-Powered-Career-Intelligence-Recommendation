from collections.abc import Callable
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from careerlens.application.ports.ranking import Recommendations
from careerlens.domain.core import Actor
from careerlens.domain.ranking import Gap, Ranking, RoleCard


class RankRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    limit: int = Field(default=10, ge=1, le=30)


class GuestRequest(RankRequest):
    synthetic: Literal[True]


Filter = Annotated[str, Query(max_length=100)]


def ranking_routes(
    service: Recommendations, reader: Callable[..., Actor], mutation: Callable[..., Actor]
) -> APIRouter:
    router = APIRouter(tags=["Role relevance"])
    Read = Annotated[Actor, Depends(reader)]
    Write = Annotated[Actor, Depends(mutation)]

    @router.get("/roles")
    def roles(
        q: Filter = "",
        family: Filter = "",
        company: Filter = "",
        skill: Filter = "",
        location: Filter = "",
        work_mode: Filter = "",
        experience: Filter = "",
        offset: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
    ) -> list[RoleCard]:
        return service.roles(
            q, family, company, skill, location, work_mode, experience, offset, limit
        )

    @router.get("/roles/{role_id}")
    def detail(role_id: str) -> RoleCard:
        return service.detail(role_id)

    @router.get("/roles/{role_id}/skill-gap")
    @router.get("/skill-gap")
    def skill_gap(actor: Read, role_id: str) -> Gap:
        return service.skill_gap(actor, role_id)

    @router.post("/recommendations")
    def recommend(actor: Write, body: RankRequest) -> Ranking:
        return service.recommend(actor, body.limit)

    @router.get("/recommendations/{key}")
    def saved(actor: Read, key: UUID) -> Ranking:
        return service.saved(actor, key)

    @router.post("/demo/recommendations")
    def guest(body: GuestRequest) -> Ranking:
        return service.recommend(None, body.limit)

    @router.get("/demo/skill-gap")
    def guest_gap(role_id: str, synthetic: Literal["true"]) -> Gap:
        return service.skill_gap(None, role_id)

    return router
