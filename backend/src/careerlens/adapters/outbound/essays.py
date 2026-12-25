import json
from uuid import UUID

from sqlalchemy import Connection, Engine, RowMapping, text

from careerlens.application.ports.essay import AnalysisError, DraftError, EssayLLM
from careerlens.application.use_cases.essay import PROMPT, assess
from careerlens.config import Settings
from careerlens.corpus import fingerprint
from careerlens.domain.core import Failure, Job

from .budgets import reserve
from .queue import JobRepository, job


def target(db: Connection, role: str | None) -> tuple[str | None, str]:
    if not role:
        return None, ""
    row = db.execute(
        text("""SELECT r.title,r.description,s.version,s.content_hash
        FROM roles r JOIN source_documents s ON s.id=r.source_id
        WHERE r.id=:role AND r.status='active' AND s.status='active'
        FOR SHARE OF r,s"""),
        dict(role=role),
    ).first()
    if not row:
        raise DraftError(409, "stale_role")
    return fingerprint(tuple(row)), (row.title + " " + row.description)[:2000]


def draft(db: Connection, owner: UUID, eid: UUID) -> RowMapping:
    row = (
        db.execute(
            text("""SELECT id,body,version,role_id,role_hash FROM essays
        WHERE owner_id=:owner AND id=:eid AND retain_until>now()
        AND body IS NOT NULL FOR UPDATE"""),
            dict(owner=owner, eid=eid),
        )
        .mappings()
        .first()
    )
    if not row:
        raise DraftError(404, "essay_unavailable")
    return row


def current_role(db: Connection, row: RowMapping) -> str:
    digest, description = target(db, row["role_id"])
    if digest != row["role_hash"]:
        raise DraftError(409, "stale_role")
    return description


class SqlDrafts:
    def __init__(self, engine: Engine):
        self.engine = engine

    def create(self, owner: UUID, key: str, body: str, role: str | None) -> UUID:
        with self.engine.begin() as db:
            digest = fingerprint([body, role])
            row = db.execute(
                text("""INSERT INTO essays(id,owner_id,body,role_id,role_hash,idem,body_hash)
                VALUES(gen_random_uuid(),:owner,:body,:role,:snapshot,:key,:digest)
                ON CONFLICT(owner_id,idem) DO UPDATE SET idem=excluded.idem
                WHERE essays.body_hash=excluded.body_hash RETURNING id"""),
                dict(
                    owner=owner,
                    body=body,
                    role=role,
                    snapshot=target(db, role)[0],
                    key=key,
                    digest=digest,
                ),
            ).first()
            if not row:
                raise DraftError(409, "key_conflict")
            return UUID(str(row.id))

    def listing(self, owner: UUID, offset: int = 0, limit: int = 20) -> list[dict[str, object]]:
        with self.engine.connect() as db:
            return [
                dict(r)
                for r in db.execute(
                    text("""SELECT id,version,role_id FROM essays
                WHERE owner_id=:owner AND body IS NOT NULL AND retain_until>now()
                ORDER BY id LIMIT :limit OFFSET :offset"""),
                    dict(owner=owner, limit=limit, offset=offset),
                ).mappings()
            ]

    def read(self, owner: UUID, eid: UUID) -> dict[str, object]:
        with self.engine.begin() as db:
            row = draft(db, owner, eid)
            result = dict(row)
            try:
                current_role(db, row)
            except DraftError:
                result.update(stale_role=True, feedback=[])
            else:
                results = db.execute(
                    text("""SELECT id AS job_id,rubric,prompt_version,model_version,
                    mode,draft_version FROM essay_feedback WHERE owner_id=:owner AND essay_id=:eid
                    ORDER BY created_at DESC"""),
                    dict(owner=owner, eid=eid),
                ).mappings()
                result.update(stale_role=False, feedback=[dict(r) for r in results])
            del result["role_hash"]
            return result

    def update(self, owner: UUID, eid: UUID, version: int, body: str, role: str | None) -> None:
        with self.engine.begin() as db:
            if draft(db, owner, eid)["version"] != version:
                raise DraftError(409, "stale_draft")
            db.execute(
                text("""UPDATE essays SET body=:body,version=version+1,role_id=:role,
                role_hash=:snapshot WHERE id=:eid AND owner_id=:owner"""),
                dict(eid=eid, owner=owner, body=body, role=role, snapshot=target(db, role)[0]),
            )
            db.execute(text("DELETE FROM essay_feedback WHERE essay_id=:eid"), dict(eid=eid))
            db.execute(
                text("""UPDATE jobs SET state='failed',failure='invalid_source',
                fence=NULL,lease_until=NULL WHERE essay_id=:eid AND state IN ('queued','running')
                """),
                dict(eid=eid),
            )

    def delete(self, owner: UUID, eid: UUID) -> None:
        with self.engine.begin() as db:
            draft(db, owner, eid)
            db.execute(text("DELETE FROM essays WHERE owner_id=:o AND id=:e"), dict(o=owner, e=eid))

    def enqueue(
        self, owner: UUID, eid: UUID, key: str, version: int, mode: str, consent: bool
    ) -> Job:
        if mode != "baseline" and not consent:
            raise DraftError(403, "consent_required")
        with self.engine.begin() as db:
            row = draft(db, owner, eid)
            if row["version"] != version:
                raise DraftError(409, "stale_draft")
            current_role(db, row)
            db.execute(text("SELECT id FROM users WHERE id=:o FOR UPDATE"), dict(o=owner))
            payload = dict(mode=mode, version=version, prompt=PROMPT)
            digest = fingerprint([str(eid), payload, consent])
            params = dict(
                owner=owner,
                eid=eid,
                key=key,
                digest=digest,
                payload=json.dumps(payload),
                consent=consent,
            )
            old = db.execute(
                text("SELECT * FROM jobs WHERE owner_id=:owner AND idem=:key"), params
            ).first()
            if old:
                if old.essay_id != eid or old.body_hash != digest:
                    raise DraftError(409, "key_conflict")
                return job(old)
            db.execute(
                text("""DELETE FROM essay_requests WHERE requested_at <
                clock_timestamp()-interval '1 minute'""")
            )
            if db.scalar(
                text("SELECT count(*)>=5 FROM essay_requests WHERE owner_id=:owner"), params
            ):
                raise DraftError(429, "essay_rate_limit")
            db.execute(text("INSERT INTO essay_requests(owner_id) VALUES(:owner)"), params)
            new = db.execute(
                text("""INSERT INTO jobs(owner_id,kind,idem,body_hash,essay_id,
                job_payload,consent_at) VALUES(:owner,'essay',:key,:digest,:eid,
                CAST(:payload AS jsonb),CASE WHEN :consent THEN now() END)
                ON CONFLICT(owner_id,idem) DO NOTHING RETURNING *"""),
                params,
            ).first()
            if not new:
                raise DraftError(409, "key_conflict")
            return job(new)


