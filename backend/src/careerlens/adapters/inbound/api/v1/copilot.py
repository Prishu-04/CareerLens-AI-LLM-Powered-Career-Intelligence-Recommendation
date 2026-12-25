from collections.abc import Callable
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from careerlens.application.ports.copilot import Answer, Copilot, CopilotError, Turn
from careerlens.domain.core import Actor, Job

from .page import Limit, Offset

Key = Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9._-]{1,100}$")]


def check_status(answer: Answer) -> None:
    if answer.status == "unavailable":
        status = 403 if answer.reason == "consent_required" else 503
        raise CopilotError(status, answer.reason)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = Field(min_length=1, max_length=500)
    consent: bool = False

    @field_validator("question")
    @classmethod
    def plain(cls, value: str) -> str:
        if not value.strip() or not value.isprintable() or any(c in value for c in "<>"):
            raise ValueError("Use a plain text question")
        return value.strip()


class Demo(Question):
    synthetic: Literal[True] = True


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal["synthetic-v1"]


def chat_routes(
    service: Copilot, reader: Callable[..., Actor], mutation: Callable[..., Actor], production: bool
) -> APIRouter:
    router = APIRouter(tags=["Career copilot"])
    Read = Annotated[Actor, Depends(reader)]
    Write = Annotated[Actor, Depends(mutation)]

    @router.post("/demo/chat")
    def demo(request: Request, data: Demo) -> Answer:
        result = service.demo(
            data.question, request.client.host if request.client else "unknown", data.consent
        )
        check_status(result)
        return result

    @router.post("/chat/sessions", status_code=201)
    def create(actor: Write) -> dict[str, UUID]:
        return {"id": service.create(actor.id)}

    @router.get("/chat/sessions")
    def sessions(actor: Read, offset: Offset = 0, limit: Limit = 20) -> list[UUID]:
        return service.sessions(actor.id, offset, limit)

    @router.get("/chat/sessions/{session_id}")
    @router.get("/chat/sessions/{session_id}/messages")
    def history(actor: Read, session_id: UUID, offset: Offset = 0, limit: Limit = 20) -> list[Turn]:
        return service.history(actor.id, session_id, offset, limit)

    @router.post("/chat/sessions/{session_id}/messages")
    @router.post("/messages")
    def ask(actor: Write, session_id: UUID, data: Question, key: Key) -> Turn:
        turn = service.ask(actor.id, session_id, data.question, key, data.consent)
        check_status(turn.result)
        return turn

    @router.delete("/chat/sessions/{session_id}", status_code=204)
    def delete(actor: Write, session_id: UUID) -> None:
        service.delete(actor.id, session_id)

    @router.get("/admin/jobs")
    def jobs(actor: Read, offset: Offset = 0, limit: Limit = 20) -> list[dict[str, object]]:
        return service.logs(actor, True, offset, limit)

    @router.get("/admin/corpus/events")
    def events(actor: Read, offset: Offset = 0, limit: Limit = 20) -> list[dict[str, object]]:
        return service.logs(actor, False, offset, limit)

    @router.post("/admin/corpus/{source_id}/withdraw", status_code=204)
    def withdraw(actor: Write, source_id: str) -> None:
        service.withdraw(actor, source_id)

    @router.post("/admin/corpus/import", status_code=202)
    def ingest(actor: Write, data: Snapshot, key: Key) -> Job:
        if production:
            raise CopilotError(503, "synthetic_import_disabled")
        return service.submit(actor, key, "import")

    @router.post("/admin/corpus/reindex", status_code=202)
    def reindex(actor: Write, data: Snapshot, key: Key) -> Job:
        if production:
            raise CopilotError(503, "synthetic_import_disabled")
        return service.submit(actor, key, "reindex")

    return router
