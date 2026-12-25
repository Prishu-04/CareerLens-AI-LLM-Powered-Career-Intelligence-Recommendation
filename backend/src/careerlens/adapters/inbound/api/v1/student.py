from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from careerlens.adapters.outbound.minilm import ROOT, verify
from careerlens.adapters.outbound.ranker import load_model
from careerlens.adapters.outbound.student import Dashboard, Receipt, Students
from careerlens.config import Settings
from careerlens.domain.core import Actor
from careerlens.domain.resume import ResumeError

from .page import Limit, Offset


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: Literal["saved", "dismissed"] = "saved"
    consent: bool = Field(default=False, strict=True)
    recommendation_id: UUID | None = None


class Rating(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role_id: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,120}$")
    consent: bool = Field(strict=True)
    rating: int = Field(strict=True, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500, pattern=r"^[^\x00<>]*$")
    recommendation_id: UUID | None = None


class DemoMetrics(BaseModel):
    synthetic: Literal[True]
    label: str
    roles: int
    companies: int
    reviews: int


class Features(BaseModel):
    login: Literal["configured", "disabled"]
    private_essays: Literal["enabled", "disabled"]
    uploads: Literal["enabled", "disabled"]
    synthetic_import: Literal["admin_only", "disabled"]
    chat: Literal["mock", "configured", "disabled", "unavailable"]


def student_routes(
    service: Students,
    reader: Callable[..., Actor],
    mutation: Callable[..., Actor],
    settings: Settings,
    session: str,
) -> APIRouter:
    router = APIRouter(tags=["Student workspace"])
    Read = Annotated[Actor, Depends(reader)]
    Write = Annotated[Actor, Depends(mutation)]

    @router.get("/dashboard")
    def dashboard(actor: Read, offset: Offset = 0, limit: Limit = 20) -> Dashboard:
        return service.dashboard(actor.id, offset, limit)

    @router.get("/demo/dashboard", response_model=DemoMetrics)
    def demo() -> dict[str, int | str | bool]:
        return service.demo()

    @router.put("/saved-roles/{role_id}", status_code=204)
    def save(actor: Write, role_id: str, body: Decision | None = None) -> None:
        body = body or Decision()
        if body.state == "dismissed" and not body.consent:
            raise ResumeError("consent_required", 403)
        service.decide(actor.id, role_id, body.state, body.recommendation_id)

    @router.delete("/saved-roles/{role_id}", status_code=204)
    def unsave(actor: Write, role_id: str) -> None:
        service.decide(actor.id, role_id, "remove", None)

    @router.post("/feedback", status_code=201)
    def feedback(
        actor: Write,
        body: Rating,
        idempotency_key: Annotated[str, Header(pattern=r"^[a-zA-Z0-9._-]{1,100}$")],
    ) -> dict[str, UUID]:
        if not body.consent:
            raise ResumeError("consent_required", 403)
        return {
            "id": service.feedback(
                actor.id,
                body.role_id,
                body.recommendation_id,
                body.rating,
                body.comment,
                idempotency_key,
            )
        }

    @router.delete("/me", responses={202: {"model": Receipt}})
    def erase(actor: Write, confirm: Literal["delete-account"], response: Response) -> Receipt:
        result = service.erase(actor)
        response.delete_cookie(session, secure=settings.cookie_secure)
        if result.status == "queued":
            response.status_code = 202
        return result

    @router.get("/deletions/{job_id}")
    def receipt(job_id: UUID, x_deletion_token: Annotated[str, Header(max_length=100)]) -> Receipt:
        return service.receipt(job_id, x_deletion_token)

    @router.get("/admin/metrics")
    def metrics(actor: Read, request: Request) -> dict[str, object]:
        if not actor.manages_corpus():
            raise HTTPException(403)
        with service.engine.connect() as db:
            counts = {
                r.state: r.n
                for r in db.execute(text("SELECT state,count(*) n FROM jobs GROUP BY state"))
            }
            used = db.scalar(
                text(
                    "SELECT calls FROM provider_usage WHERE bucket='global' "
                    "AND day=(now() AT TIME ZONE 'UTC')::date"
                )
            )
        return dict(
            http=dict(request.app.state.metrics),
            jobs=counts,
            provider_attempts_today=used or 0,
            daily_llm_budget=settings.daily_llm_budget,
        )

    @router.get("/admin/models")
    def models(actor: Read) -> dict[str, str]:
        if not actor.manages_corpus():
            raise HTTPException(403)
        try:
            ranking = load_model(Path("ranking/ranker.json")).version
        except OSError, KeyError, TypeError, ValueError:
            ranking = "keyword_fallback"
        try:
            verify(ROOT)
            embedding = "verified"
        except OSError, ValueError:
            embedding = "unavailable"
        with service.engine.connect() as db:
            worker = db.execute(
                text("SELECT * FROM worker_status WHERE seen>now()-interval '2 minutes'")
            ).first()
            indexed = db.scalar(text("SELECT publication FROM corpus_state"))
        chat = str(settings.chat_provider)
        if chat == "openai":
            chat = (
                "configured"
                if settings.chat_model and settings.chat_openai_key.get_secret_value()
                else "unavailable"
            )
        return dict(
            ranking=ranking,
            embedding=embedding,
            chat=chat,
            corpus="published" if indexed else "unavailable",
            worker="recent_heartbeat" if worker else "unavailable",
            essay_provider=("configured" if worker.essay_enabled else "disabled")
            if worker
            else "unknown",
            extraction_provider=("configured" if worker.extraction_enabled else "disabled")
            if worker
            else "unknown",
        )

    @router.get("/features", response_model=Features)
    def features() -> dict[str, str]:
        local = settings.app_env != "production"
        chat = str(settings.chat_provider)
        if chat == "openai":
            chat = (
                "configured"
                if settings.chat_model and settings.chat_openai_key.get_secret_value()
                else "unavailable"
            )
        return dict(
            login="configured"
            if settings.oidc_issuer or settings.local_dev_identity_enabled
            else "disabled",
            private_essays="enabled" if local else "disabled",
            uploads="enabled" if local else "disabled",
            synthetic_import="admin_only" if local else "disabled",
            chat=chat,
        )

    return router
