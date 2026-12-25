from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from careerlens.adapters.outbound.budgets import reserve
from careerlens.adapters.outbound.essays import run_essay
from careerlens.adapters.outbound.extraction_job import run_extraction
from careerlens.adapters.outbound.ingestion import publish
from careerlens.adapters.outbound.workspace import sweep
from careerlens.composition import build_app
from careerlens.config import Settings
from tests.integration.test_copilot import FixtureEncoder
from tests.integration.test_resume import engine  # noqa: F401

API = "/api/v1"
ME = API + "/me"
DASH = API + "/dashboard"
DELETE = ME + "?confirm=delete-account"
CHAT = API + "/chat/sessions"
ESSAY = API + "/essays"


@pytest.fixture
def resume_workspace(engine, tmp_path):  # noqa: F811
    app = build_app(
        Settings(app_env="test", local_dev_identity_enabled=True, object_root=str(tmp_path))
    )

    def login():
        client = TestClient(app, base_url="http://localhost:8000")
        token = uuid4().hex
        with app.state.database() as uow:
            uow.sessions.issue(
                "local:development", uuid4().hex, sha256(token.encode()).hexdigest(), "csrf"
            )
        client.cookies.set("session", token)
        client.headers.update(
            {
                "Origin": "http://localhost:8000",
                "X-CSRF-Token": "csrf",
                "Idempotency-Key": uuid4().hex,
            }
        )
        return client

    yield login(), login(), app.state.objects
    app.state.database.engine.dispose()


def test_guest_admin_contract(engine, resume_workspace):  # noqa: F811
    me, guest, _ = resume_workspace
    guest.cookies.clear()
    assert guest.get("/health/ready").status_code == 200
    assert guest.get(DASH).status_code == 401
    assert guest.get(API + "/demo/dashboard").json() == dict(
        synthetic=True, label="Fictional catalog", roles=300, companies=20, reviews=500
    )
    cid = guest.get(API + "/companies?limit=1").json()[0]["id"]
    detail = guest.get(API + "/companies/" + cid + "/insights").json()
    assert detail["synthetic"] and detail["count"] > 0
    assert guest.post(API + "/companies/compare", json=dict(company_ids=[cid])).json()[
        "companies"
    ] == [detail]
    for path in ["/companies", "/roles", "/chat/sessions", "/essays", "/dashboard"]:
        resp = me.get(API + path + "?limit=51", headers={"X-Request-ID": "client-42"})
        assert (
            resp.status_code == 422
            and resp.headers["X-Request-ID"] == resp.json()["request_id"] == "client-42"
        )
    owner = me.get(ME).json()["id"]
    for path in ["/admin/models", "/admin/jobs", "/admin/metrics", "/admin/corpus"]:
        assert me.get(API + path).status_code == 403
    with engine.begin() as db:
        db.execute(text("UPDATE users SET role='admin' WHERE id=:o"), dict(o=owner))
    assert me.get(API + "/admin/metrics").json()["http"]["requests"] > 0
    assert "ranking" in me.get(API + "/admin/models").json()
    assert all(
        set(r) == {"id", "state", "kind", "failure", "attempts"}
        for r in me.get(API + "/admin/jobs").json()
    )