def run_essay(
    engine: Engine, provider: EssayLLM | None = None, settings: Settings | None = None
) -> bool:
    with engine.begin() as db:
        lease = JobRepository(db).claim("essay")
    if not lease:
        return False
    try:
        with engine.begin() as db:
            task = db.execute(
                text("""SELECT j.* FROM jobs j JOIN users u ON u.id=j.owner_id
                WHERE u.active AND j.id=:id AND j.fence=:fence"""),
                vars(lease),
            ).one()
            row = draft(db, task.owner_id, task.essay_id)
            payload = task.job_payload
            if payload["version"] != row["version"] or payload["prompt"] != PROMPT:
                raise AnalysisError(Failure.SOURCE)
            role = current_role(db, row)
            selected = None
            if payload["mode"] != "baseline":
                if not provider or payload["mode"] != ("mock" if provider.mock else "openai"):
                    raise AnalysisError(Failure.PROVIDER)
                selected = provider
            queue = JobRepository(db)
            if not queue.heartbeat(lease):
                return False
            if (
                selected
                and not selected.mock
                and task.consent_at
                and not reserve(engine, settings or Settings(), str(task.owner_id))
            ):
                raise AnalysisError(Failure.BUDGET)
            result = assess(row["body"], role, selected, consent=task.consent_at is not None)
            if not queue.finish(lease):
                raise AnalysisError(Failure.EXPIRED)
            rubric = json.dumps(result.pop("rubric"))
            db.execute(
                text("""INSERT INTO essay_feedback(id,owner_id,essay_id,draft_version,
                rubric,spans,prompt_version,model_version,mode)
                VALUES(:id,:owner,:eid,:version,CAST(:rubric AS jsonb),
                jsonb_path_query_array(CAST(:rubric AS jsonb),'$.*.evidence'),
                :prompt_version,:model_version,:mode)"""),
                dict(
                    id=lease.id,
                    owner=task.owner_id,
                    eid=task.essay_id,
                    version=row["version"],
                    rubric=rubric,
                    **result,
                ),
            )
        return True
    except AnalysisError as exc:
        reason = exc.reason
    except DraftError as error:
        reason = Failure.ROLE if error.code == "stale_role" else Failure.SOURCE
    except Exception:
        reason = Failure.PERMANENT
    with engine.begin() as db:
        return JobRepository(db).finish(lease, reason)
