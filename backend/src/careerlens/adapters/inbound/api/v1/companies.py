from collections.abc import Callable, Sequence
from datetime import date
from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Engine, text
from sqlalchemy.engine import RowMapping

from careerlens.company_analysis import analysis
from careerlens.domain.core import Actor


def company_routes(
    engine: Engine, reader: Callable[..., Actor], mutation: Callable[..., Actor]
) -> APIRouter:
    router = APIRouter(tags=["Company reviews"])
    Read = Annotated[Actor, Depends(reader)]
    Write = Annotated[Actor, Depends(mutation)]

    def query(
        company: str | None, source: str, start: date | None, end: date | None
    ) -> Sequence[RowMapping]:
        if start and end and start > end:
            raise HTTPException(422, "start must not follow end")
        sql = """SELECT r.id,r.company_id,r.body,r.reviewed_at,r.source_id,s.uri,s.license,
          s.attribution,s.version FROM reviews r JOIN source_documents s ON s.id=r.source_id
          WHERE r.synthetic AND r.withdrawn_at IS NULL
          AND (CAST(:company AS text) IS NULL OR r.company_id=CAST(:company AS text))
          AND (CAST(:start AS date) IS NULL OR r.reviewed_at>=CAST(:start AS date))
          AND (CAST(:end AS date) IS NULL OR r.reviewed_at<=CAST(:end AS date))
          AND (:source='' OR s.id=:source OR s.uri=:source) ORDER BY r.reviewed_at,r.id"""
        with engine.connect() as db:
            return (
                db.execute(text(sql), dict(company=company, source=source, start=start, end=end))
                .mappings()
                .all()
            )

    @router.get("/companies")
    def catalog(actor: Read, q: str = Query(default="", max_length=100)) -> list[dict[str, object]]:
        with engine.connect() as db:
            return [
                dict(x)
                for x in db.execute(
                    text("""SELECT c.id,c.name,c.domain,count(r.id) review_count
                FROM companies c LEFT JOIN reviews r ON r.company_id=c.id AND r.withdrawn_at IS NULL
                WHERE c.synthetic AND (:q='' OR c.name ILIKE '%'||:q||'%')
                GROUP BY c.id ORDER BY c.name"""),
                    {"q": q},
                ).mappings()
            ]

    @router.get("/companies/{company_id}")
    def detail(
        actor: Read,
        company_id: str,
        source: str = "",
        start: date | None = None,
        end: date | None = None,
    ) -> dict[str, object]:
        rows = query(company_id, source, start, end)
        if not rows:
            with engine.connect() as db:
                exists = db.scalar(
                    text("SELECT 1 FROM companies WHERE id=:id AND synthetic"), {"id": company_id}
                )
            if not exists:
                raise HTTPException(404)
        typed_rows = [
            (str(x["id"]), company_id, str(x["body"]), cast(date, x["reviewed_at"])) for x in rows
        ]
        items = [
            dict(
                id=x["id"],
                text=x["body"],
                date=str(x["reviewed_at"]),
                source=x["uri"],
                license=x["license"],
                attribution=x["attribution"],
                source_version=x["version"],
            )
            for x in rows
        ]
        result = analysis(typed_rows)
        result.update(
            company_id=company_id,
            reviews=items,
            low_sample=len(items) < 10,
            themes=[] if len(items) < 10 else result["themes"],
            source_scope=source or "all synthetic sources",
        )
        return result

    @router.get("/insights")
    def insights(
        actor: Read,
        company_id: str,
        source: str = "",
        start: date | None = None,
        end: date | None = None,
    ) -> dict[str, object]:
        return detail(actor, company_id, source, start, end)

    @router.get("/compare")
    def compare(
        actor: Read,
        company_ids: Annotated[list[str], Query(min_length=2, max_length=3)],
        source: str = "",
        start: date | None = None,
        end: date | None = None,
    ) -> dict[str, object]:
        return {
            "filters": {"source": source or "all synthetic sources", "start": start, "end": end},
            "companies": [detail(actor, cid, source, start, end) for cid in company_ids],
        }

    @router.post("/admin/reviews/{review_id}/withdraw", status_code=204)
    def withdraw(actor: Write, review_id: str) -> None:
        if not actor.manages_corpus():
            raise HTTPException(403)
        with engine.begin() as db:
            db.execute(text("UPDATE corpus_state SET epoch=epoch+1"))
            row = db.execute(
                text(
                    "UPDATE reviews SET withdrawn_at=now() WHERE id=:id "
                    "AND withdrawn_at IS NULL RETURNING company_id"
                ),
                {"id": review_id},
            ).first()
            if not row:
                raise HTTPException(404)
            db.execute(
                text("UPDATE review_insights SET stale=true WHERE company_id=:id"),
                {"id": row.company_id},
            )

    @router.post("/admin/companies/{company_id}/refresh", status_code=202)
    def refresh(actor: Write, company_id: str) -> dict[str, str]:
        if not actor.manages_corpus():
            raise HTTPException(403)
        with engine.begin() as db:
            if not db.scalar(
                text("SELECT 1 FROM companies WHERE id=:id AND synthetic"), {"id": company_id}
            ):
                raise HTTPException(404)
            existing = db.scalar(
                text("""SELECT id FROM jobs WHERE owner_id=:owner AND idem=:idem"""),
                {"owner": actor.id, "idem": "company-analysis:" + company_id},
            )
            if existing:
                db.execute(
                    text("DELETE FROM jobs WHERE id=:id AND state<>'running'"), {"id": existing}
                )
            job_id = db.scalar(
                text("""INSERT INTO jobs(owner_id,kind,idem,body_hash,company_id)
                VALUES(:owner,'company_analysis',:idem,repeat('0',64),:company)
                ON CONFLICT(owner_id,idem) DO UPDATE SET idem=excluded.idem RETURNING id"""),
                {
                    "owner": actor.id,
                    "idem": "company-analysis:" + company_id,
                    "company": company_id,
                },
            )
            db.execute(
                text("UPDATE review_insights SET stale=true WHERE company_id=:id"),
                {"id": company_id},
            )
        return {"job_id": str(job_id), "state": "queued"}

    return router