def test_dashboard_link_consent_and_dismiss(resume_workspace):  # noqa: F811
    me, other, _ = resume_workspace
    assert me.get(DASH).json()["recommendations"] == []
    profile = me.put(
        API + "/profile",
        json=dict(
            version=1, preferences=dict(interests=["Backend"]), reports={"SQL": "self_reported"}
        ),
    ).json()
    result = me.post(API + "/recommendations", json={"limit": 2}).json()["results"][0]
    rid = result["role"]["role_id"]
    ref = dict(recommendation_id=result["recommendation_id"])
    url = API + "/saved-roles/" + rid
    assert other.put(url, json=ref).status_code == 404
    assert me.put(url, json=ref, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    for _ in range(2):
        assert me.put(url, json=ref).status_code == 204
    rating = dict(role_id=rid, rating=5, consent=True, comment="fictional", **ref)
    feedback = API + "/feedback"
    assert other.post(feedback, json=rating).status_code == 404
    assert me.post(feedback, json=dict(rating, consent=False)).status_code == 403
    first = me.post(feedback, json=rating)
    assert first.status_code == 201 and me.post(feedback, json=rating).json() == first.json()
    assert me.post(feedback, json=dict(rating, rating=1)).status_code == 409
    dash = me.get(DASH).json()
    assert (
        dash["profile_ready"]
        and dash["reported_skills"] == dash["saved_count"] == dash["feedback_count"] == 1
    )
    assert dash["profile_version"] == profile["version"]
    assert dash["recommendations"][0]["gap"] == result["gap"]
    link = dash["saved"][0]["recommendation"]["href"]
    assert me.get(link).json()["results"] == [result] and other.get(link).status_code == 404
    assert other.get(DASH).json()["saved_count"] == 0
    assert me.put(url, json={"state": "dismissed"}).status_code == 403
    assert me.put(url, json={"state": "dismissed", "consent": True}).status_code == 204
    assert me.get(DASH).json()["dismissed_count"] == 1
    assert rid not in [
        r["role"]["role_id"] for r in me.post(API + "/recommendations", json={}).json()["results"]
    ]
    assert me.put(url, json=ref).status_code == 204
    assert (
        me.put(API + "/profile", json=dict(version=2, preferences={}, reports={})).status_code
        == 200
    )
    assert me.get(DASH).json()["saved"][0]["recommendation"] is None
    assert me.get(link).status_code == 404
    for _ in range(2):
        assert me.delete(url).status_code == 204
    assert me.get(DASH).json()["saved_count"] == 0


def test_concurrent_job_and_account_purge(engine, resume_workspace, monkeypatch):  # noqa: F811
    me, other, objects = resume_workspace
    owner = me.get(ME).json()["id"]
    other_session = other.post(CHAT).json()["id"]
    with engine.begin() as db:
        publish(db, FixtureEncoder())
    monkeypatch.setattr("careerlens.adapters.outbound.copilot.local_encoder", FixtureEncoder)
    sid = me.post(CHAT).json()["id"]
    assert me.post(
        CHAT + "/" + sid + "/messages", json={"question": "Which Mobile guide covers Swift?"}
    ).json()["result"]["citations"]
    upload = me.post(API + "/uploads", json={"text": "Built SQL skills"}).json()["id"]
    url = API + "/uploads/" + upload + "/extract"
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: me.post(url), range(4)))
    assert (
        all(r.status_code == 202 for r in results) and len({r.json()["id"] for r in results}) == 1
    )
    job = API + "/jobs/" + results[0].json()["id"]
    assert other.get(job).status_code == 404
    assert run_extraction(engine, objects)
    assert me.get(job).json()["state"] == "succeeded"
    assert me.get(me.get(job).json()["result_url"]).json()
    assert me.post(API + "/recommendations", json={}).status_code == 200
    rid = "Backend-role-00"
    assert me.put(API + "/saved-roles/" + rid).status_code == 204
    assert (
        me.post(API + "/feedback", json=dict(role_id=rid, rating=4, consent=True)).status_code
        == 201
    )
    eid = me.post(ESSAY, json=dict(body="I tested SQL queries.")).json()["id"]
    assert (
        me.post(
            ESSAY + "/" + eid + "/analyze",
            json=dict(version=1),
            headers={"Idempotency-Key": uuid4().hex},
        ).status_code
        == 202
    )
    assert run_essay(engine)
    assert me.get(ESSAY + "/" + eid).json()["feedback"]
    assert me.delete(ME).status_code == 422
    assert me.delete(DELETE, headers={"X-CSRF-Token": "bad"}).status_code == 403
    old = me.cookies["session"]
    with monkeypatch.context() as m:

        def fail(*args):
            raise OSError

        m.setattr(objects, "delete", fail)
        deletion = me.delete(DELETE)
    assert deletion.status_code == 202, deletion.text
    receipt = deletion.json()
    me.cookies.set("session", old)
    assert me.get(ME).status_code == 401 and me.get(job).status_code == 401
    status = API + "/deletions/" + receipt["job_id"]
    headers = {"X-Deletion-Token": receipt["token"]}
    assert other.get(status, headers={"X-Deletion-Token": "wrong"}).status_code == 404
    assert me.get(status, headers=headers).json()["status"] == "queued"
    with engine.connect() as db:
        for table in (
            "sessions",
            "uploads",
            "profile_claims",
            "profiles",
            "recommendations",
            "saved_roles",
            "feedback",
            "jobs",
            "essays",
            "essay_feedback",
            "essay_requests",
            "chat_sessions",
            "chat_messages",
            "citations",
        ):
            assert not db.scalar(text(f"SELECT 1 FROM {table} WHERE owner_id=:o"), dict(o=owner)), (
                table
            )
        assert not db.scalar(text("SELECT 1 FROM users WHERE id=:o"), dict(o=owner))
        assert db.scalar(
            text("SELECT 1 FROM audit_events WHERE event='account_deleted' AND actor_id IS NULL")
        )
        row = db.execute(
            text("SELECT owner_id,object_key FROM pending_object_deletes WHERE owner_id=:o"),
            dict(o=owner),
        ).one()
        assert objects.read(*row)
    sweep(engine, objects)
    assert not objects._path(*row).exists()
    assert me.get(status, headers=headers).json()["status"] == "succeeded"
    assert other.get(CHAT + "/" + other_session).status_code == 200


