"""Student workspace reads, role decisions and account erasure."""

from dataclasses import asdict, dataclass
from datetime import datetime
from secrets import token_urlsafe
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import Connection, Engine, text

from careerlens.application.ports.core import PrivateObjects
from careerlens.corpus import fingerprint
from careerlens.domain.core import Actor
from careerlens.domain.ranking import Gap, RoleCard, gap
from careerlens.domain.resume import ResumeError

from .catalog import VISIBLE, catalog
from .recommendations import role
from .workspace import digest, remove_object, snapshot


@dataclass(frozen=True)
class ResultLink:
    id: UUID
    profile_version: int
    model_version: str
    href: str


@dataclass(frozen=True)
class Activity:
    role_id: str
    title: str
    synthetic: bool
    source_version: str
    created_at: datetime
    gap: Gap
    recommendation: ResultLink | None


@dataclass(frozen=True)
class Dashboard:
    profile_version: int
    profile_ready: bool
    confirmed_skills: int
    reported_skills: int
    saved_count: int
    dismissed_count: int
    feedback_count: int
    recommendations: list[Activity]
    saved: list[Activity]


@dataclass(frozen=True)
class Receipt:
    job_id: UUID
    status: Literal["queued", "succeeded"]
    token: str | None = None


def link(
    db: Connection, owner: UUID, card: RoleCard, key: UUID | None, version: int, skills: list[str]
) -> ResultLink | None:
    if key is None:
        return None
    row = db.execute(
        text("""SELECT model_id,explanation FROM recommendations
        WHERE owner_id=:o AND id=:id AND role_id=:r AND profile_version=:v"""),
        dict(o=owner, id=key, r=card.role_id, v=version),
    ).first()
    if (
        not row
        or row.explanation["profile"] != digest(skills)
        or row.explanation["card"]["role"] != asdict(card)
    ):
        return None
    return ResultLink(key, version, row.model_id, f"/api/v1/recommendations/{key}")


