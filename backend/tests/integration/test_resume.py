import os
from hashlib import sha256
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

from careerlens.adapters.outbound.database import engine_for
from careerlens.adapters.outbound.extraction_job import run_extraction
from careerlens.adapters.outbound.workspace import sweep
from careerlens.composition import build_app
from careerlens.config import Settings
from careerlens.corpus import generate
from careerlens.seed import seed
from tests.resume_demo import pdf

BASE = "http://localhost:8000"
PROFILE = "/api/v1/profile"
UPLOADS = "/api/v1/uploads"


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
def workspace(engine, tmp_path):
    app = build_app(
        Settings(app_env="test", local_dev_identity_enabled=True, object_root=str(tmp_path))
    )

    def login():
        client = TestClient(app, base_url=BASE)
        token = uuid4().hex
        with app.state.database() as u:
            u.sessions.issue(
                "local:development", str(uuid4()), sha256(token.encode()).hexdigest(), "csrf"
            )
        client.cookies.set("session", token)
        client.headers.update(
            {"Origin": BASE, "X-CSRF-Token": "csrf", "Idempotency-Key": uuid4().hex}
        )
        return client

    yield login(), login(), app.state.objects
    app.state.database.engine.dispose()


@pytest.mark.parametrize("kind", ["pdf", "txt", "paste"])
def test_full_flow_and_idor(engine, workspace, kind):
    student, other, objects = workspace
    assert student.get(PROFILE).json()["version"] == 1
    edit = {
        "version": 1,
        "preferences": {"work_mode": "remote"},
        "reports": {"Docker skills": "self_reported", "Rust": "missing", "CSS": "unknown"},
    }
    profile = student.put(PROFILE, json=edit).json()
    assert profile["reports"] == {"docker": "self_reported", "rust": "missing"}
    assert profile["unreported"] == "unknown" and profile["version"] == 2
    assert student.put(PROFILE, json=edit).status_code == 409
    words = "Built SQL skills"
    options = {"json": {"text": words}}
    if kind == "pdf":
        options = {"files": {"file": ("private.pdf", pdf("Portfolio", words), "application/pdf")}}
    if kind == "txt":
        options = {"content": words.encode(), "headers": {"Content-Type": "text/plain"}}
    reply = student.post(UPLOADS, **options)
    assert reply.status_code == 201 and "object_key" not in reply.text
    upload = reply.json()
    assert student.post(UPLOADS, **options).json() == upload
    assert student.post(UPLOADS, json={"text": "Changed"}).status_code == 409
    url = UPLOADS + "/" + upload["id"]
    assert student.get(url).json()["status"] == "parsed"
    assert other.get(url).status_code == other.delete(url).status_code == 404
    assert other.post(url + "/extract").status_code == 404
    assert other.get(url + "/claims").status_code == 404
    task = student.post(url + "/extract")
    assert task.status_code == 202 and task.json() == student.post(url + "/extract").json()
    assert (
        student.post(url + "/extract", headers={"Idempotency-Key": "different"}).status_code == 409
    )
    job = "/api/v1/jobs/" + task.json()["id"]
    assert other.get(job).status_code == 404
    assert run_extraction(engine, objects)
    assert student.get(job).json()["state"] == "succeeded"
    assert not run_extraction(engine, objects)
    (claim,) = student.get(url + "/claims").json()
    assert claim["decision"] == "pending"
    assert claim["suggestion"]["skill"]["name"] == "sql"
    assert claim["suggestion"]["evidence"] == dict(
        page=2 if kind == "pdf" else 1, start=6, end=16, quote="SQL skills"
    )
    assert student.get(PROFILE).json() == profile
    review = PROFILE + "/claims"
    choice = {"version": 1, "decisions": {claim["id"]: "confirmed"}}
    assert other.put(review, json=choice).status_code == 404
    assert student.put(review, json=choice).status_code == 409
    choice["version"] = 2
    assert student.put(review, json=choice).json()["confirmed_skills"] == ["sql"]
    with engine.connect() as db:
        owner, key = db.execute(
            text("SELECT owner_id,object_key FROM uploads WHERE id=:u"), dict(u=upload["id"])
        ).one()
    assert sha256(objects.read(owner, key)).hexdigest() == upload["checksum"]
    with pytest.raises(FileNotFoundError):
        objects.read(uuid4(), key)
    assert student.delete(url).status_code == 204
    assert all(student.get(path).status_code == 404 for path in [job, url, url + "/claims"])
    assert student.get(PROFILE).json()["confirmed_skills"] == []
    with pytest.raises(FileNotFoundError):
        objects.read(owner, key)


