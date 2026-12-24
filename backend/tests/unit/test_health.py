from collections.abc import Mapping

import pytest
from fastapi.testclient import TestClient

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


def test_health_routes_return_request_ids_and_sanitized_readiness() -> None:
    app = build_app(
        Settings(_env_file=None, app_env="test"),
        FakeReadiness({"database": True, "cache": False}),
    )

    with TestClient(app) as client:
        live = client.get("/health/live", headers={"x-request-id": "phase1-test-01"})
        ready = client.get("/health/ready")

    assert live.status_code == 200
    assert live.json()["request_id"] == "phase1-test-01"
    assert live.headers["x-request-id"] == "phase1-test-01"
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["checks"] == {"database": True, "cache": False}
    assert "error" not in str(ready.json()).lower()


def test_readiness_fails_when_authoritative_database_is_unavailable() -> None:
    app = build_app(Settings(_env_file=None, app_env="test"), FakeReadiness({"database": False}))
    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_production_rejects_development_identity_and_weak_defaults() -> None:
    with pytest.raises(ValueError, match="Local development identity"):
        Settings(
            _env_file=None,
            app_env="production",
            local_dev_identity_enabled=True,
            session_secret="a" * 40,
            cookie_secure=True,
        )
    with pytest.raises(ValueError, match="session secret"):
        Settings(_env_file=None, app_env="production", session_secret="short", cookie_secure=True)
    with pytest.raises(ValueError, match="secure cookies"):
        Settings(_env_file=None, app_env="production", session_secret="s" * 40)


def test_unknown_route_uses_uniform_error_envelope() -> None:
    app = build_app(Settings(_env_file=None, app_env="test"), FakeReadiness({}))
    with TestClient(app) as client:
        response = client.get("/not-a-route")

    assert response.status_code == 404
    assert set(response.json()) == {"code", "message", "request_id", "details"}
    assert response.headers["x-request-id"] == response.json()["request_id"]
