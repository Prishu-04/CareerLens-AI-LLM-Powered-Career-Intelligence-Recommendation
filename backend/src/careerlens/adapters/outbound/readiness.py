"""Database and Redis readiness probes; details are deliberately not returned."""

import asyncio
from collections.abc import Awaitable, Callable

import asyncpg
from redis.asyncio import Redis


class InfrastructureReadinessAdapter:
    def __init__(self, database_url: str, redis_url: str, timeout_seconds: float = 1.0) -> None:
        self._database_url = database_url
        self._redis_url = redis_url
        self._timeout_seconds = timeout_seconds

    async def _database_available(self) -> bool:
        connection: asyncpg.Connection | None = None
        try:
            connection = await asyncpg.connect(self._database_url, timeout=self._timeout_seconds)
            return bool(
                await connection.fetchval(
                    "SELECT version_num='010_admin_auth' "
                    "AND to_regclass('provider_usage') IS NOT NULL "
                    "AND EXISTS(SELECT 1 FROM pg_extension WHERE extname='vector') "
                    "FROM alembic_version",
                    timeout=self._timeout_seconds,
                )
            )
        except Exception:
            return False
        finally:
            if connection is not None:
                await connection.close()

    async def _redis_available(self) -> bool:
        client: Redis = Redis.from_url(
            self._redis_url,
            socket_connect_timeout=self._timeout_seconds,
            socket_timeout=self._timeout_seconds,
        )
        try:
            return bool(await client.ping())
        except Exception:
            return False
        finally:
            await client.aclose()

    async def check(self) -> dict[str, bool]:
        checks: tuple[tuple[str, Callable[[], Awaitable[bool]]], ...] = (
            ("database", self._database_available),
            ("cache", self._redis_available),
        )
        results = await asyncio.gather(*(probe() for _, probe in checks))
        return {name: available for (name, _), available in zip(checks, results, strict=True)}
