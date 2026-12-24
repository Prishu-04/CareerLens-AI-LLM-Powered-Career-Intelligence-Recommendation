"""Health-check result DTOs."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReadinessResult:
    ready: bool
    checks: dict[str, bool]
