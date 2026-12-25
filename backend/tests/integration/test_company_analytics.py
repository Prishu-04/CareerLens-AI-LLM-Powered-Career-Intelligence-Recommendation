"""Company review routes against a disposable PostgreSQL database."""

import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text
from sqlalchemy.engine import Engine

from careerlens.adapters.inbound.api.v1.companies import company_routes
from careerlens.adapters.outbound.database import engine_for
from careerlens.corpus import generate
from careerlens.domain.core import Actor, Role
from careerlens.seed import seed

URL = os.getenv("DATABASE_URL", "")


@pytest.fixture(scope="module")
def engine() -> Engine:
    if not URL or not (make_url(URL).database or "").endswith("_test"):
        pytest.skip("Requires dedicated DATABASE_URL ending in _test")
    db = engine_for(URL)
    command.upgrade(Config("alembic.ini"), "head")
    with db.begin() as connection:
        seed(connection, generate())
    yield db
    db.dispose()


def client_for(engine: Engine, actor: Actor) -> TestClient:
    app = FastAPI()
    app.include_router(company_routes(engine, lambda: actor, lambda: actor), prefix="/api/v1")
    return TestClient(app)


def test_company_filters_low_sample_and_aligned_comparison(engine: Engine) -> None:
    with engine.connect() as db:
        companies = (
            db.execute(text("SELECT id FROM companies WHERE domain='Analytics' ORDER BY id"))
            .scalars()
            .all()
        )
        review = db.execute(
            text("""SELECT r.source_id,s.uri,r.reviewed_at FROM reviews r
            JOIN source_documents s ON s.id=r.source_id
            WHERE r.company_id=:company ORDER BY r.reviewed_at LIMIT 1"""),
            {"company": companies[0]},
        ).first()
    actor = Actor(uuid4(), Role.STUDENT)
    client = client_for(engine, actor)
    listing = client.get("/api/v1/companies").json()
    assert len(listing) >= 2
    detail = client.get(
        f"/api/v1/companies/{companies[0]}",
        params={"source": review.uri, "start": review.reviewed_at, "end": review.reviewed_at},
    )
    assert detail.status_code == 200
    assert detail.json()["count"] == 1
    assert detail.json()["low_sample"] is True
    assert detail.json()["themes"] == []
    assert detail.json()["reviews"][0]["source"] == review.uri
    comparison = client.get(
        "/api/v1/compare",
        params={
            "company_ids": companies[:2],
            "source": review.uri,
            "start": review.reviewed_at,
            "end": review.reviewed_at,
        },
    )
    assert comparison.status_code == 200
    assert len(comparison.json()["companies"]) == 2
    assert [item["count"] for item in comparison.json()["companies"]] == [1, 0]


def test_admin_refresh_enqueues_scoped_job_and_student_is_forbidden(engine: Engine) -> None:
    with engine.begin() as db:
        owner_id = db.scalar(
            text("""INSERT INTO users(issuer,subject,role)
            VALUES('phase5-test',:subject,'admin') RETURNING id"""),
            {"subject": uuid4().hex},
        )
        company_id = db.scalar(text("SELECT id FROM companies WHERE synthetic ORDER BY id LIMIT 1"))
    admin = Actor(owner_id, Role.ADMIN)
    response = client_for(engine, admin).post(
        f"/api/v1/admin/companies/{company_id}/refresh", headers={"Idempotency-Key": "refresh"}
    )
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    with engine.connect() as db:
        job = db.execute(
            text("SELECT kind,company_id,state FROM jobs WHERE id=:id"), {"id": job_id}
        ).one()
    assert tuple(job) == ("company_analysis", company_id, "queued")
    student = Actor(owner_id, Role.STUDENT)
    forbidden = client_for(engine, student).post(
        f"/api/v1/admin/companies/{company_id}/refresh", headers={"Idempotency-Key": "refresh"}
    )
    assert forbidden.status_code == 403
    with engine.begin() as db:
        db.execute(text("DELETE FROM jobs WHERE id=:id"), {"id": job_id})


def test_admin_withdrawal_invalidates_stored_insight(engine: Engine) -> None:
    with engine.begin() as db:
        owner_id = db.scalar(
            text("""INSERT INTO users(issuer,subject,role)
            VALUES('phase5-test',:subject,'admin') RETURNING id"""),
            {"subject": uuid4().hex},
        )
        review = db.execute(
            text("SELECT id,company_id,reviewed_at FROM reviews WHERE synthetic LIMIT 1")
        ).one()
        insight_id = uuid4()
        model_id = "phase5-withdrawal-test"
        db.execute(
            text("""INSERT INTO model_versions(id,kind,state)
            VALUES(:id,'company_sentiment','validated') ON CONFLICT(id) DO NOTHING"""),
            {"id": model_id},
        )
        db.execute(
            text("""INSERT INTO review_insights
            (id,company_id,starts,ends,sample_count,themes,evidence,model_id)
            VALUES(:id,:company,:day,:day,1,'[]','[]',:model)"""),
            {
                "id": insight_id,
                "company": review.company_id,
                "day": review.reviewed_at,
                "model": model_id,
            },
        )
    try:
        response = client_for(engine, Actor(owner_id, Role.ADMIN)).post(
            f"/api/v1/admin/reviews/{review.id}/withdraw"
        )
        assert response.status_code == 204
        with engine.connect() as db:
            withdrawn = db.scalar(
                text("SELECT withdrawn_at IS NOT NULL FROM reviews WHERE id=:id"),
                {"id": review.id},
            )
            stale = db.scalar(
                text("SELECT stale FROM review_insights WHERE id=:id"), {"id": insight_id}
            )
        assert withdrawn is True
        assert stale is True
    finally:
        with engine.begin() as db:
            db.execute(text("UPDATE reviews SET withdrawn_at=NULL WHERE id=:id"), {"id": review.id})
            db.execute(text("DELETE FROM review_insights WHERE id=:id"), {"id": insight_id})
            db.execute(text("DELETE FROM model_versions WHERE id=:id"), {"id": model_id})
