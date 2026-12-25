from collections.abc import AsyncGenerator, Callable
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from careerlens.application.ports.resume import Workspace
from careerlens.domain.core import Actor, Job
from careerlens.domain.ranking import demo_profile
from careerlens.domain.resume import (
    Decision,
    Mode,
    ProfileView,
    Report,
    ResumeError,
    Review,
    Upload,
)

from .page import Limit, Offset

Key = Annotated[str, Header(pattern=r"^[A-Za-z0-9._-]{1,100}$")]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Preferences(Body):
    interests: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        default_factory=list, max_length=15
    )
    location: str = Field(default="", max_length=100)
    work_mode: Literal["remote", "hybrid", "onsite", "any"] = "any"
    experience: Literal["intern", "entry", "mid", "senior", "any"] = "any"


class Edit(Body):
    version: int = Field(strict=True, ge=1)
    preferences: Preferences
    reports: dict[Annotated[str, Field(min_length=1, max_length=100)], Report] = Field(
        max_length=100
    )


class Changes(Body):
    version: int = Field(strict=True, ge=1)
    decisions: dict[UUID, Decision] = Field(min_length=1, max_length=500)


class Extraction(Body):
    mode: Mode = "dictionary"
    consent: bool = Field(default=False, strict=True)


class Paste(Body):
    text: str


BINARY = {"type": "string", "format": "binary"}
CONTENT = {
    "application/pdf": {"schema": BINARY},
    "text/plain": {"schema": {"type": "string"}},
    "application/json": {"schema": Paste.model_json_schema()},
    "multipart/form-data": {
        "schema": {"type": "object", "required": ["file"], "properties": {"file": BINARY}}
    },
}


async def limited(request: Request) -> AsyncGenerator[bytes]:
    size = 0
    async for block in request.stream():
        size += len(block)
        if size > 5_065_536:
            raise ResumeError("too_large", 413)
        yield block


async def document(request: Request) -> tuple[str, bytes]:
    media = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if media == "multipart/form-data":
        try:
            parser = MultiPartParser(request.headers, limited(request), max_files=1, max_fields=0)
            form = await parser.parse()
            try:
                file = form.get("file")
                if not isinstance(file, UploadFile):
                    raise ResumeError("expected_file")
                return (file.content_type or "").split(";")[0].lower(), await file.read(5_000_001)
            finally:
                await form.close()
        except ResumeError:
            raise
        except MultiPartException, ValueError, KeyError, IndexError:
            raise ResumeError("invalid_multipart") from None
    data = b"".join([b async for b in limited(request)])
    if media == "application/json":
        try:
            return "text/plain", Paste.model_validate_json(data).text.encode()
        except ValidationError, UnicodeError:
            raise ResumeError("invalid_paste") from None
    return media, data


def resume_routes(
    workspace: Workspace, reader: Callable[..., Actor], mutation: Callable[..., Actor], hosted: bool
) -> APIRouter:
    router = APIRouter(tags=["Private resume"])
    Read = Annotated[Actor, Depends(reader)]
    Write = Annotated[Actor, Depends(mutation)]

    @router.get("/demo/profile")
    def demo(synthetic: Literal["true"]) -> ProfileView:
        return demo_profile()

    @router.get("/profile")
    def profile(actor: Read) -> ProfileView:
        return workspace.profile(actor)

    @router.put("/profile")
    def edit(actor: Write, body: Edit) -> ProfileView:
        return workspace.edit(actor, body.version, body.preferences.model_dump(), body.reports)

    @router.put("/profile/claims")
    def review(actor: Write, body: Changes) -> ProfileView:
        return workspace.review(actor, body.version, body.decisions)

    @router.delete(
        "/profile", status_code=204, responses={202: {"description": "Object purge queued"}}
    )
    def clear(actor: Write, version: int, confirm: Literal["clear-resume-data"]) -> Response:
        return Response(status_code=204 if workspace.clear(actor, version) else 202)

    @router.post(
        "/uploads",
        status_code=201,
        openapi_extra={"requestBody": {"required": True, "content": CONTENT}},
    )
    async def upload(request: Request, actor: Write, idempotency_key: Key) -> Upload:
        if hosted:
            raise ResumeError("hosted_uploads_disabled", 403)
        media, data = await document(request)
        return await run_in_threadpool(workspace.upload, actor, idempotency_key, media, data)

    @router.get("/uploads/{uid}")
    def get(actor: Read, uid: UUID) -> Upload:
        return workspace.get(actor, uid)

    @router.post("/uploads/{uid}/extract", status_code=202)
    def extract(
        actor: Write, uid: UUID, idempotency_key: Key, body: Extraction | None = None
    ) -> Job:
        body = body or Extraction()
        return workspace.enqueue(actor, uid, idempotency_key, body.mode, body.consent)

    @router.get("/uploads/{uid}/claims")
    def claims(actor: Read, uid: UUID, offset: Offset = 0, limit: Limit = 20) -> list[Review]:
        return workspace.claims(actor, uid, offset, limit)

    @router.delete(
        "/uploads/{uid}", status_code=204, responses={202: {"description": "Object purge queued"}}
    )
    def delete(actor: Write, uid: UUID) -> Response:
        return Response(status_code=204 if workspace.delete(actor, uid) else 202)

    return router
