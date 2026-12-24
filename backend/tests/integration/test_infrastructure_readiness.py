"""Live PostgreSQL/Redis connectivity check, enabled in integration environments."""

import os

import pytest

from careerlens.adapters.outbound.readiness import InfrastructureReadinessAdapter

pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL") or not os.getenv("REDIS_URL"),
    reason="DATABASE_URL and REDIS_URL are required for real infrastructure integration",
)


@pytest.mark.asyncio
async def test_postgres_and_redis_are_reachable() -> None:
    adapter = InfrastructureReadinessAdapter(
        os.environ["DATABASE_URL"], os.environ["REDIS_URL"]
    )
    assert await adapter.check() == {"database": True, "cache": True}
