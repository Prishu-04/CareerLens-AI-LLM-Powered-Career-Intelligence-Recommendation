"""Readiness probe port."""

from typing import Protocol


class DependencyReadiness(Protocol):
    async def check(self) -> dict[str, bool]:
        """Return availability only; adapters must not expose connection details."""
