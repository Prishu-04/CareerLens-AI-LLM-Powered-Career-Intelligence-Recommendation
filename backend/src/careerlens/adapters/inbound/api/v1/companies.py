from collections.abc import Callable, Sequence
from datetime import date
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Engine, text
from sqlalchemy.engine import RowMapping

from careerlens.company_analysis import analysis
from careerlens.domain.core import Actor

from .page import Limit, Offset


class Company(BaseModel):
    id: str
    name: str
    domain: str
    synthetic: bool
    review_count: int


class ReviewSource(BaseModel):
    id: str
    text: str
    date: str
    source: str
    license: str
    attribution: str
    source_version: str


class Insight(BaseModel):
    company_id: str
    synthetic: bool
    count: int
    distribution: dict[str, int]
    themes: list[dict[str, str | list[str]]]
    protocol: str
    starts: date | None = None
    ends: date | None = None
    reviews: list[ReviewSource]
    low_sample: bool
    source_scope: str


class Comparison(BaseModel):
    filters: dict[str, str | None]
    companies: list[Insight]


class Compare(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_ids: list[str] = Field(min_length=1, max_length=3)
    source: str = Field(default="", max_length=160)
    start: date | None = None
    end: date | None = None


def company_routes(
    engine: Engine,
    reader: Callable[..., Actor],
    mutation: Callable[..., Actor],
    production: bool = False,
) -> APIRouter:
    router = APIRouter(tags=["Company reviews"])
    Write = Annotated[Actor, Depends(mutation)]

    def query(
        company: str | None,
        source: str,
        start: date | None,
        end: date | None,
        offset: int,
        limit: int,
    ) -> Sequence[RowMapping]:
        if start and end and start > end:
            raise HTTPException(422, "start must not follow end")
        sql = """SELECT r.id,r.company_id,r.body,r.reviewed_at,r.source_id,s.uri,s.license,
          s.attribution,s.version FROM reviews r JOIN source_documents s ON s.id=r.source_id
          WHERE r.synthetic AND r.withdrawn_at IS NULL
          AND s.synthetic AND s.scope='public' AND s.status='active'
          AND EXISTS(SELECT 1 FROM companies c JOIN source_documents d ON d.id=c.source_id
            WHERE c.id=r.company_id AND c.synthetic AND d.synthetic AND d.status='active')
          AND (CAST(:company AS text) IS NULL OR r.company_id=CAST(:company AS text))
          AND (CAST(:start AS date) IS NULL OR r.reviewed_at>=CAST(:start AS date))
          AND (CAST(:end AS date) IS NULL OR r.reviewed_at<=CAST(:end AS date))
          AND (:source='' OR s.id=:source OR s.uri=:source)
          ORDER BY r.reviewed_at,r.id LIMIT :limit OFFSET :offset"""
        with engine.connect() as db:
            return (
                db.execute(
                    text(sql),
                    dict(
                        company=company,
                        source=source,
                        start=start,
                        end=end,
                        offset=offset,
                        limit=limit,
                    ),
                )
                .mappings()
                .all()
            )

    @router.get("/companies", response_model=list[Company])
    def catalog(
        q: str = Query(default="", max_length=100), offset: Offset = 0, limit: Limit = 20
    ) -> list[dict[str, object]]:
        with engine.connect() as db:
            return [
                dict(x)
                for x in db.execute(
                    text("""SELECT c.id,c.name,c.domain,c.synthetic,count(r.id) review_count
                FROM companies c JOIN source_documents d ON d.id=c.source_id
                LEFT JOIN reviews r ON r.company_id=c.id AND r.withdrawn_at IS NULL AND r.synthetic
                AND EXISTS(SELECT 1 FROM source_documents s WHERE s.id=r.source_id AND s.synthetic
                AND s.status='active' AND s.scope='public')
                WHERE c.synthetic AND d.synthetic AND d.status='active'
                AND (:q='' OR c.name ILIKE '%'||:q||'%')
                GROUP BY c.id ORDER BY c.name,c.id LIMIT :limit OFFSET :offset"""),
                    dict(q=q, offset=offset, limit=limit),
                ).mappings()
            ]

    @router.get("/companies/{company_id}", response_model=Insight)
    @router.get("/companies/{company_id}/insights", response_model=Insight)
    @router.get("/insights", response_model=Insight)
    def detail(
        company_id: str,
        source: str = "",
        start: date | None = None,
        end: date | None = None,
        offset: Offset = 0,
        limit: Limit = 20,
    ) -> dict[str, object]:
        rows = query(company_id, source, start, end, offset, limit)
        if not rows:
            with engine.connect() as db:
                exists = db.scalar(
                    text(
                        "SELECT 1 FROM companies c JOIN source_documents s ON s.id=c.source_id "
                        "WHERE c.id=:id AND c.synthetic AND s.synthetic AND s.status='active'"
                    ),
                    {"id": company_id},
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
            synthetic=True,
            company_id=company_id,
            reviews=items,
            low_sample=len(items) < 10,
            themes=[] if len(items) < 10 else result["themes"],
            source_scope=source or "all synthetic sources",
        )
        return result

    @router.get("/compare", response_model=Comparison)
    def compare(
        company_ids: Annotated[list[str], Query(min_length=1, max_length=3)],
        source: str = "",
        start: date | None = None,
        end: date | None = None,
    ) -> dict[str, object]:
        if len(set(company_ids)) != len(company_ids):
            raise HTTPException(422)
        return {
            "filters": {
                "source": source or "all synthetic sources",
                "start": str(start) if start else None,
                "end": str(end) if end else None,
            },
            "companies": [detail(cid, source, start, end) for cid in company_ids],
        }

    @router.post("/companies/compare", response_model=Comparison)
    def compare_body(body: Compare) -> dict[str, object]:
        return compare(body.company_ids, body.source, body.start, body.end)

    if production:
        return router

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
    def refresh(
        actor: Write,
        company_id: str,
        idempotency_key: Annotated[str, Header(pattern=r"^[a-zA-Z0-9._-]{1,100}$")],
    ) -> dict[str, str]:
        if not actor.manages_corpus():
            raise HTTPException(403)
        with engine.begin() as db:
            if not db.scalar(
                text("SELECT 1 FROM companies WHERE id=:id AND synthetic"), {"id": company_id}
            ):
                raise HTTPException(404)
            result = db.execute(
                text("""INSERT INTO jobs(owner_id,kind,idem,body_hash,company_id)
                VALUES(:owner,'company_analysis',:idem,repeat('0',64),:company)
                ON CONFLICT(owner_id,idem) DO UPDATE SET idem=excluded.idem
                WHERE jobs.kind='company_analysis' AND jobs.company_id=excluded.company_id
                RETURNING id,state"""),
                {
                    "owner": actor.id,
                    "idem": idempotency_key,
                    "company": company_id,
                },
            ).first()
            if not result:
                raise HTTPException(409)
            if result.state != "queued":
                return {"job_id": str(result.id), "state": result.state}
            db.execute(
                text("UPDATE review_insights SET stale=true WHERE company_id=:id"),
                {"id": company_id},
            )
        return {"job_id": str(result.id), "state": result.state}

    return router
