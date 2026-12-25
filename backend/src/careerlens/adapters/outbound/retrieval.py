import json
from collections import defaultdict
from collections.abc import Callable
from functools import lru_cache
from uuid import UUID

from sqlalchemy import Connection, RowMapping, text

from careerlens.application.ports.copilot import Card
from careerlens.application.ports.ranking import Encoder
from careerlens.application.use_cases.copilot import TOP_K, terms
from careerlens.corpus import ATTRIBUTION, LICENSE, SEED, VERSION, fingerprint
from careerlens.domain.ranking import EMBEDDING

from .ingestion import approved, chunks, title
from .minilm import validate

# The same scope applies to both shortlists, final validation and history replay.
VISIBLE = """ FROM document_chunks c JOIN corpus_state p ON p.publication=c.publication
    JOIN source_documents s ON (s.id,s.version)=(c.source_id,c.version)
    WHERE s.status='active' AND s.scope='public' AND s.synthetic AND s.version=:version
    AND s.license=:license AND s.attribution=:attribution AND s.uri='synthetic://'||s.id
    AND s.seed=:seed
    AND c.embedding_version=:encoder AND c.embedding IS NOT NULL
    AND (c.category='guide' OR (c.category='review' AND EXISTS
        (SELECT 1 FROM reviews v WHERE v.source_id=s.id AND v.synthetic
        AND v.withdrawn_at IS NULL AND v.body=c.body)) OR (c.category='role' AND EXISTS
        (SELECT 1 FROM roles r WHERE r.source_id=s.id AND r.status='active'
        AND r.description=c.body AND r.title=c.title))) """
PARAMS = dict(
    version=VERSION, license=LICENSE, attribution=ATTRIBUTION, encoder=EMBEDDING, seed=SEED
)


@lru_cache(maxsize=1024)
def expected(epoch: int, sid: str, ordinal: int) -> tuple[str, str, int, str, str, str] | None:
    # Only immutable public metadata, never queries or conversations. Epoch invalidates on commit.
    r = approved().get(sid)
    if not r:
        return None
    parts = chunks(r.body)
    if not 0 <= ordinal < len(parts):
        return None
    start, body = parts[ordinal]
    return r.kind, title(r), start, body, r.day, fingerprint(r.body)


def card(row: RowMapping) -> Card | None:
    record = approved().get(row["source_id"])
    if not record or record.lineage != row["lineage"]:
        return None
    if expected(row["epoch"], row["source_id"], row["ordinal"]) != (
        row["category"],
        row["title"],
        row["start_offset"],
        row["body"],
        str(row["effective_date"]),
        row["content_hash"],
    ):
        return None
    if row["chunk_hash"] != fingerprint(row["body"]):
        return None
    return Card(
        row["id"],
        row["source_id"],
        row["version"],
        row["title"],
        row["effective_date"],
        row["start_offset"],
        row["end_offset"],
        row["body"],
        True,
    )


def resolve(db: Connection, cid: UUID) -> Card | None:
    db.execute(text("SET LOCAL statement_timeout='3s'"))
    db.execute(text("SELECT epoch FROM corpus_state FOR SHARE"))
    row = (
        db.execute(
            text(
                "SELECT c.*,s.effective_date,s.content_hash,s.lineage,p.epoch"
                + VISIBLE
                + " AND c.id=:cid FOR SHARE OF s,c,p"
            ),
            dict(**PARAMS, cid=cid),
        )
        .mappings()
        .first()
    )
    return card(row) if row else None


def retrieve(
    db: Connection,
    question: str,
    encoder: Encoder,
    *,
    rerank: Callable[[str, list[Card]], list[float]] | None = None,
    trace: dict[str, list[str]] | None = None,
) -> list[Card]:
    kind, words = terms(question)
    if not words or len(words) > 24:
        return []
    db.execute(text("SET LOCAL statement_timeout='3s'"))
    if not db.scalar(text("SELECT publication FROM corpus_state")):
        raise ValueError("no index")
    (vector,) = encoder.encode([question])
    validate(vector, encoder.version)
    params = dict(**PARAMS, kind=kind, query=" | ".join(sorted(words)), vector=json.dumps(vector))
    scope = VISIBLE + " AND (:kind='' OR c.category=:kind) "
    query = "to_tsquery('english',:query)"
    prefix = "SELECT c.*,s.effective_date,s.content_hash,s.lineage,p.epoch"
    lexical = (
        prefix + scope + f" AND c.search @@ {query} ORDER BY ts_rank_cd(c.search,{query}) DESC"
    )
    semantic = prefix + scope + " ORDER BY c.embedding <=> CAST(:vector AS vector)"
    scores: dict[UUID, float] = defaultdict(float)
    cards = {}
    for name, sql in (("lexical", lexical), ("vector", semantic)):
        shortlist = []
        rows = db.execute(text(sql + ",c.source_id,c.ordinal LIMIT 30"), params).mappings()
        for rank, row in enumerate(rows, 1):
            candidate = card(row)
            if candidate:
                shortlist.append(candidate.document_id)
                cards[candidate.chunk_id] = candidate
                scores[candidate.chunk_id] += 1 / (60 + rank)
        if trace is not None:
            trace[name] = shortlist[:TOP_K]
    order = sorted(scores, key=lambda k: (-scores[k], cards[k].document_id, cards[k].start))
    if rerank and order:
        ids = order[:10]
        values = rerank(question, [cards[k] for k in ids])
        order = [k for k, _ in sorted(zip(ids, values, strict=True), key=lambda pair: -pair[1])]
    return [cards[k] for k in order[:TOP_K]]
