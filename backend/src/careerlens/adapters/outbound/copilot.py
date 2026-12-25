from collections.abc import Callable
from contextlib import nullcontext
from functools import partial
from uuid import UUID, uuid4

import httpx
from sqlalchemy import Connection, Engine, RowMapping, text
from sqlalchemy.exc import SQLAlchemyError

from careerlens.application.ports.copilot import Answer, CopilotError, Generator, Turn
from careerlens.application.ports.ranking import Encoder
from careerlens.application.use_cases.copilot import supports, verified
from careerlens.config import Settings
from careerlens.corpus import fingerprint
from careerlens.domain.core import Actor, Job, ReplayConflict

from . import ingestion
from .budgets import reserve
from .chat_llm import MockGenerator, OpenAIGenerator
from .cross_encoder import score
from .minilm import local_encoder
from .retrieval import resolve, retrieve


def owned(db: Connection, owner: UUID, sid: UUID) -> None:
    if not db.scalar(
        text("""SELECT id FROM chat_sessions WHERE id=:sid AND owner_id=:owner
        AND retain_until>now() FOR UPDATE"""),
        dict(owner=owner, sid=sid),
    ):
        raise CopilotError(404, "session_unavailable")


def rate(db: Connection, bucket: str) -> None:
    db.execute(text("DELETE FROM chat_limits WHERE expires<=clock_timestamp()"))
    hits = db.scalar(
        text("""INSERT INTO chat_limits VALUES(:bucket,now()+interval '1 minute',1)
        ON CONFLICT(bucket) DO UPDATE SET hits=chat_limits.hits+1 RETURNING hits"""),
        dict(bucket=fingerprint(bucket)),
    )
    if hits and hits > 10:
        raise CopilotError(429, "chat_rate_limit")


def replay(db: Connection, row: RowMapping) -> Turn:
    result = Answer(row["outcome"], row["reason"], row["model"])
    if result.status == "answered":
        ref = db.execute(
            text("""SELECT * FROM citations WHERE owner_id=:o AND message_id=:m"""),
            dict(o=row["owner_id"], m=row["id"]),
        ).first()
        card = resolve(db, ref.chunk_id) if ref else None
        if (
            ref
            and card
            and card.version == ref.source_version
            and (card.start, card.end) == (ref.start_offset, ref.end_offset)
            and fingerprint(card.quote) == ref.chunk_hash
            and supports(row["body"], card)
        ):
            result = Answer("answered", "verified", result.model, card.quote, (card,))
        else:
            result = Answer("abstained", "source_unavailable", result.model)
    return Turn(row["id"], row["body"], result)


