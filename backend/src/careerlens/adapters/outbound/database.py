from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import Connection, Engine, create_engine, make_url, text

from careerlens.application.ports.core import Jobs, Profiles, Sessions, UnitOfWork
from careerlens.domain.core import Actor, Claim, InvalidIdentity, LoginFlow, Profile, Role

from .queue import JobRepository


def engine_for(url: str) -> Engine:
    options: dict[str, object] = {"hide_parameters": True, "pool_pre_ping": True}
    if __import__("os").environ.get("VERCEL") == "1":
        options.update(pool_size=1, max_overflow=0, pool_timeout=5, pool_recycle=300)
    return create_engine(make_url(url).set(drivername="postgresql+psycopg"), **options)


class SessionRepository:
    def __init__(self, db: Connection):
        self.db = db

    def start(self, digest: str, flow: LoginFlow) -> None:
        self.db.execute(text("DELETE FROM login_flows WHERE expires<=now()"))
        self.db.execute(
            text("""INSERT INTO login_flows VALUES
            (:digest,:state,:nonce,:verifier,now()+interval '5 minutes')"""),
            dict(digest=digest, state=flow.state, nonce=flow.nonce, verifier=flow.verifier),
        )

    def consume(self, digest: str, state: str) -> LoginFlow | None:
        row = self.db.execute(
            text("""DELETE FROM login_flows WHERE token_hash=:digest
            AND state=:state AND expires>now() RETURNING state,nonce,verifier"""),
            dict(digest=digest, state=state),
        ).first()
        return LoginFlow(row.state, row.nonce, row.verifier) if row else None

    def issue(self, issuer: str, subject: str, digest: str, csrf: str) -> Actor:
        row = self.db.execute(
            text("""INSERT INTO users(issuer,subject,role) VALUES(:iss,:sub,:role)
            ON CONFLICT (issuer,subject) DO UPDATE SET subject=excluded.subject,
              role=CASE WHEN excluded.issuer='careerlens:password' THEN 'admin' ELSE users.role END
            WHERE users.active RETURNING id,role"""),
            dict(
                iss=issuer,
                sub=subject,
                role="admin" if issuer == "careerlens:password" else "student",
            ),
        ).first()
        if not row:
            raise InvalidIdentity
        self.db.execute(text("DELETE FROM sessions WHERE expires<=now()"))
        self.db.execute(
            text("""INSERT INTO sessions VALUES
            (:digest,:owner,:csrf,now()+interval '1 hour')"""),
            dict(digest=digest, owner=row.id, csrf=csrf),
        )
        self.db.execute(
            text("INSERT INTO audit_events(actor_id,event) VALUES(:id,'login')"), dict(id=row.id)
        )
        return Actor(row.id, Role(row.role))

    def resolve(self, digest: str, issuer: str) -> tuple[Actor, str] | None:
        row = self.db.execute(
            text("""SELECT id,role,csrf FROM sessions JOIN users ON owner_id=id
            WHERE token_hash=:digest AND issuer=:issuer AND expires>now() AND active"""),
            dict(digest=digest, issuer=issuer),
        ).first()
        return (Actor(row.id, Role(row.role)), row.csrf) if row else None

    def revoke(self, digest: str) -> None:
        self.db.execute(
            text("""WITH revoked AS (DELETE FROM sessions WHERE token_hash=:digest
            RETURNING owner_id) INSERT INTO audit_events(actor_id,event)
            SELECT owner_id,'logout' FROM revoked"""),
            dict(digest=digest),
        )


class ProfileRepository:
    def __init__(self, db: Connection):
        self.db = db

    def get(self, actor: Actor, profile_id: UUID) -> Profile | None:
        row = self.db.execute(
            text("""SELECT id,owner_id,version,preferences FROM profiles
            WHERE owner_id=:owner AND id=:id"""),
            dict(owner=actor.id, id=profile_id),
        ).first()
        return Profile(row.id, row.owner_id, row.version, row.preferences) if row else None

    def claims(self, actor: Actor, profile_id: UUID) -> list[Claim]:
        rows = self.db.execute(
            text("""SELECT * FROM profile_claims WHERE owner_id=:owner
            AND profile_id=:id ORDER BY id"""),
            dict(owner=actor.id, id=profile_id),
        )
        return [
            Claim(
                r.id,
                r.profile_id,
                r.kind,
                r.normalized_value,
                r.start_offset,
                r.end_offset,
                r.confirmed,
            )
            for r in rows
        ]


class SqlUnit:
    def __init__(self, db: Connection):
        self.db = db
        self.jobs: Jobs = JobRepository(db)
        self.sessions: Sessions = SessionRepository(db)
        self.profiles: Profiles = ProfileRepository(db)

    def corpus_count(self, actor: Actor) -> int:
        if not actor.manages_corpus():
            raise PermissionError
        self.db.execute(
            text("INSERT INTO audit_events(actor_id,event) VALUES(:id,'admin_read')"),
            dict(id=actor.id),
        )
        return int(self.db.execute(text("SELECT count(*) FROM source_documents")).scalar_one())


class Database:
    def __init__(self, engine: Engine):
        self.engine = engine

    @contextmanager
    def __call__(self) -> Iterator[UnitOfWork]:
        with self.engine.begin() as db:
            yield SqlUnit(db)
