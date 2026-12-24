"""Composition root for application and infrastructure dependencies."""

from fastapi import FastAPI

from careerlens.adapters.inbound.api.v1.health import router as health_router
from careerlens.adapters.outbound.readiness import InfrastructureReadinessAdapter
from careerlens.application.ports.readiness import DependencyReadiness
from careerlens.application.use_cases.check_readiness import CheckReadiness
from careerlens.config import Settings
from careerlens.logging_config import configure_logging
from careerlens.main import create_app


def build_app(
    settings: Settings | None = None,
    readiness_probe: DependencyReadiness | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings()
    probe = readiness_probe or InfrastructureReadinessAdapter(
        resolved_settings.database_url, resolved_settings.redis_url
    )
    configure_logging(resolved_settings.log_level)
    return create_app(
        resolved_settings,
        CheckReadiness(probe),
        health_router,
    )
