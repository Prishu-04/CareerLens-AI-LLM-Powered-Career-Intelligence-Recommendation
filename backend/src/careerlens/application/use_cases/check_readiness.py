"""Readiness orchestration."""

from careerlens.application.dto.health import ReadinessResult
from careerlens.application.ports.readiness import DependencyReadiness


class CheckReadiness:
    def __init__(self, probe: DependencyReadiness) -> None:
        self._probe = probe

    async def execute(self) -> ReadinessResult:
        checks = await self._probe.check()
        return ReadinessResult(ready=all(checks.values()), checks=checks)