def test_expiration_and_budget(engine, resume_workspace):  # noqa: F811
    me, _, objects = resume_workspace
    sid = me.post(CHAT).json()["id"]
    eid = me.post(ESSAY, json=dict(body="Example.")).json()["id"]
    with engine.begin() as db:
        for table, key in [("essays", eid), ("chat_sessions", sid)]:
            db.execute(
                text(f"UPDATE {table} SET retain_until=now()-interval '1 hour' WHERE id=:id"),
                dict(id=key),
            )
    assert (
        me.get(CHAT + "/" + sid).status_code == 404 and me.get(ESSAY + "/" + eid).status_code == 404
    )
    sweep(engine, objects)
    with engine.connect() as db:
        for table, key in [("essays", eid), ("chat_sessions", sid)]:
            assert not db.scalar(text(f"SELECT 1 FROM {table} WHERE id=:id"), dict(id=key))
    principal = uuid4().hex
    cfg = Settings(user_daily_llm_budget=1)
    assert reserve(engine, cfg, principal) and not reserve(engine, cfg, principal)
    assert not reserve(engine, Settings(daily_llm_budget=0), uuid4().hex)


def test_disabled_and_limited():
    client = TestClient(build_app(Settings(app_env="test", requests_per_minute=1)))
    assert client.get(API + "/auth/login").json()["code"] == "login_disabled"
    response = client.get(API + "/features")
    assert response.status_code == 429 and response.headers["Retry-After"]
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert client.get("/health/live").status_code == 200


def test_production_contract():
    app = build_app(
        Settings(
            app_env="production",
            database_url="postgresql://unused.invalid/db",
            session_secret="x" * 40,
            cookie_secure=True,
            app_origin="https://app.invalid",
        )
    )
    paths = app.openapi()["paths"]
    assert "/api/v1/admin/corpus/import" in paths
    assert ESSAY not in paths
    client = TestClient(app)
    assert client.get(API + "/features").json()["private_essays"] == "disabled"
    assert (
        client.post(
            API + "/admin/corpus/import",
            json={"version": "synthetic-v1"},
            headers={"Idempotency-Key": "disabled"},
        ).status_code
        == 401
    )