class SqlCopilot:
    def __init__(
        self, engine: Engine, settings: Settings, encoder: Callable[[], Encoder] | None = None
    ):
        self.engine = engine
        self.settings = settings
        self.encoder = encoder or (lambda: local_encoder())
        digest = settings.chat_cross_encoder_sha256
        self.rerank = partial(score, digest) if digest else None
        self.provider: Generator | None = None
        if settings.chat_provider == "mock":
            self.provider = MockGenerator()
        elif settings.chat_provider == "openai":
            self.provider = OpenAIGenerator(
                settings.chat_model, settings.chat_openai_key.get_secret_value()
            )

    def respond(
        self,
        question: str,
        consent: bool,
        connection: Connection | None = None,
        principal: str = "demo",
    ) -> Answer:
        model = self.provider.model if self.provider else "disabled"
        try:
            with nullcontext(connection) if connection is not None else self.engine.connect() as db:
                with db.begin_nested():
                    cards = [
                        c
                        for c in retrieve(db, question, self.encoder(), rerank=self.rerank)
                        if supports(question, c)
                    ]
        except Exception:
            return Answer("unavailable", "retrieval_unavailable", model)
        if not cards:
            return Answer("abstained", "insufficient_evidence", model)
        if not self.provider:
            return Answer("unavailable", "provider_disabled", model)
        if isinstance(self.provider, OpenAIGenerator) and not consent:
            return Answer("unavailable", "consent_required", model)
        try:
            if isinstance(self.provider, OpenAIGenerator) and not reserve(
                self.engine, self.settings, principal
            ):
                return Answer("unavailable", "budget", model)
            selection = self.provider.generate(question, cards)
        except TimeoutError, httpx.TimeoutException:
            return Answer("unavailable", "provider_timeout", model)
        except ConnectionError as exc:
            reason = (
                str(exc)
                if str(exc) in ("quota", "provider_disabled", "budget")
                else "provider_error"
            )
            return Answer("unavailable", reason, model)
        except Exception:
            return Answer("unavailable", "provider_error", model)
        match = verified(question, cards, selection)
        if not match:
            return Answer("abstained", "unsupported_output", model)
        return Answer("answered", "verified", model, match.quote, (match,))

    @staticmethod
    def final(db: Connection, result: Answer) -> Answer:
        if result.citations:
            cited = result.citations[0]
            if resolve(db, cited.chunk_id) != cited:
                return Answer("abstained", "source_unavailable", result.model)
        return result

    def demo(self, question: str, address: str, consent: bool = False) -> Answer:
        try:
            with self.engine.begin() as db:
                rate(db, "demo:" + address)
            result = self.respond(question, consent, principal="demo:" + address)
            with self.engine.begin() as db:
                return self.final(db, result)
        except SQLAlchemyError:
            return Answer("unavailable", "retrieval_unavailable", "none")

    def create(self, owner: UUID) -> UUID:
        sid = uuid4()
        with self.engine.begin() as db:
            db.execute(
                text("INSERT INTO chat_sessions(id,owner_id) VALUES(:sid,:o)"),
                dict(sid=sid, o=owner),
            )
        return sid

    def sessions(self, owner: UUID, offset: int = 0, limit: int = 20) -> list[UUID]:
        with self.engine.connect() as db:
            return list(
                db.scalars(
                    text("""SELECT id FROM chat_sessions WHERE owner_id=:o
                AND retain_until>now() ORDER BY created_at DESC,id LIMIT :limit OFFSET :offset"""),
                    dict(o=owner, limit=limit, offset=offset),
                )
            )

    def history(self, owner: UUID, sid: UUID, offset: int = 0, limit: int = 20) -> list[Turn]:
        with self.engine.begin() as db:
            owned(db, owner, sid)
            rows = db.execute(
                text("""SELECT * FROM chat_messages WHERE owner_id=:o
                AND session_id=:s AND outcome IS NOT NULL ORDER BY created_at,id
                LIMIT :limit OFFSET :offset"""),
                dict(o=owner, s=sid, limit=limit, offset=offset),
            ).mappings()
            return [replay(db, row) for row in rows]

    def delete(self, owner: UUID, sid: UUID) -> None:
        with self.engine.begin() as db:
            owned(db, owner, sid)
            db.execute(
                text("DELETE FROM chat_sessions WHERE owner_id=:o AND id=:s"), dict(o=owner, s=sid)
            )

    def ask(self, owner: UUID, sid: UUID, question: str, key: str, consent: bool) -> Turn:
        params = dict(o=owner, s=sid, key=key, digest=fingerprint([question, consent]))
        with self.engine.begin() as db:
            owned(db, owner, sid)
            old = (
                db.execute(
                    text("""SELECT * FROM chat_messages WHERE session_id=:s
                AND owner_id=:o AND idem=:key"""),
                    params,
                )
                .mappings()
                .first()
            )
            if old:
                if old["digest"] != params["digest"]:
                    raise CopilotError(409, "key_conflict")
                return replay(db, old)
            rate(db, "student:" + str(owner))
            result = self.respond(question, consent, db, str(owner))
            try:
                with db.begin_nested():
                    result = self.final(db, result)
            except SQLAlchemyError:
                result = Answer("unavailable", "retrieval_unavailable", result.model)
            mid = uuid4()
            db.execute(
                text("""INSERT INTO chat_messages(id,session_id,owner_id,body,speaker,
                outcome,reason,model,idem,digest) VALUES(:m,:s,:o,:q,'student',:status,:reason,
                :model,:key,:digest)"""),
                dict(
                    **params,
                    m=mid,
                    q=question,
                    status=result.status,
                    reason=result.reason,
                    model=result.model,
                ),
            )
            for c in result.citations:
                db.execute(
                    text("""INSERT INTO citations(message_id,owner_id,chunk_id,start_offset,
                    end_offset,source_version,chunk_hash)
                    VALUES(:m,:o,:c,:start,:end,:v,:digest)"""),
                    dict(
                        m=mid,
                        o=owner,
                        c=c.chunk_id,
                        start=c.start,
                        end=c.end,
                        v=c.version,
                        digest=fingerprint(c.quote),
                    ),
                )
            return Turn(mid, question, result)

    def submit(self, actor: Actor, key: str, action: str) -> Job:
        if not actor.manages_corpus():
            raise CopilotError(403, "admin_required")
        try:
            with self.engine.begin() as db:
                return ingestion.enqueue(db, actor, key, action)
        except ReplayConflict:
            raise CopilotError(409, "key_conflict") from None

    def withdraw(self, actor: Actor, sid: str) -> None:
        if not actor.manages_corpus():
            raise CopilotError(403, "admin_required")
        with self.engine.begin() as db:
            if not ingestion.withdraw(db, actor, sid):
                raise CopilotError(404, "source_unavailable")

    def logs(
        self, actor: Actor, jobs: bool, offset: int = 0, limit: int = 20
    ) -> list[dict[str, object]]:
        if not actor.manages_corpus():
            raise CopilotError(403, "admin_required")
        query = (
            """SELECT id,kind,state,attempts,failure FROM jobs
            ORDER BY available_at DESC,id"""
            if jobs
            else """SELECT id,created_at,job_id,action,config,source_id,source_version,chunk_count
            FROM corpus_events ORDER BY id DESC"""
        )
        with self.engine.connect() as db:
            return [
                dict(r)
                for r in db.execute(
                    text(query + " LIMIT :limit OFFSET :offset"), dict(limit=limit, offset=offset)
                ).mappings()
            ]
