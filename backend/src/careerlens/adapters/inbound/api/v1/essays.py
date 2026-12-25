from collections.abc import Callable
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from careerlens.application.ports.essay import Drafts
from careerlens.application.use_cases.essay import FICTION, assess
from careerlens.domain.core import Actor, Job

from .page import Limit, Offset

Key = Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9._-]{1,100}$")]


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    body: str = Field(min_length=1, max_length=6000)
    role_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9._-]{1,120}$")

    @field_validator("body")
    @classmethod
    def readable(cls, value: str) -> str:
        if "\0" in value or not any(c.isalnum() for c in value):
            raise ValueError("Unreadable draft")
        return value


class Citation(BaseModel):
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    quote: str


class Finding(BaseModel):
    score: int = Field(ge=1, le=5)
    rationale: str
    evidence: Citation
    suggestion: str


class Feedback(BaseModel):
    job_id: UUID
    draft_version: int
    model_version: str
    prompt_version: str
    mode: Literal["baseline", "mock", "openai"]
    rubric: dict[str, Finding]


class SavedDraft(Draft):
    id: UUID
    version: int
    stale_role: bool
    feedback: list[Feedback]


class Edit(Draft):
    version: int = Field(ge=1)


class Analyze(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: int = Field(ge=1)
    mode: Literal["baseline", "openai", "mock"] = "baseline"
    consent: bool = False


def essay_routes(
    service: Drafts, reader: Callable[..., Actor], mutation: Callable[..., Actor], environment: str
) -> APIRouter:
    router = APIRouter(tags=["Application essays"])
    Read = Annotated[Actor, Depends(reader)]
    Write = Annotated[Actor, Depends(mutation)]

    @router.get("/demo/essays")
    def demo() -> dict[str, object]:
        return dict(
            synthetic=True, label="Fictional example", body=FICTION, feedback=assess(FICTION)
        )

    if environment == "production":
        return router

    @router.post("/essays", status_code=201, response_model=SavedDraft)
    def create(actor: Write, data: Draft, key: Key) -> dict[str, object]:
        eid = service.create(actor.id, key, data.body, data.role_id)
        return service.read(actor.id, eid)

    @router.get("/essays")
    def listing(actor: Read, offset: Offset = 0, limit: Limit = 20) -> list[dict[str, object]]:
        return service.listing(actor.id, offset, limit)

    @router.get("/essays/{essay_id}", response_model=SavedDraft)
    def detail(actor: Read, essay_id: UUID) -> dict[str, object]:
        return service.read(actor.id, essay_id)

    @router.put("/essays/{essay_id}", response_model=SavedDraft)
    def update(actor: Write, essay_id: UUID, data: Edit) -> dict[str, object]:
        service.update(actor.id, essay_id, data.version, data.body, data.role_id)
        return service.read(actor.id, essay_id)

    @router.delete("/essays/{essay_id}", status_code=204)
    def delete(actor: Write, essay_id: UUID) -> None:
        service.delete(actor.id, essay_id)

    @router.post("/essays/{essay_id}/analyze", status_code=202)
    @router.post("/analyze", status_code=202)
    def analyze(actor: Write, essay_id: UUID, data: Analyze, key: Key) -> Job:
        if data.mode == "mock" and environment != "test":
            raise HTTPException(422)
        return service.enqueue(actor.id, essay_id, key, data.version, data.mode, data.consent)

    return router
