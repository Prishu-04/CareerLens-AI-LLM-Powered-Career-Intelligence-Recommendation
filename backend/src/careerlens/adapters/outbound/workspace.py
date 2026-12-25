"""Owner-scoped SQLAlchemy transactions for private profile and source records."""

import json
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import Connection, Engine, text

from careerlens.application.ports.core import PrivateObjects
from careerlens.domain.core import Actor, Job
from careerlens.domain.resume import (
    Decision,
    Evidence,
    Mode,
    ProfileView,
    Report,
    ResumeError,
    Review,
    Skill,
    Suggestion,
    Upload,
)

from .parser import PARSER, parse
from .queue import job


def digest(value: object) -> str:
    return sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def taxonomy(db: Connection) -> dict[str, Skill]:
    rows = db.execute(
        text("""SELECT s.id,normalized_name,alias,d.version FROM skills s
        JOIN source_documents d ON d.id=s.source_id AND d.status='active'
        LEFT JOIN skill_aliases a ON s.id=a.skill_id ORDER BY s.id,alias""")
    )
    result = {}
    for row in rows:
        skill = Skill(row.id, row.normalized_name, row.version)
        for term in (row.normalized_name, row.alias):
            if term:
                result[term.casefold()] = skill
    return result


def profile_id(db: Connection, owner: UUID) -> UUID:
    db.execute(
        text("INSERT INTO profiles(owner_id) VALUES(:o) ON CONFLICT DO NOTHING"), dict(o=owner)
    )
    pid: UUID = db.execute(
        text("SELECT id FROM profiles WHERE owner_id=:o FOR UPDATE"), dict(o=owner)
    ).scalar_one()
    return pid


def bump(db: Connection, owner: UUID, version: int | None = None) -> None:
    result = db.execute(
        text("""UPDATE profiles SET version=version+1, updated_at=now()
        WHERE owner_id=:o AND version=coalesce(:v,version)"""),
        dict(o=owner, v=version),
    )
    if result.rowcount != 1:
        raise ResumeError("stale_profile", 409)
    db.execute(text("DELETE FROM recommendations WHERE owner_id=:o"), dict(o=owner))


def snapshot(db: Connection, owner: UUID) -> ProfileView:
    profile = db.execute(
        text("SELECT * FROM profiles WHERE owner_id=:o FOR SHARE"), dict(o=owner)
    ).first()
    if not profile:
        return ProfileView(1, {}, {}, [])
    reports = {
        r.normalized_name: r.state
        for r in db.execute(
            text("""SELECT normalized_name,state
        FROM reported_skills JOIN skills ON skills.id=skill_id WHERE profile_id=:p"""),
            dict(p=profile.id),
        )
    }
    confirmed: list[str] = list(
        db.execute(
            text("""SELECT DISTINCT c.normalized_value FROM profile_claims c
        JOIN uploads u ON u.id=c.upload_id AND u.owner_id=c.owner_id
        WHERE c.owner_id=:o AND c.confirmed AND c.kind='skill' AND c.excerpt IS NOT NULL
        AND u.retain_until>now() ORDER BY c.normalized_value"""),
            dict(o=owner),
        ).scalars()
    )
    if any(reports.get(s) == "missing" for s in confirmed):
        raise ResumeError("conflicting_skill_state", 409)
    sections: dict[str, list[str]] = {}
    for row in db.execute(
        text("""SELECT c.kind,c.excerpt FROM profile_claims c
        JOIN uploads u ON u.id=c.upload_id AND u.owner_id=c.owner_id
        WHERE c.owner_id=:o AND c.confirmed AND c.kind<>'skill' AND c.excerpt IS NOT NULL
        AND u.retain_until>now() ORDER BY u.created_at,c.page,c.start_offset"""),
        dict(o=owner),
    ):
        sections.setdefault(row.kind, []).append(row.excerpt)
    return ProfileView(
        profile.version, profile.preferences, reports, confirmed, confirmed_sections=sections
    )


def lookup(db: Connection, owner: UUID, uid: UUID) -> Upload:
    row = db.execute(
        text("""SELECT * FROM uploads WHERE owner_id=:o AND id=:id
        AND retain_until>now() FOR SHARE"""),
        dict(o=owner, id=uid),
    ).first()
    if not row:
        raise ResumeError("upload_not_found", 404)
    return Upload(
        row.id,
        row.media_type,
        row.checksum,
        row.page_count,
        row.parser_version,
        row.status,
        row.retain_until,
    )


