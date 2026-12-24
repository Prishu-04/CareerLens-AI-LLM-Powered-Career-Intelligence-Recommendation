"""Insert only approved synthetic public records; never load evaluation files."""

import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from sqlalchemy import Connection, text

from careerlens.adapters.outbound.database import engine_for
from careerlens.config import Settings
from careerlens.corpus import VERSION, Record, check, encoded, fingerprint, generate


def seed(db: Connection, rows: list[Record]) -> int:
    approved = {r.id: r for r in generate()}
    check(list(approved.values()))
    snapshot = b"".join(encoded(asdict(r)) + b"\n" for r in approved.values())
    manifest = json.loads((Path("data") / VERSION / "manifest.json").read_bytes())
    if sha256(snapshot).hexdigest() != manifest["hashes"]["records.jsonl"]:
        raise ValueError("Generator differs from frozen snapshot")
    skills = {r.body: r.id for r in approved.values() if r.kind == "skill"}
    inserted = 0
    for r in rows:
        if approved.get(r.id) != r:
            db.execute(
                text("""INSERT INTO quarantine VALUES(:hash,:reason,now())
                ON CONFLICT DO NOTHING"""),
                dict(hash=fingerprint(asdict(r)), reason=r.reason() or "unknown_hash"),
            )
            continue
        if r.kind not in ("skill", "role", "company", "review", "guide"):
            continue
        params = dict(**asdict(r), uri="synthetic://" + r.id, hash=fingerprint(r.body))
        new = db.execute(
            text("""INSERT INTO source_documents(id,uri,license,attribution,version,
            content_hash,synthetic,seed,lineage,effective_date,status) VALUES
            (:id,:uri,:license,:attribution,:version,:hash,true,:seed,:lineage,:day,'active')
            ON CONFLICT(id) DO NOTHING RETURNING id"""),
            params,
        ).first()
        if not new:
            if not db.execute(
                text("""SELECT 1 FROM source_documents WHERE id=:id
                AND version=:version AND content_hash=:hash AND synthetic AND uri=:uri
                AND license=:license AND attribution=:attribution"""),
                params,
            ).first():
                raise ValueError("Source version collision")
            continue
        inserted += 1
        db.execute(
            text("""INSERT INTO document_chunks
            (source_id,version,ordinal,body,start_offset,end_offset)
            VALUES(:id,:version,0,:body,0,char_length(:body))"""),
            params,
        )
        if r.kind == "skill":
            db.execute(text("INSERT INTO skills VALUES(:id,lower(:body),:id)"), params)
            db.execute(text("INSERT INTO skill_aliases VALUES(:title,:id)"), params)
        elif r.kind == "company":
            db.execute(text("INSERT INTO companies VALUES(:id,:body,:family,true,:id)"), params)
        elif r.kind == "role":
            db.execute(
                text("""INSERT INTO roles(id,company_id,title,family,description,source_id)
                VALUES(:id,:company,:title,:family,:body,:id)"""),
                params,
            )
            for i, skill in enumerate(r.skills):
                db.execute(
                    text("INSERT INTO role_skills VALUES(:id,:skill,:required,:weight,:evidence)"),
                    dict(
                        id=r.id,
                        skill=skills[skill],
                        required=i < 2,
                        weight=1 if i < 2 else 0.5,
                        evidence=skill,
                    ),
                )
        elif r.kind == "review":
            db.execute(
                text("""INSERT INTO reviews(id,company_id,source_id,reviewed_at,body,synthetic)
                VALUES(:id,:company,:id,:day,:body,true)"""),
                params,
            )
    return inserted


if __name__ == "__main__":
    settings = Settings()
    if settings.app_env == "production":
        raise SystemExit("Synthetic seed disabled in production")
    with engine_for(settings.database_url).begin() as db:
        count = seed(db, generate())
    print(f"{VERSION}: {count} public sources inserted")