class Students:
    def __init__(self, engine: Engine, objects: PrivateObjects):
        self.engine = engine
        self.objects = objects

    def dashboard(self, owner: UUID, offset: int, limit: int) -> Dashboard:
        with self.engine.begin() as db:
            db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            profile = snapshot(db, owner)
            args = dict(o=owner, v=profile.version, offset=offset, limit=limit)
            counts = db.execute(
                text("""SELECT count(*) FILTER(WHERE state='saved') AS saved,
                count(*) FILTER(WHERE state='dismissed') AS dismissed,
                (SELECT count(*) FROM feedback WHERE owner_id=:o
                 AND consent_at IS NOT NULL) AS rated
                FROM saved_roles WHERE owner_id=:o"""),
                args,
            ).one()
            saved = db.execute(
                text("""SELECT role_id,recommendation_id,created_at FROM saved_roles
                WHERE owner_id=:o AND state='saved' ORDER BY created_at DESC,role_id
                LIMIT :limit OFFSET :offset"""),
                args,
            ).all()
            ranked = db.execute(
                text("""SELECT role_id,id AS recommendation_id,created_at
                FROM recommendations a WHERE owner_id=:o AND profile_version=:v AND created_at=
                (SELECT max(created_at) FROM recommendations
                 WHERE owner_id=:o AND profile_version=:v)
                AND NOT EXISTS(SELECT 1 FROM saved_roles b WHERE b.owner_id=:o
                AND b.role_id=a.role_id AND b.state='dismissed') ORDER BY rank,id
                LIMIT :limit OFFSET :offset"""),
                args,
            ).all()
            results: list[Activity] = []
            bookmarks: list[Activity] = []
            for rows, dest in ((saved, bookmarks), (ranked, results)):
                for row in rows:
                    cards = catalog(db, rid=row.role_id)
                    if not cards:
                        continue
                    card = cards[0]
                    ref = link(
                        db,
                        owner,
                        card,
                        row.recommendation_id,
                        profile.version,
                        profile.confirmed_skills,
                    )
                    if dest is results and not ref:
                        continue
                    dest.append(
                        Activity(
                            card.role_id,
                            card.title,
                            card.synthetic,
                            card.source_version,
                            row.created_at,
                            gap(profile, card),
                            ref,
                        )
                    )
            return Dashboard(
                profile.version,
                bool(
                    profile.confirmed_skills
                    or profile.reports
                    or profile.preferences.get("interests")
                ),
                len(profile.confirmed_skills),
                len(profile.reports),
                counts.saved,
                counts.dismissed,
                counts.rated,
                results,
                bookmarks,
            )

    def demo(self) -> dict[str, int | str | bool]:
        with self.engine.connect() as db:
            counts = db.execute(
                text("""SELECT count(DISTINCT c.id) AS companies,count(v.id) AS reviews
                FROM companies c JOIN source_documents s ON c.source_id=s.id
                LEFT JOIN reviews v ON v.company_id=c.id AND v.synthetic AND v.withdrawn_at IS NULL
                AND EXISTS(SELECT 1 FROM source_documents d WHERE d.id=v.source_id AND d.synthetic
                AND d.status='active' AND d.scope='public')
                WHERE c.synthetic AND s.synthetic AND s.scope='public' AND s.status='active' """)
            ).one()
            return dict(
                synthetic=True,
                label="Fictional catalog",
                companies=counts.companies,
                reviews=counts.reviews,
                roles=db.scalar(text("SELECT count(*)" + VISIBLE + " AND s.synthetic")),
            )

    def decide(self, owner: UUID, rid: str, state: str, key: UUID | None) -> None:
        with self.engine.begin() as db:
            if state == "remove":
                db.execute(
                    text("DELETE FROM saved_roles WHERE owner_id=:o AND role_id=:r"),
                    dict(o=owner, r=rid),
                )
                return
            args = self.reference(db, owner, rid, key)
            db.execute(
                text("""INSERT INTO saved_roles(owner_id,role_id,state,source_version,
                recommendation_id,profile_version,model_version)
                VALUES(:o,:r,:state,:source,:key,:v,:model)
                ON CONFLICT(owner_id,role_id) DO UPDATE SET state=excluded.state,
                source_version=excluded.source_version,recommendation_id=excluded.recommendation_id,
                profile_version=excluded.profile_version,model_version=excluded.model_version,
                created_at=CASE WHEN saved_roles.state=excluded.state THEN saved_roles.created_at
                ELSE now() END"""),
                dict(**args, state=state),
            )

    @staticmethod
    def reference(db: Connection, owner: UUID, rid: str, key: UUID | None) -> dict[str, object]:
        card = role(db, rid)
        profile = snapshot(db, owner)
        ref = link(db, owner, card, key, profile.version, profile.confirmed_skills)
        if key and not ref:
            raise ResumeError("recommendation_not_found", 404)
        return dict(
            o=owner,
            r=rid,
            source=card.source_version,
            key=key,
            v=profile.version,
            model=ref.model_version if ref else None,
        )

    def feedback(
        self, owner: UUID, rid: str, key: UUID | None, rating: int, comment: str | None, idem: str
    ) -> UUID:
        with self.engine.begin() as db:
            args = self.reference(db, owner, rid, key)
            fid = db.scalar(
                text("""INSERT INTO feedback(id,owner_id,role_id,rating,comment,consent_at,
                recommendation_id,profile_version,model_version,source_version,idem,digest)
                VALUES(gen_random_uuid(),:o,:r,:rating,:comment,now(),:key,:v,:model,:source,:idem,:d)
                ON CONFLICT(owner_id,idem) DO UPDATE SET idem=excluded.idem
                WHERE feedback.digest=excluded.digest RETURNING id"""),
                dict(
                    **args,
                    rating=rating,
                    comment=comment,
                    idem=idem,
                    d=fingerprint([rid, str(key), rating, comment]),
                ),
            )
            if not isinstance(fid, UUID):
                raise ResumeError("key_conflict", 409)
            return fid

    def erase(self, actor: Actor) -> Receipt:
        owner = actor.id
        receipt, token = uuid4(), token_urlsafe(32)
        args = dict(o=owner, id=receipt, h=fingerprint(token))
        with self.engine.begin() as db:
            if not db.scalar(text("SELECT id FROM users WHERE id=:o AND active FOR UPDATE"), args):
                raise ResumeError("session_expired", 401)
            db.execute(text("INSERT INTO deletion_receipts(id,token_hash) VALUES(:id,:h)"), args)
            db.execute(
                text("""INSERT INTO pending_object_deletes(object_key,owner_id)
                SELECT object_key,owner_id FROM uploads WHERE owner_id=:o FOR UPDATE
                ON CONFLICT DO NOTHING"""),
                args,
            )
            keys = list(
                db.scalars(
                    text("""UPDATE pending_object_deletes SET receipt_id=:id
                WHERE owner_id=:o RETURNING object_key"""),
                    args,
                )
            )
            for table in (
                "sessions",
                "chat_sessions",
                "essays",
                "profile_claims",
                "jobs",
                "uploads",
                "recommendations",
                "profiles",
                "saved_roles",
                "feedback",
            ):
                db.execute(text(f"DELETE FROM {table} WHERE owner_id=:o"), args)
            db.execute(
                text("DELETE FROM chat_limits WHERE bucket=:bucket"),
                dict(bucket=fingerprint("student:" + str(owner))),
            )
            db.execute(
                text("DELETE FROM provider_usage WHERE bucket=:bucket"),
                dict(bucket=fingerprint(str(owner))),
            )
            db.execute(text("UPDATE corpus_events SET actor_id=NULL WHERE actor_id=:o"), args)
            db.execute(text("DELETE FROM audit_events WHERE actor_id=:o"), args)
            db.execute(text("DELETE FROM users WHERE id=:o"), args)
            db.execute(text("INSERT INTO audit_events(event) VALUES('account_deleted')"))
        complete = all([remove_object(self.engine, self.objects, k) for k in keys])
        return Receipt(receipt, "succeeded" if complete else "queued", token)

    def receipt(self, key: UUID, token: str) -> Receipt:
        with self.engine.connect() as db:
            pending = db.scalar(
                text("""SELECT EXISTS(SELECT 1 FROM pending_object_deletes
                WHERE receipt_id=:id) FROM deletion_receipts WHERE id=:id AND token_hash=:h"""),
                dict(id=key, h=fingerprint(token)),
            )
            if pending is None:
                raise ResumeError("receipt_not_found", 404)
            return Receipt(key, "queued" if pending else "succeeded")
