from collections.abc import Mapping

import pytest
from httpx import ASGITransport, AsyncClient

from careerlens.application.dto.health import ReadinessResult
from careerlens.application.use_cases.check_readiness import CheckReadiness
from careerlens.composition import build_app
from careerlens.config import Settings


class FakeReadiness:
    def __init__(self, checks: Mapping[str, bool]) -> None:
        self._checks = dict(checks)

    async def check(self) -> dict[str, bool]:
        return self._checks


@pytest.mark.asyncio
async def test_cache_is_optional_for_readiness() -> None:
    use_case = CheckReadiness(FakeReadiness({"database": True, "cache": False}))

    result = await use_case.execute()

    assert result == ReadinessResult(ready=True, checks={"database": True, "cache": False})


async def test_health_routes_return_request_ids_and_sanitized_readiness() -> None:
    app = build_app(
        Settings(_env_file=None, app_env="test"),
        FakeReadiness({"database": True, "cache": False}),
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        live = await client.get("/health/live", headers={"x-request-id": "phase1-test-01"})
        ready = await client.get("/health/ready")

    assert live.status_code == 200
    assert live.json()["request_id"] == "phase1-test-01"
    assert live.headers["x-request-id"] == "phase1-test-01"
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["checks"] == {"database": True, "cache": False}
    assert "error" not in str(ready.json()).lower()


async def test_readiness_fails_when_authoritative_database_is_unavailable() -> None:
    app = build_app(Settings(_env_file=None, app_env="test"), FakeReadiness({"database": False}))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_production_rejects_development_identity_and_weak_defaults() -> None:
    hosted_database = "postgresql://service:non-local@db.internal:5432/careerlens"
    with pytest.raises(ValueError, match="Local development identity"):
        Settings(
            _env_file=None,
            app_env="production",
            local_dev_identity_enabled=True,
            database_url=hosted_database,
            session_secret="a" * 40,
            cookie_secure=True,
        )
    with pytest.raises(ValueError, match="session secret"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url=hosted_database,
            session_secret="short",
            cookie_secure=True,
        )
    with pytest.raises(ValueError, match="secure cookies"):
        Settings(
            _env_file=None,
            app_env="production",
            database_url=hosted_database,
            session_secret="s" * 40,
        )
    with pytest.raises(ValueError, match="database configuration"):
        Settings(_env_file=None, app_env="production", session_secret="s" * 40, cookie_secure=True)


@pytest.mark.parametrize(
    "override",
    [
        {"database_url": "postgresql://localhost/db"},
        {"database_url": "https://example.org/db"},
        {"app_origin": "http://example.org"},
        {"log_level": "DEBUG"},
        {"oidc_issuer": "https://user@issuer.example", "oidc_client_id": "test"},
        {"chat_provider": "openai", "daily_llm_budget": 0},
    ],
)
def test_unsafe_hosted_settings_are_redacted(override):
    config = dict(
        app_env="production",
        database_url="postgresql://db.internal/db",
        session_secret="s" * 40,
        cookie_secure=True,
        app_origin="https://example.org",
    )
    with pytest.raises(ValueError) as error:
        Settings(_env_file=None, **(config | override))
    assert config["session_secret"] not in str(error.value)


async def test_unknown_route_uses_uniform_error_envelope() -> None:
    app = build_app(Settings(_env_file=None, app_env="test"), FakeReadiness({}))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/not-a-route")

    assert response.status_code == 404
    assert set(response.json()) == {"code", "message", "request_id", "details"}
    assert response.headers["x-request-id"] == response.json()["request_id"]
