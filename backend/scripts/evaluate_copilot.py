"""Validation only: pinned judgments, real hybrid retrieval, deterministic generation."""

import json
from hashlib import sha256
from pathlib import Path
from statistics import mean

from sqlalchemy import text

from careerlens.adapters.outbound.copilot import SqlCopilot
from careerlens.adapters.outbound.database import engine_for
from careerlens.adapters.outbound.ingestion import CONFIG, approved
from careerlens.adapters.outbound.minilm import local_encoder
from careerlens.adapters.outbound.retrieval import retrieve
from careerlens.config import Settings
from careerlens.corpus import VERSION, generate

LABELS = "1c4a55bb54b5d68a635d3a98f34ca9844a82b4f6307149ceaf8c13cc7850620a"


def main():
    raw = (Path("data") / VERSION / "val.labels.jsonl").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LABELS:
        raise ValueError("Validation manifest changed")
    labels = {r["id"]: r["source"] for r in map(json.loads, raw.splitlines()) if "source" in r}
    settings = Settings(chat_provider="mock", chat_cross_encoder_sha256="")
    engine = engine_for(settings.database_url)
    service = SqlCopilot(engine, settings)
    cases = []
    with engine.begin() as db:
        db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        config = db.scalar(
            text("SELECT config FROM corpus_events e JOIN corpus_state p ON e.id=p.publication")
        )
        if config != CONFIG:
            raise ValueError("Run ingestion with the pinned encoder first")
        for q in generate():
            if q.kind != "question" or q.split != "val":
                continue
            source = labels[q.id]
            record = approved()[source] if source else None
            trace = {"lexical": [], "vector": []}
            trace["hybrid"] = [
                c.document_id for c in retrieve(db, q.body, local_encoder(), trace=trace)
            ]
            result = service.final(db, service.respond(q.body, False, db))
            card = result.citations[0] if result.citations else None
            exact = bool(
                record
                and card
                and card.document_id == source
                and card.version == record.version
                and (card.start, card.end) == (0, len(record.body))
                and record.body == card.quote == result.answer
            )
            cases.append(
                dict(
                    id=q.id,
                    question=q.body,
                    group="answerable" if source else "unanswerable",
                    relevant=source,
                    evidence=[0, len(record.body)] if record else None,
                    retrieved=trace,
                    status=result.status,
                    reason=result.reason,
                    answer=result.answer,
                    citation=card.document_id if card else None,
                    exact_support=exact if card else None,
                )
            )
    positive = [r for r in cases if r["relevant"]]
    negative = [r for r in cases if not r["relevant"]]
    answered = [r for r in cases if r["status"] == "answered"]
    metrics = {}
    for name in ("lexical", "vector", "hybrid"):
        ranks = [
            next((1 / i for i, s in enumerate(r["retrieved"][name], 1) if s == r["relevant"]), 0)
            for r in positive
        ]
        metrics[name] = dict(recall_at_5=mean(rank > 0 for rank in ranks), mrr_at_5=mean(ranks))
    report = dict(
        split="val",
        validation_sha256=LABELS,
        corpus=VERSION,
        config=CONFIG,
        generator="mock:extractive-v1",
        live=False,
        human_semantic_support=None,
        answerable=len(positive),
        unanswerable=len(negative),
        answered=len(answered),
        retrieval=metrics,
        abstention_recall=mean(r["status"] == "abstained" for r in negative),
        exact_groundedness=mean(r["exact_support"] for r in answered) if answered else None,
        cases=cases,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
