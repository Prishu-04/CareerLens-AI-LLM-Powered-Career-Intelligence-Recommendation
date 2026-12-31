"""Composition root for application and infrastructure dependencies."""

from hmac import compare_digest

import httpx
from fastapi import FastAPI, Header, HTTPException
from sqlalchemy import text

from careerlens.adapters.inbound.api.v1.access import routes
from careerlens.adapters.inbound.api.v1.health import router as health_router
from careerlens.adapters.outbound.copilot import SqlCopilot
from careerlens.adapters.outbound.database import Database, engine_for
from careerlens.adapters.outbound.essay_llm import OpenAIReviewer
from careerlens.adapters.outbound.essays import SqlDrafts, run_essay
from careerlens.adapters.outbound.extraction_job import run_extraction
from careerlens.adapters.outbound.identity import OIDC, LocalIdentity
from careerlens.adapters.outbound.llm import StructuredSelector
from careerlens.adapters.outbound.readiness import InfrastructureReadinessAdapter
from careerlens.adapters.outbound.recommendations import SqlRecommendations
from careerlens.adapters.outbound.storage import LocalObjects, RedisPublicCache, VercelBlobObjects
from careerlens.adapters.outbound.student import Students
from careerlens.adapters.outbound.workspace import SqlWorkspace, sweep
from careerlens.application.ports.core import Identity
from careerlens.application.ports.readiness import DependencyReadiness
from careerlens.application.use_cases.check_readiness import CheckReadiness
from careerlens.config import Settings
from careerlens.logging_config import configure_logging
from careerlens.main import create_app


def build_app(
    settings: Settings | None = None,
    readiness_probe: DependencyReadiness | None = None,
    *,
    test_transport: httpx.BaseTransport | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings()
    probe = readiness_probe or InfrastructureReadinessAdapter(
        resolved_settings.database_url, resolved_settings.redis_url
    )
    configure_logging(resolved_settings.log_level)
    app = create_app(
        resolved_settings,
        CheckReadiness(probe),
        health_router,
    )
    if test_transport and resolved_settings.app_env != "test":
        raise ValueError("Test transport outside tests")
    identity: Identity | None = None
    if resolved_settings.local_dev_identity_enabled:
        identity = LocalIdentity(resolved_settings)
    elif resolved_settings.oidc_issuer:
        identity = OIDC(resolved_settings, test_transport)
    app.state.objects = (
        VercelBlobObjects()
        if resolved_settings.vercel
        else LocalObjects(resolved_settings.object_root)
    )
    app.state.cache = RedisPublicCache(resolved_settings.redis_url)
    app.state.database = Database(engine_for(resolved_settings.database_url))
    workspace = SqlWorkspace(
        app.state.database.engine, app.state.objects, resolved_settings.retention_days
    )
    app.include_router(
        routes(
            resolved_settings,
            app.state.database,
            identity,
            workspace,
            SqlRecommendations(app.state.database.engine),
            SqlDrafts(app.state.database.engine),
            SqlCopilot(app.state.database.engine, resolved_settings),
            Students(app.state.database.engine, app.state.objects),
        )
    )

    @app.get("/internal/worker-tick", include_in_schema=False)
    def worker_tick(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        secret = resolved_settings.cron_secret.get_secret_value()
        if not secret or not compare_digest(authorization or "", f"Bearer {secret}"):
            raise HTTPException(status_code=401)
        engine = app.state.database.engine
        objects = app.state.objects
        extractor = (
            StructuredSelector(
                resolved_settings.extraction_url,
                resolved_settings.extraction_model,
                resolved_settings.extraction_key.get_secret_value(),
            )
            if resolved_settings.extraction_url
            else None
        )
        reviewer = (
            OpenAIReviewer(resolved_settings)
            if resolved_settings.essay_provider_approved
            and resolved_settings.essay_model
            and resolved_settings.essay_openai_key.get_secret_value()
            else None
        )
        extracted = run_extraction(engine, objects, extractor, resolved_settings)
        essay = run_essay(engine, reviewer, resolved_settings)
        sweep(engine, objects)
        with engine.begin() as connection:
            connection.execute(
                text("""INSERT INTO worker_status VALUES(true,now(),:e,:x)
                ON CONFLICT(singleton) DO UPDATE SET seen=now(),essay_enabled=:e,
                extraction_enabled=:x"""),
                dict(e=reviewer is not None, x=extractor is not None),
            )
        return {"extraction_processed": extracted, "essay_processed": essay}

    return app
