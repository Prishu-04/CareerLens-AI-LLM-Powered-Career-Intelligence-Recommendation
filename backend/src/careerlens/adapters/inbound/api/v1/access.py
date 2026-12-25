from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, Security
from fastapi.responses import RedirectResponse
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from careerlens.adapters.outbound.student import Students
from careerlens.application.ports.copilot import Copilot
from careerlens.application.ports.core import Identity, Transactions
from careerlens.application.ports.essay import Drafts
from careerlens.application.ports.ranking import Recommendations
from careerlens.application.ports.resume import Workspace
from careerlens.config import Settings
from careerlens.domain.core import Actor, Job, LoginFlow, ReplayConflict, Role

from ..schemas.health import ErrorEnvelope
from .companies import company_routes
from .copilot import chat_routes
from .essays import essay_routes
from .page import Limit, Offset
from .ranking import ranking_routes
from .resume import resume_routes
from .student import student_routes


class SessionView(BaseModel):
    id: UUID
    role: Role
    csrf: str


class Probe(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    sequence: int = Field(ge=0, le=1000000)


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def routes(
    settings: Settings,
    tx: Transactions,
    identity: Identity | None,
    workspace: Workspace,
    recommendations: Recommendations,
    essays: Drafts,
    copilot: Copilot,
    students: Students,
) -> APIRouter:
    router = APIRouter(
        prefix="/api/v1",
        responses={n: {"model": ErrorEnvelope} for n in (401, 403, 404, 409, 413, 422, 429, 503)},
    )
    session = "__Host-session" if settings.cookie_secure else "session"
    flow_cookie = "__Host-login" if settings.cookie_secure else "login"

    def current(
        request: Request,
        token: Annotated[str | None, Security(APIKeyCookie(name=session, auto_error=False))],
    ) -> tuple[Actor, str]:
        if not token or identity is None:
            raise HTTPException(401)
        with tx() as uow:
            result = uow.sessions.resolve(digest(token), identity.issuer)
        if not result:
            raise HTTPException(401)
        return result

    Auth = Annotated[tuple[Actor, str], Depends(current)]

    def mutation(
        auth: Auth,
        origin: Annotated[str | None, Header()] = None,
        x_csrf_token: Annotated[str | None, Header()] = None,
    ) -> Actor:
        if origin != settings.app_origin or not compare_digest(
            (x_csrf_token or "").encode(), auth[1].encode()
        ):
            raise HTTPException(403)
        return auth[0]

    @router.get("/auth/login", response_class=RedirectResponse, status_code=303)
    def login() -> RedirectResponse:
        if identity is None:
            raise HTTPException(503, "login_disabled")
        flow = LoginFlow(token_urlsafe(), token_urlsafe(), token_urlsafe(48))
        token = token_urlsafe()
        try:
            url = identity.authorize(flow)
        except Exception:
            raise HTTPException(503) from None
        with tx() as uow:
            uow.sessions.start(digest(token), flow)
        response = RedirectResponse(url, 303)
        response.set_cookie(
            flow_cookie,
            token,
            max_age=300,
            secure=settings.cookie_secure,
            httponly=True,
            samesite="lax",
        )
        return response

    @router.get("/auth/callback", response_class=RedirectResponse, status_code=303)
    def callback(request: Request, code: str, state: str) -> RedirectResponse:
        if not identity or not code:
            raise HTTPException(401)
        with tx() as uow:
            flow = uow.sessions.consume(digest(request.cookies.get(flow_cookie, "")), state)
        if not flow:
            raise HTTPException(401)
        try:
            subject = identity.exchange(code, flow)
        except Exception:
            raise HTTPException(401) from None
        token = token_urlsafe()
        with tx() as uow:
            uow.sessions.revoke(digest(request.cookies.get(session, "")))
            uow.sessions.issue(identity.issuer, subject, digest(token), token_urlsafe())
        response = RedirectResponse("/api/v1/me", 303)
        response.delete_cookie(flow_cookie, secure=settings.cookie_secure)
        response.set_cookie(
            session,
            token,
            max_age=3600,
            secure=settings.cookie_secure,
            httponly=True,
            samesite="lax",
        )
        return response

    @router.get("/me")
    def me(auth: Auth) -> SessionView:
        actor, csrf = auth
        return SessionView(id=actor.id, role=actor.role, csrf=csrf)

    @router.post("/auth/logout", status_code=204)
    def logout(
        request: Request, response: Response, actor: Annotated[Actor, Depends(mutation)]
    ) -> None:
        with tx() as uow:
            uow.sessions.revoke(digest(request.cookies[session]))
        response.delete_cookie(session, secure=settings.cookie_secure)

    @router.post("/jobs/test", status_code=202)
    def submit(
        actor: Annotated[Actor, Depends(mutation)],
        body: Probe,
        idempotency_key: Annotated[str, Header(pattern=r"^[A-Za-z0-9._-]{1,100}$")],
    ) -> Job:
        if settings.app_env == "production":
            raise HTTPException(403)
        try:
            with tx() as uow:
                return uow.jobs.enqueue(actor.id, idempotency_key, digest(body.model_dump_json()))
        except ReplayConflict:
            raise HTTPException(409) from None

    @router.get("/jobs/{job_id}")
    def status(auth: Auth, job_id: UUID) -> Job:
        actor, _ = auth
        with tx() as uow:
            result = uow.jobs.get(actor, job_id)
        if not result:
            raise HTTPException(404)
        return result

    @router.get("/admin/corpus")
    def summary(auth: Auth, offset: Offset = 0, limit: Limit = 20) -> dict[str, object]:
        actor, _ = auth
        if not actor.manages_corpus():
            raise HTTPException(403)
        with tx() as uow:
            total = uow.corpus_count(actor)
        with students.engine.connect() as db:
            rows = db.execute(
                text("""SELECT id,status,version,synthetic,effective_date
                FROM source_documents WHERE scope='public' ORDER BY id
                LIMIT :limit OFFSET :offset"""),
                dict(limit=limit, offset=offset),
            ).mappings()
            return {"sources": total, "items": [dict(row) for row in rows]}

    def reader(auth: Auth) -> Actor:
        return auth[0]

    router.include_router(
        resume_routes(workspace, reader, mutation, settings.app_env == "production")
    )
    router.include_router(ranking_routes(recommendations, reader, mutation))
    router.include_router(student_routes(students, reader, mutation, settings, session))
    router.include_router(essay_routes(essays, reader, mutation, settings.app_env))
    router.include_router(chat_routes(copilot, reader, mutation, settings.app_env == "production"))
    if hasattr(tx, "engine"):
        router.include_router(
            company_routes(tx.engine, reader, mutation, settings.app_env == "production")
        )
    return router