class SqlWorkspace:
    def __init__(self, engine: Engine, objects: PrivateObjects, days: int):
        self.engine = engine
        self.objects = objects
        self.days = days

    def profile(self, actor: Actor) -> ProfileView:
        with self.engine.begin() as db:
            return snapshot(db, actor.id)

    def edit(
        self, actor: Actor, version: int, preferences: dict[str, object], reports: dict[str, Report]
    ) -> ProfileView:
        with self.engine.begin() as db:
            pid = profile_id(db, actor.id)
            bump(db, actor.id, version)
            db.execute(
                text("UPDATE profiles SET preferences=cast(:prefs AS jsonb) WHERE id=:id"),
                dict(prefs=json.dumps(preferences), id=pid),
            )
            db.execute(text("DELETE FROM reported_skills WHERE profile_id=:id"), dict(id=pid))
            terms = taxonomy(db)
            seen = set()
            for name, state in reports.items():
                skill = terms.get(name.strip().casefold())
                if not skill or skill.id in seen:
                    raise ResumeError("unknown_or_duplicate_skill")
                seen.add(skill.id)
                if state != "unknown":
                    db.execute(
                        text("INSERT INTO reported_skills VALUES(:p,:s,:state)"),
                        dict(p=pid, s=skill.id, state=state),
                    )
            return snapshot(db, actor.id)

    def review(self, actor: Actor, version: int, changes: dict[UUID, Decision]) -> ProfileView:
        with self.engine.begin() as db:
            pid = profile_id(db, actor.id)
            bump(db, actor.id, version)
            for cid, decision in changes.items():
                updated = db.execute(
                    text("""UPDATE profile_claims c SET confirmed=:yes,rejected=:no
                    FROM uploads u WHERE c.id=:cid AND c.profile_id=:pid AND c.owner_id=:owner
                    AND c.excerpt IS NOT NULL AND u.id=c.upload_id AND u.owner_id=c.owner_id
                    AND u.retain_until>now()"""),
                    dict(
                        cid=cid,
                        pid=pid,
                        owner=actor.id,
                        yes=decision == "confirmed",
                        no=decision == "rejected",
                    ),
                )
                if updated.rowcount != 1:
                    raise ResumeError("claim_not_found", 404)
            return snapshot(db, actor.id)

    def upload(self, actor: Actor, key: str, media: str, data: bytes) -> Upload:
        pages = parse(data, media)
        checksum = sha256(data).hexdigest()
        args = dict(o=actor.id, k=digest(key))
        stored = None
        try:
            with self.engine.begin() as db:
                db.execute(text("SELECT id FROM users WHERE id=:o FOR NO KEY UPDATE"), args)
                previous = db.execute(
                    text("""SELECT * FROM uploads WHERE owner_id=:o AND idem=:k"""), args
                ).first()
                if previous:
                    if previous.checksum != checksum or previous.media_type != media:
                        raise ResumeError("idempotency_conflict", 409)
                    return lookup(db, actor.id, previous.id)
                stored = self.objects.put(actor.id, data)
                uid = uuid4()
                db.execute(
                    text("""INSERT INTO uploads(id,owner_id,object_key,media_type,checksum,
                    status,retain_until,idem,page_count,parser_version,parsed_hash)
                    VALUES(:id,:o,:obj,:media,:checksum,'parsed',now()+make_interval(days=>:days),
                    :k,:pages,:parser,:hash)"""),
                    dict(
                        **args,
                        id=uid,
                        obj=stored,
                        media=media,
                        checksum=checksum,
                        days=self.days,
                        pages=len(pages),
                        parser=PARSER,
                        hash=digest(pages),
                    ),
                )
                return lookup(db, actor.id, uid)
        except Exception:
            if stored is not None:
                self.objects.delete(actor.id, stored)
            raise

    def get(self, actor: Actor, uid: UUID) -> Upload:
        with self.engine.begin() as db:
            return lookup(db, actor.id, uid)

    def enqueue(self, actor: Actor, uid: UUID, key: str, mode: Mode, consent: bool) -> Job:
        if (mode == "llm") != consent:
            raise ResumeError("explicit_provider_consent_required", 403)
        with self.engine.begin() as db:
            lookup(db, actor.id, uid)
            params = dict(
                o=actor.id, id=uid, k=key, h=digest([str(uid), mode, consent]), m=mode, c=consent
            )
            row = db.execute(
                text("""INSERT INTO jobs(owner_id,kind,idem,body_hash,upload_id,
                extractor,consent_at) VALUES(:o,'extract',:k,:h,:id,:m,CASE WHEN :c THEN now() END)
                ON CONFLICT DO NOTHING RETURNING *"""),
                params,
            ).first()
            if row:
                db.execute(
                    text(
                        "INSERT INTO audit_events(actor_id,event,target_id) VALUES(:o,'enqueue',:j)"
                    ),
                    dict(o=actor.id, j=row.id),
                )
            else:
                row = db.execute(
                    text("""SELECT * FROM jobs WHERE owner_id=:o AND upload_id=:id
                    AND idem=:k AND body_hash=:h"""),
                    params,
                ).first()
                if not row:
                    raise ResumeError("idempotency_or_extraction_conflict", 409)
            return job(row)

    def claims(self, actor: Actor, uid: UUID, offset: int = 0, limit: int = 20) -> list[Review]:
        with self.engine.begin() as db:
            lookup(db, actor.id, uid)
            rows = db.execute(
                text("""SELECT * FROM profile_claims WHERE owner_id=:o
                AND upload_id=:id AND excerpt IS NOT NULL ORDER BY page,start_offset,id
                LIMIT :limit OFFSET :offset"""),
                dict(o=actor.id, id=uid, limit=limit, offset=offset),
            )
            return [
                Review(
                    r.id,
                    uid,
                    Suggestion(
                        Evidence(r.page, r.start_offset, r.end_offset, r.excerpt),
                        Skill(r.skill_id, r.normalized_value, r.taxonomy_version)
                        if r.skill_id
                        else None,
                        r.extractor_version,
                        r.kind,
                    ),
                    "confirmed" if r.confirmed else "rejected" if r.rejected else "pending",
                )
                for r in rows
            ]

    def delete(self, actor: Actor, uid: UUID) -> bool:
        with self.engine.begin() as db:
            key = purge(db, actor.id, uid)
        return remove_object(self.engine, self.objects, key)

    def clear(self, actor: Actor, version: int) -> bool:
        with self.engine.begin() as db:
            params = dict(o=actor.id)
            db.execute(text("SELECT id FROM users WHERE id=:o FOR NO KEY UPDATE"), params)
            uploads = db.execute(
                text("""SELECT id FROM uploads WHERE owner_id=:o
                ORDER BY retain_until FOR UPDATE"""),
                params,
            ).all()
            pid = profile_id(db, actor.id)
            bump(db, actor.id, version)
            keys = [purge(db, actor.id, row.id, clearing=True) for row in uploads]
            db.execute(text("DELETE FROM profile_claims WHERE owner_id=:o"), params)
            db.execute(text("DELETE FROM reported_skills WHERE profile_id=:p"), dict(p=pid))
            # Keep only an empty version marker so stale edits cannot restore cleared data.
            db.execute(text("UPDATE profiles SET preferences='{}' WHERE id=:p"), dict(p=pid))
        return all([remove_object(self.engine, self.objects, key) for key in keys])


