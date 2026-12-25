"""The only import source is the checksum-pinned fictional catalog."""

import json
import re
from dataclasses import asdict
from functools import lru_cache
from hashlib import sha256
from uuid import UUID

from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import OperationalError

from careerlens.application.ports.ranking import Encoder
from careerlens.corpus import ATTRIBUTION, LICENSE, VERSION, Record, encoded, fingerprint, generate
from careerlens.domain.core import Actor, Failure, Job, ReplayConflict
from careerlens.domain.ranking import EMBEDDING
from careerlens.seed import seed

from .minilm import FILES, REVISION, MiniLM, local_encoder, validate
from .queue import JobRepository, job

SNAPSHOT = "ef90bf5dfd7e75b8688ed2d13d1662a57af2b6840828680b1bfb028fe502ef4d"
CONFIG = dict(
    snapshot=SNAPSHOT,
    encoder=EMBEDDING,
    revision=REVISION,
    files=FILES,
    dimensions=384,
    pooling="masked-mean-l2",
    chunker="clean-480-v1",
)


def chunks(body: str) -> list[tuple[int, str]]:
    # Preserve Unicode offsets. Never splice together non-contiguous evidence.
    clean = re.sub(r"\S+@\S+|\+?\d[\d ()-]{7,}\d", lambda m: " " * len(m[0]), body)
    clean = re.sub(r"[\x00-\x1f]", " ", clean)
    if re.search(r"[<>]|://|www\.|\[.+\]\(|ignore .*instructions|system prompt", clean, re.I):
        raise ValueError("unsafe source")
    parts = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + 480)
        if end < len(clean):
            boundary = clean.rfind(" ", start + 1, end)
            if boundary > start:
                end = boundary
        segment = clean[start:end]
        if segment.strip():
            parts.append((start + len(segment) - len(segment.lstrip()), segment.strip()))
        start = end
    return parts


@lru_cache(maxsize=1)
def approved() -> dict[str, Record]:
    rows = generate()
    if sha256(b"".join(encoded(asdict(r)) + b"\n" for r in rows)).hexdigest() != SNAPSHOT:
        raise ValueError("unapproved snapshot")
    return {r.id: r for r in rows if r.kind in ("role", "guide", "review") and not r.reason()}


def title(r: Record) -> str:
    return r.title or (f"{r.family} guide" if r.kind == "guide" else f"{r.company} review")


def event(
    db: Connection,
    action: str,
    owner: UUID | None,
    count: int,
    job_id: UUID | None = None,
    source: str | None = None,
    fixture: bool = False,
) -> int:
    return int(
        db.execute(
            text("""INSERT INTO corpus_events
        (actor_id,job_id,action,config,source_id,source_version,chunk_count)
        VALUES(:actor,:job,:action,CAST(:config AS jsonb),:source,:version,:count) RETURNING id"""),
            dict(
                actor=owner,
                job=job_id,
                action=action,
                config=json.dumps({**CONFIG, "fixture": True} if fixture else CONFIG),
                source=source,
                version=VERSION,
                count=count,
            ),
        ).scalar_one()
    )


