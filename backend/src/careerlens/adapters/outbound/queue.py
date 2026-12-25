from uuid import UUID

from sqlalchemy import Connection, Row, text

from careerlens.domain.core import Actor, Failure, Job, Lease, ReplayConflict, State


def job(row: Row[tuple[object, ...]]) -> Job:
    url = None
    if row.state == "succeeded":
        if row.kind == "extract":
            url = f"/api/v1/uploads/{row.upload_id}/claims"
        elif row.kind == "essay":
            url = f"/api/v1/essays/{row.essay_id}"
        elif row.kind == "company_analysis":
            url = f"/api/v1/companies/{row.company_id}/insights"
        elif row.kind == "ingest":
            url = "/api/v1/admin/corpus/events"
    return Job(
        row.id,
        row.owner_id,
        State(row.state),
        row.attempts,
        Failure(row.failure) if row.failure else None,
        row.kind,
        url,
    )


LIVE = "id=:id AND fence=:fence AND state='running' AND lease_until>clock_timestamp()"


class JobRepository:
    def __init__(self, db: Connection):
        self.db = db

    def enqueue(self, owner: UUID, key: str, digest: str) -> Job:
        params = dict(owner=owner, key=key, digest=digest)
        row = self.db.execute(
            text("""INSERT INTO jobs(owner_id,kind,idem,body_hash)
            VALUES(:owner,'test',:key,:digest) ON CONFLICT(owner_id,idem) DO NOTHING
            RETURNING *"""),
            params,
        ).first()
        if row:
            self.db.execute(
                text("""INSERT INTO audit_events(actor_id,event,target_id)
                VALUES(:owner,'enqueue',:id)"""),
                dict(owner=owner, id=row.id),
            )
        else:
            row = self.db.execute(
                text("""SELECT * FROM jobs WHERE owner_id=:owner AND idem=:key
                AND kind='test' AND body_hash=:digest"""),
                params,
            ).first()
            if not row:
                raise ReplayConflict
        return job(row)

    def get(self, actor: Actor, job_id: UUID) -> Job | None:
        row = self.db.execute(
            text("SELECT * FROM jobs WHERE owner_id=:owner AND id=:id"),
            dict(owner=actor.id, id=job_id),
        ).first()
        return job(row) if row else None

    def claim(self, kind: str = "test") -> Lease | None:
        if kind not in ("test", "extract", "essay", "ingest"):
            raise ValueError("Unregistered handler")
        self.db.execute(
            text("""UPDATE jobs SET state='failed',failure='lease_expired',
            fence=NULL,lease_until=NULL WHERE kind=:kind AND state='running'
            AND lease_until<=now() AND attempts=3"""),
            dict(kind=kind),
        )
        row = self.db.execute(
            text("""WITH candidate AS (
            SELECT id FROM jobs WHERE kind=:kind AND attempts<3 AND
            ((state='queued' AND available_at<=now()) OR (state='running' AND lease_until<=now()))
            ORDER BY available_at,id LIMIT 1 FOR UPDATE SKIP LOCKED)
            UPDATE jobs SET state='running', attempts=attempts+1, fence=gen_random_uuid(),
            lease_until=clock_timestamp()+interval '30 seconds',failure=NULL
            WHERE id IN (SELECT id FROM candidate) RETURNING id,fence"""),
            dict(kind=kind),
        ).first()
        return Lease(row.id, row.fence) if row else None

    def heartbeat(self, lease: Lease) -> bool:
        return (
            self.db.execute(
                text(
                    """UPDATE jobs SET lease_until=clock_timestamp()+
            interval '30 seconds' WHERE """
                    + LIVE
                ),
                vars(lease),
            ).rowcount
            == 1
        )

    def finish(self, lease: Lease, failure: Failure | None = None) -> bool:
        return (
            self.db.execute(
                text(
                    """UPDATE jobs SET fence=NULL,lease_until=NULL,
            failure=:failure, state=CASE WHEN CAST(:failure AS text) IS NULL THEN 'succeeded'
            WHEN :failure IN ('temporary','provider_timeout') AND attempts<3
            THEN 'queued' ELSE 'failed' END,
            available_at=now()+power(2,attempts)*interval '1 second' WHERE """
                    + LIVE
                ),
                dict(**vars(lease), failure=failure.value if failure else None),
            ).rowcount
            == 1
        )
