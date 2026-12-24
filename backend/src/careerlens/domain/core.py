from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    STUDENT = 'student'
    ADMIN = 'admin'


@dataclass(frozen=True)
class Actor:
    id: UUID
    role: Role

    def owns(self, owner: UUID) -> bool:
        return self.id == owner

    def manages_corpus(self) -> bool:
        return self.role == Role.ADMIN


@dataclass(frozen=True)
class LoginFlow:
    state: str
    nonce: str
    verifier: str


class Failure(StrEnum):
    EXPIRED = 'lease_expired'
    TEMPORARY = 'temporary'
    PERMANENT = 'permanent'


class State(StrEnum):
    QUEUED = 'queued'
    RUNNING = 'running'
    SUCCEEDED = 'succeeded'
    FAILED = 'failed'


@dataclass(frozen=True)
class Job:
    id: UUID
    owner_id: UUID
    state: State
    attempts: int
    failure: Failure | None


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
