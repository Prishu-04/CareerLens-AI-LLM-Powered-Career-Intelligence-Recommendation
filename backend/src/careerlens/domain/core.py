from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    STUDENT = "student"
    ADMIN = "admin"


@dataclass(frozen=True)
class Actor:
    id: UUID
    role: Role

    def owns(self, owner: UUID) -> bool:
        return self.id == owner

    def manages_corpus(self) -> bool:
        return self.role == Role.ADMIN


@dataclass(frozen=True)
class Profile:
    id: UUID
    owner_id: UUID
    version: int
    preferences: dict[str, object]


@dataclass(frozen=True)
class Claim:
    id: UUID
    profile_id: UUID
    kind: str
    normalized_value: str
    start_offset: int
    end_offset: int
    confirmed: bool


@dataclass(frozen=True)
class LoginFlow:
    state: str
    nonce: str
    verifier: str


class Failure(StrEnum):
    TIMEOUT = "provider_timeout"
    QUOTA = "provider_quota"
    ROLE = "stale_role"
    CONSENT = "consent_required"
    BUDGET = "token_budget"
    PROVIDER = "provider_unavailable"
    OUTPUT = "invalid_output"
    SOURCE = "invalid_source"
    TAXONOMY = "taxonomy_unavailable"
    EXPIRED = "lease_expired"
    TEMPORARY = "temporary"
    PERMANENT = "permanent"


class State(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class Job:
    id: UUID
    owner_id: UUID
    state: State
    attempts: int
    failure: Failure | None
    kind: str = "test"
    result_url: str | None = None


@dataclass(frozen=True)
class Lease:
    id: UUID
    fence: UUID


@dataclass(frozen=True)
class DeleteAccount:
    owner_id: UUID
    confirmed_at_epoch: int
    idempotency_key: str


class ReplayConflict(Exception):
    pass


class InvalidIdentity(Exception):
    pass