def test_guest_invalid_upload_and_csrf(workspace, tmp_path):
    client, guest, _ = workspace
    guest.cookies.clear()
    assert guest.get("/api/v1/demo/profile").status_code == 422
    assert guest.get("/api/v1/demo/profile?synthetic=true").json()["synthetic"]
    assert (
        guest.get(PROFILE).status_code
        == guest.post(UPLOADS, json={"text": "test"}).status_code
        == 401
    )
    assert (
        client.post(UPLOADS, headers={"X-CSRF-Token": "bad"}, json={"text": "x"}).status_code == 403
    )
    reply = client.post(
        UPLOADS, files={"file": ("secret.pdf", b"private content", "application/pdf")}
    )
    assert reply.status_code == 422 and "private content" not in reply.text
    assert client.post(UPLOADS, json={"text": " "}).json()["code"] == "empty_text"
    assert not list(tmp_path.rglob("*"))


def test_provider_and_purge_retry(engine, workspace, monkeypatch):
    client, _, objects = workspace
    url = UPLOADS + "/" + client.post(UPLOADS, json={"text": "SQL"}).json()["id"]
    assert client.post(url + "/extract", json={"mode": "llm"}).status_code == 403
    job = client.post(url + "/extract", json={"mode": "llm", "consent": True}).json()
    assert run_extraction(engine, objects)
    assert client.get("/api/v1/jobs/" + job["id"]).json()["failure"] == "provider_unavailable"
    assert client.get(url + "/claims").json() == []
    assert (
        client.post(url + "/extract", headers={"Idempotency-Key": uuid4().hex}).status_code == 202
    )
    with monkeypatch.context() as mp:

        def offline(*args):
            raise OSError

        mp.setattr(objects, "delete", offline)
        assert client.delete(url).status_code == 202
    assert client.get(url).status_code == 404 and not run_extraction(engine, objects)
    sweep(engine, objects)
    assert not [p for p in objects.root.rglob("*") if p.is_file()]


def test_retention_and_tampering(engine, workspace):
    client, _, objects = workspace
    uid = client.post(UPLOADS, json={"text": "SQL"}).json()["id"]
    url = UPLOADS + "/" + uid
    job = client.post(url + "/extract").json()
    next(p for p in objects.root.rglob("*") if p.is_file()).write_bytes(b"Rust")
    assert run_extraction(engine, objects)
    assert client.get("/api/v1/jobs/" + job["id"]).json()["failure"] == "invalid_source"
    with engine.begin() as db:
        db.execute(text("UPDATE uploads SET retain_until=now() WHERE id=:id"), dict(id=uid))
    assert client.get(url).status_code == 404
    sweep(engine, objects)
    assert not [p for p in objects.root.rglob("*") if p.is_file()]


def test_sections_and_explicit_workspace_clear(engine, workspace):
    client, other, objects = workspace
    body = "Project: SQL\nEducation: Example course\nExperience: Built a kiosk"
    uid = client.post(UPLOADS, json={"text": body}).json()["id"]
    path = UPLOADS + "/" + uid
    assert client.post(path + "/extract").status_code == 202
    assert run_extraction(engine, objects)
    claims = client.get(path + "/claims").json()
    assert {c["suggestion"]["kind"] for c in claims} == {
        "project",
        "skill",
        "education",
        "experience",
    }
    assert client.get(PROFILE).json()["confirmed_sections"] == {}
    for claim in claims:
        e = claim["suggestion"]["evidence"]
        assert body[e["start"] : e["end"]] == e["quote"]
    decisions = {
        c["id"]: "rejected" if c["suggestion"]["kind"] == "education" else "confirmed"
        for c in claims
    }
    result = client.put(PROFILE + "/claims", json=dict(version=1, decisions=decisions)).json()
    assert result["confirmed_sections"] == {"project": ["SQL"], "experience": ["Built a kiosk"]}
    assert result["confirmed_skills"] == ["sql"]
    assert client.delete(PROFILE).status_code == 422
    clear = PROFILE + "?confirm=clear-resume-data&version="
    assert other.delete(clear + "1").status_code == 204
    assert client.get(path).status_code == 200
    assert client.delete(clear + "1").status_code == 409
    assert client.delete(clear + "2").status_code == 204
    assert client.get(path).status_code == 404
    profile = client.get(PROFILE).json()
    assert (
        profile["version"] == 3
        and not profile["confirmed_sections"]
        and not profile["confirmed_skills"]
    )
    assert not [p for p in objects.root.rglob("*") if p.is_file()]
