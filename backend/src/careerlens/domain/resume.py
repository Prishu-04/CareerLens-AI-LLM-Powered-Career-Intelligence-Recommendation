from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID

from careerlens.domain.core import Failure

type Mode = Literal["dictionary", "llm"]
type Report = Literal["self_reported", "missing", "unknown"]
type Decision = Literal["confirmed", "pending", "rejected"]
type Kind = Literal["skill", "project", "experience", "education"]


class ResumeError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code = code
        self.status = status


class ExtractionError(Exception):
    def __init__(self, reason: Failure):
        super().__init__(reason.value)
        self.reason = reason


@dataclass(frozen=True)
class Upload:
    id: UUID
    media_type: str
    checksum: str
    page_count: int
    parser_version: str
    status: str
    retain_until: datetime


@dataclass(frozen=True)
class Evidence:
    page: int
    start: int
    end: int
    quote: str


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    version: str


@dataclass(frozen=True)
class Suggestion:
    evidence: Evidence
    skill: Skill | None
    extractor_version: str
    kind: Kind = "skill"


@dataclass(frozen=True)
class Review:
    id: UUID
    upload_id: UUID
    suggestion: Suggestion
    decision: Decision


@dataclass(frozen=True)
class ProfileView:
    version: int
    preferences: dict[str, object]
    reports: dict[str, Report]
    confirmed_skills: list[str]
    unreported: Literal["unknown"] = "unknown"
    synthetic: bool = False
    confirmed_sections: dict[str, list[str]] = field(default_factory=dict)