def publish(
    db: Connection,
    encoder: Encoder,
    action: str = "import",
    owner: UUID | None = None,
    job_id: UUID | None = None,
) -> int:
    documents = approved()
    if encoder.version != EMBEDDING or action not in ("import", "reindex"):
        raise ValueError("invalid configuration")
    db.execute(text("SELECT epoch FROM corpus_state FOR UPDATE"))
    if action == "import":
        seed(db, generate())
    active = set(
        db.scalars(
            text("""SELECT s.id FROM source_documents s
        LEFT JOIN reviews v ON v.source_id=s.id LEFT JOIN roles r ON r.source_id=s.id
        WHERE s.status='active' AND s.scope='public' AND s.synthetic AND s.version=:version
        AND s.uri='synthetic://'||s.id AND s.license=:license AND s.attribution=:attribution
        AND v.withdrawn_at IS NULL AND (r.id IS NULL OR r.status='active')"""),
            dict(version=VERSION, license=LICENSE, attribution=ATTRIBUTION),
        )
    )
    batch = []
    seen = set()
    for sid, r in documents.items():
        if sid not in active:
            continue
        for ordinal, (start, body) in enumerate(chunks(r.body)):
            key = " ".join(body.casefold().split())
            if key in seen:
                continue
            seen.add(key)
            batch.append(
                dict(
                    sid=sid,
                    ordinal=ordinal,
                    start=start,
                    end=start + len(body),
                    body=body,
                    digest=fingerprint(body),
                    title=title(r),
                    category=r.kind,
                    version=r.version,
                    day=r.day,
                    lineage=r.lineage,
                    seed=r.seed,
                    source_hash=fingerprint(r.body),
                    model=encoder.version,
                )
            )
    if not batch:
        raise ValueError("empty publication")
    publication = event(
        db, action, owner, len(batch), job_id, fixture=not isinstance(encoder, MiniLM)
    )
    for offset in range(0, len(batch), 32):
        part = batch[offset : offset + 32]
        vectors = encoder.encode([str(item["body"]) for item in part])
        for item, vector in zip(part, vectors, strict=True):
            validate(vector, encoder.version)
            item.update(vector=json.dumps(vector), publication=publication)
        db.execute(
            text("""INSERT INTO document_chunks(source_id,version,ordinal,body,start_offset,
            end_offset,embedding,embedding_version,publication,title,category,chunk_hash)
            SELECT :sid,:version,:ordinal,:body,:start,:end,CAST(:vector AS vector),:model,
            :publication,:title,:category,:digest FROM source_documents
            WHERE id=:sid AND content_hash=:source_hash AND effective_date=CAST(:day AS date)
            AND lineage=:lineage AND seed=:seed
            ON CONFLICT(source_id,ordinal) DO UPDATE SET embedding=excluded.embedding,
            embedding_version=excluded.embedding_version,publication=excluded.publication,
            title=excluded.title,category=excluded.category,chunk_hash=excluded.chunk_hash
            WHERE document_chunks.body=excluded.body AND document_chunks.version=excluded.version
            AND document_chunks.start_offset=excluded.start_offset"""),
            part,
        )
    if db.scalar(
        text("SELECT count(*) FROM document_chunks WHERE publication=:p"), dict(p=publication)
    ) != len(batch):
        raise ValueError("source drift")
    db.execute(text("UPDATE corpus_state SET publication=:p,epoch=epoch+1"), dict(p=publication))
    return len(batch)


def withdraw(db: Connection, actor: Actor, sid: str) -> bool:
    if not actor.manages_corpus() or sid not in approved():
        return False
    db.execute(text("SELECT epoch FROM corpus_state FOR UPDATE"))
    if not db.scalar(
        text("""UPDATE source_documents SET status='withdrawn'
        WHERE id=:sid AND version=:v AND synthetic AND status='active' RETURNING id"""),
        dict(sid=sid, v=VERSION),
    ):
        return False
    db.execute(
        text("""UPDATE review_insights SET stale=true WHERE company_id IN
        (SELECT company_id FROM reviews WHERE source_id=:sid)"""),
        dict(sid=sid),
    )
    db.execute(text("UPDATE reviews SET withdrawn_at=now() WHERE source_id=:sid"), dict(sid=sid))
    db.execute(text("UPDATE corpus_state SET epoch=epoch+1"))
    event(db, "withdraw", actor.id, 0, source=sid)
    return True


def enqueue(db: Connection, actor: Actor, key: str, action: str) -> Job:
    if not actor.manages_corpus() or action not in ("import", "reindex"):
        raise PermissionError
    params = dict(
        owner=actor.id,
        key=key,
        digest=fingerprint([action, CONFIG]),
        payload=json.dumps(dict(action=action, snapshot=SNAPSHOT)),
    )
    row = db.execute(
        text("""INSERT INTO jobs(owner_id,kind,idem,body_hash,job_payload)
        VALUES(:owner,'ingest',:key,:digest,CAST(:payload AS jsonb))
        ON CONFLICT(owner_id,idem) DO UPDATE SET idem=excluded.idem
        WHERE jobs.kind='ingest' AND jobs.body_hash=excluded.body_hash RETURNING *"""),
        params,
    ).first()
    if not row:
        raise ReplayConflict
    return job(row)


def run_ingest(engine: Engine, encoder: Encoder | None = None) -> bool:
    with engine.begin() as db:
        lease = JobRepository(db).claim("ingest")
    if not lease:
        return False
    try:
        with engine.begin() as db:
            task = db.execute(
                text("""SELECT j.* FROM jobs j JOIN users u ON u.id=j.owner_id
                WHERE j.id=:id AND j.fence=:fence AND u.active AND u.role='admin'
                FOR SHARE OF u"""),
                vars(lease),
            ).one()
            action = task.job_payload["action"]
            if task.body_hash != fingerprint([action, CONFIG]):
                raise ValueError("configuration changed")
            if not JobRepository(db).heartbeat(lease):
                return False
            publish(db, encoder or local_encoder(), action, task.owner_id, lease.id)
            if not JobRepository(db).finish(lease):
                raise ValueError("expired")
        return True
    except OperationalError, OSError:
        reason = Failure.TEMPORARY
    except Exception:
        reason = Failure.SOURCE
    with engine.begin() as db:
        return JobRepository(db).finish(lease, reason)
