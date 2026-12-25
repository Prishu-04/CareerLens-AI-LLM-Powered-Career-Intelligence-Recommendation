import os
from hashlib import sha256
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

from careerlens.adapters.outbound.database import engine_for
from careerlens.adapters.outbound.essay_llm import FixtureReviewer
from careerlens.adapters.outbound.essays import run_essay
from careerlens.application.ports.essay import AnalysisError
from careerlens.application.use_cases.essay import FICTION
from careerlens.composition import build_app
from careerlens.config import Settings
from careerlens.corpus import generate
from careerlens.domain.core import Failure
from careerlens.seed import seed

BASE = "http://localhost:8000"
PATH = "/api/v1/essays"
JOBS = "/api/v1/jobs/"


@pytest.fixture(scope="module")
def engine():
    url = os.getenv("DATABASE_URL")
    if not url or not (make_url(url).database or "").endswith("_test"):
        pytest.skip("Dedicated PostgreSQL _test database required")
    command.upgrade(Config("alembic.ini"), "head")
    db = engine_for(url)
    with db.begin() as conn:
        seed(conn, generate())
    yield db
    db.dispose()


@pytest.fixture
def users(engine, tmp_path):
    app = build_app(
        Settings(app_env="test", local_dev_identity_enabled=True, object_root=str(tmp_path))
    )

    def login():
        client = TestClient(app, base_url=BASE)
        token = uuid4().hex
        with app.state.database() as u:
            u.sessions.issue(
                "local:development", uuid4().hex, sha256(token.encode()).hexdigest(), "ok"
            )
        client.cookies.set("session", token)
        client.headers.update(
            {"Origin": BASE, "X-CSRF-Token": "ok", "Idempotency-Key": uuid4().hex}
        )
        return client

    yield login(), login()
    app.state.database.engine.dispose()