def purge(db: Connection, owner: UUID, uid: UUID, *, clearing: bool = False) -> UUID:
    args = dict(o=owner, id=uid)
    key = db.scalar(
        text("SELECT object_key FROM uploads WHERE owner_id=:o AND id=:id FOR UPDATE"), args
    )
    if not isinstance(key, UUID):
        raise ResumeError("upload_not_found", 404)
    db.execute(text("SELECT id FROM profiles WHERE owner_id=:o FOR UPDATE"), args)
    flags: list[bool] = list(
        db.execute(
            text("""DELETE FROM profile_claims WHERE owner_id=:o AND upload_id=:id
        RETURNING confirmed"""),
            args,
        )
        .scalars()
        .all()
    )
    if any(flags) and not clearing:
        bump(db, owner)
    db.execute(
        text("INSERT INTO pending_object_deletes(object_key,owner_id) VALUES(:k,:o)"),
        dict(k=key, o=owner),
    )
    db.execute(text("DELETE FROM uploads WHERE owner_id=:o AND id=:id"), args)
    return key


def remove_object(engine: Engine, objects: PrivateObjects, key: UUID) -> bool:
    with engine.begin() as db:
        owner = db.scalar(
            text("SELECT owner_id FROM pending_object_deletes WHERE object_key=:k FOR UPDATE"),
            dict(k=key),
        )
        if owner:
            try:
                objects.delete(owner, key)
            except OSError:
                return False
            db.execute(text("DELETE FROM pending_object_deletes WHERE object_key=:k"), dict(k=key))
        return True


def sweep(engine: Engine, objects: PrivateObjects) -> None:
    with engine.begin() as db:
        for table in ("chat_sessions", "essays"):
            db.execute(
                text(f"""DELETE FROM {table} WHERE id IN (SELECT id FROM {table}
                WHERE retain_until<=now() ORDER BY retain_until
                LIMIT 100 FOR UPDATE SKIP LOCKED)""")
            )
        db.execute(text("DELETE FROM sessions WHERE expires<=now()"))
        db.execute(text("DELETE FROM login_flows WHERE expires<=now()"))
        db.execute(text("DELETE FROM chat_limits WHERE expires<=now()"))
        db.execute(text("DELETE FROM essay_requests WHERE requested_at<now()-interval '1 minute'"))
        db.execute(text("DELETE FROM provider_usage WHERE day<(now() AT TIME ZONE 'UTC')::date"))
        db.execute(
            text("""DELETE FROM deletion_receipts d WHERE created_at<now()-interval '7 days'
            AND NOT EXISTS(SELECT 1 FROM pending_object_deletes WHERE receipt_id=d.id)""")
        )
        expired = db.execute(
            text("""SELECT owner_id,id FROM uploads WHERE retain_until<=now()
            ORDER BY retain_until LIMIT 10 FOR UPDATE SKIP LOCKED""")
        ).all()
        for row in expired:
            purge(db, row.owner_id, row.id)
        pending: list[UUID] = list(
            db.execute(
                text("SELECT object_key FROM pending_object_deletes ORDER BY queued_at LIMIT 20")
            )
            .scalars()
            .all()
        )
    for key in pending:
        remove_object(engine, objects, key)