def test_private_flow(engine, users, capsys):
    me, other = users
    secret = "PrivateMarker" + uuid4().hex
    data = {"body": secret + ". " + FICTION, "role_id": "Backend-role-00"}
    assert me.post(PATH, json=data, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    draft = me.post(PATH, json=data)
    assert draft.status_code == 201 and draft.headers["cache-control"] == "no-store"
    url = PATH + "/" + draft.json()["id"]
    assert me.post(PATH, json=data).json() == draft.json()
    assert me.post(PATH, json={"body": "other"}).status_code == 409
    assert other.get(PATH).json() == [] and other.get(url).status_code == 404
    assert other.put(url, json=dict(data, version=1)).status_code == 404
    assert other.delete(url).status_code == 404
    analyze = url + "/analyze"
    assert other.post(analyze, json=dict(version=1)).status_code == 404
    assert me.post(analyze, json=dict(version=1, mode="openai")).status_code == 403
    for mode in ("baseline", "mock"):
        me.headers["Idempotency-Key"] = uuid4().hex
        payload = dict(version=1, mode=mode, consent=mode == "mock")
        queued = me.post(analyze, json=payload)
        assert queued.status_code == 202
        jid = queued.json()["id"]
        assert me.post(analyze, json=payload).json()["id"] == jid
        assert me.post(analyze, json=dict(payload, consent=True, mode="openai")).status_code == 409
        assert other.get(JOBS + jid).status_code == 404
        assert run_essay(engine, FixtureReviewer())
        assert me.get(JOBS + jid).json()["state"] == "succeeded"
        saved = me.get(url).json()
        assert saved["body"] == data["body"]
        result = saved["feedback"][0]
        assert result["mode"] == mode and result["job_id"] == jid
        assert result["model_version"] and result["prompt_version"]
        for finding in result["rubric"].values():
            span = finding["evidence"]
            assert saved["body"][span["start"] : span["end"]] == span["quote"]
    with engine.connect() as db:
        assert not db.scalar(
            text("SELECT 1 FROM document_chunks WHERE body LIKE :s"), dict(s="%" + secret + "%")
        )
        assert secret not in str(
            db.scalar(text("SELECT job_payload FROM jobs WHERE id=:id"), dict(id=jid))
        )
    assert secret not in capsys.readouterr().out
    assert me.delete(url).status_code == 204
    assert me.get(url).status_code == me.get(JOBS + jid).status_code == 404
    with engine.connect() as db:
        assert not db.scalar(text("SELECT 1 FROM essay_feedback WHERE id=:id"), dict(id=jid))


def test_role_change_edit_and_pending_delete(engine, users):
    me, _ = users
    role = "Backend-role-01"
    url = PATH + "/" + me.post(PATH, json=dict(body=FICTION, role_id=role)).json()["id"]

    def submit(version):
        me.headers["Idempotency-Key"] = uuid4().hex
        return me.post(
            "/api/v1/analyze", params=dict(essay_id=url.split("/")[-1]), json=dict(version=version)
        )

    jid = submit(1).json()["id"]
    try:
        with engine.begin() as db:
            db.execute(text("UPDATE roles SET status='withdrawn' WHERE id=:r"), dict(r=role))
        assert run_essay(engine)
        assert me.get(JOBS + jid).json()["failure"] == "stale_role"
        assert me.get(url).json()["stale_role"] and submit(1).status_code == 409
    finally:
        with engine.begin() as db:
            db.execute(text("UPDATE roles SET status='active' WHERE id=:r"), dict(r=role))
    queued = submit(1).json()["id"]
    edit = dict(body="My revision.", version=1)
    assert me.put(url, json=edit).json()["version"] == 2
    assert me.put(url, json=edit).status_code == 409
    assert me.get(JOBS + queued).json()["state"] == "failed"
    queued = submit(2).json()["id"]
    assert me.delete(url).status_code == 204
    assert me.get(JOBS + queued).status_code == 404 and not run_essay(engine)


def test_limits_and_retry(engine, users):
    class Timeout(FixtureReviewer):
        def assess(self, prompt, schema):
            raise AnalysisError(Failure.TIMEOUT)

    me, _ = users
    url = PATH + "/" + me.post(PATH, json=dict(body=FICTION)).json()["id"]
    try:
        job = me.post(url + "/analyze", json=dict(version=1, mode="mock", consent=True)).json()[
            "id"
        ]
        for attempt in range(1, 4):
            with engine.begin() as db:
                db.execute(text("UPDATE jobs SET available_at=now() WHERE id=:j"), dict(j=job))
            assert run_essay(engine, Timeout())
            status = me.get(JOBS + job).json()
            assert status["attempts"] == attempt and status["failure"] == "provider_timeout"
            assert status["state"] == ("failed" if attempt == 3 else "queued")
        assert me.get(url).json()["feedback"] == []
        for i in range(5):
            me.headers["Idempotency-Key"] = uuid4().hex
            assert me.post(url + "/analyze", json=dict(version=1)).status_code == (
                429 if i == 4 else 202
            )
    finally:
        me.delete(url)


def test_guest_has_only_fixed_example(users):
    me, _ = users
    me.cookies.clear()
    assert me.get(PATH).status_code == 401
    assert me.get("/api/v1/demo/essays?body=override").json()["body"] == FICTION


def test_worker_rechecks_consent_and_rejects_forgery(engine, users):
    class Forged(FixtureReviewer):
        def assess(self, prompt, schema):
            return {"clarity": {"score": 5, "quote": "Invented award"}}

    me, _ = users
    url = PATH + "/" + me.post(PATH, json=dict(body=FICTION)).json()["id"]
    try:
        for expected in ("consent_required", "invalid_output", "provider_unavailable"):
            me.headers["Idempotency-Key"] = uuid4().hex
            mode = "openai" if expected == "provider_unavailable" else "mock"
            jid = me.post(url + "/analyze", json=dict(version=1, mode=mode, consent=True)).json()[
                "id"
            ]
            if expected == "consent_required":
                with engine.begin() as db:
                    db.execute(text("UPDATE jobs SET consent_at=NULL WHERE id=:id"), dict(id=jid))
            assert run_essay(engine, Forged())
            assert me.get(JOBS + jid).json()["failure"] == expected
            assert me.get(url).json()["feedback"] == []
    finally:
        me.delete(url)
