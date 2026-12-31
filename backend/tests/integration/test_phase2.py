"""Run only against a disposable, dedicated PostgreSQL database ending in _test."""

import os
from dataclasses import replace
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, make_url, text
from sqlalchemy.exc import DBAPIError

from careerlens.adapters.outbound.database import Database, SqlUnit, engine_for
from careerlens.adapters.outbound.storage import RedisPublicCache
from careerlens.application.use_cases.work import run_once
from careerlens.composition import build_app
from careerlens.config import Settings
from careerlens.corpus import generate
from careerlens.domain.core import Actor, Failure, Role, State
from careerlens.seed import seed

URL = os.getenv("DATABASE_URL", "")
BASE = "/api/v1"
ORIGIN = "https://app.invalid"


@pytest.fixture(scope="module", autouse=True)
def engine():
    if not URL or not (make_url(URL).database or "").endswith("_test"):
        pytest.skip("Requires dedicated DATABASE_URL ending in _test")
    db = engine_for(URL)
    config = Config("alembic.ini")
    if not inspect(db).has_table("alembic_version"):
        command.upgrade(config, "001_core")
        with db.begin() as conn:
            conn.execute(text("INSERT INTO users(issuer,subject) VALUES('fixture','upgrade')"))
        command.upgrade(config, "head")
        with db.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM users WHERE subject='upgrade'")) == 1
    command.upgrade(config, "head")
    yield db
    db.dispose()


def test_seed_vector_search_and_quarantine(engine):
    with engine.connect() as db:
        rows = generate()
        profile_count = db.scalar(text("SELECT count(*) FROM profiles"))
        seed(db, rows)
        assert seed(db, rows) == 0
        assert db.scalar(text("SELECT count(*) FROM roles")) == 300
        assert db.scalar(text("SELECT count(*) FROM source_documents")) == 920
        assert db.scalar(text("SELECT count(*) FROM profiles")) == profile_count
        seed(db, [replace(rows[0], body=""), replace(rows[1], license="")])
        assert db.scalar(text("SELECT count(*) FROM quarantine")) == 2
        assert (
            db.scalar(
                text("""SELECT count(*) FROM document_chunks
            WHERE search @@ plainto_tsquery('english','payment')""")
            )
            > 0
        )
        vector = str([1] + [0] * 383)
        sql = text("""UPDATE document_chunks SET embedding=cast(:v as vector),embedding_version=:m
            WHERE source_id='Backend-guide-00' RETURNING embedding <=> cast(:v as vector)""")
        model = "sentence-transformers/all-MiniLM-L6-v2:cl-v1"
        assert db.scalar(sql, dict(v=vector, m=model)) == 0
        for v, m in [("[1,0]", model), (vector, "other")]:
            with pytest.raises(DBAPIError), db.begin_nested():
                db.execute(sql, dict(v=v, m=m))


def test_lease_fencing_retry_and_rollback(engine):
    tx = Database(engine)
    with tx() as u:
        actor = u.sessions.issue("fixture", str(uuid4()), uuid4().hex, "test")
    with pytest.raises(RuntimeError), tx() as u:
        u.jobs.enqueue(actor.id, "rollback", "0" * 64)
        raise RuntimeError
    with tx() as u:
        assert not u.jobs.claim()
        task = u.jobs.enqueue(actor.id, "work", "1" * 64)
    with tx() as u:
        first = u.jobs.claim()
        assert first and first.id == task.id and u.jobs.heartbeat(first)
        with tx() as other:
            assert not other.jobs.claim()
    with engine.begin() as c:
        c.execute(text("UPDATE jobs SET lease_until=now() WHERE id=:id"), dict(id=task.id))
    with tx() as u:
        second = u.jobs.claim()
        assert second and second.fence != first.fence
        assert not u.jobs.heartbeat(first) and not u.jobs.finish(first)
        assert u.jobs.finish(second, Failure.TEMPORARY)
        assert not u.jobs.claim()
    with engine.begin() as c:
        c.execute(text("UPDATE jobs SET available_at=now() WHERE id=:id"), dict(id=task.id))

    def timeout():
        raise TimeoutError

    assert run_once(tx, timeout)
    with tx() as u:
        result = u.jobs.get(actor, task.id)
        assert result.state == State.FAILED and result.attempts == 3
        assert result.failure == Failure.TEMPORARY and not u.jobs.claim()


def test_private_claims_and_cross_owner_foreign_key(engine):
    with engine.connect() as db:
        u = SqlUnit(db)
        student = u.sessions.issue("fixture", str(uuid4()), uuid4().hex, "test")
        other = u.sessions.issue("fixture", str(uuid4()), uuid4().hex, "test")
        profile = db.scalar(
            text("INSERT INTO profiles(owner_id) VALUES(:owner) RETURNING id"),
            dict(owner=student.id),
        )
        insert = text("""INSERT INTO profile_claims(id,profile_id,owner_id,kind,normalized_value,
            start_offset,end_offset) VALUES(gen_random_uuid(),:profile,:owner,'skill','sql',0,3)""")
        db.execute(insert, dict(profile=profile, owner=student.id))
        assert u.profiles.get(student, profile).version == 1
        assert u.profiles.claims(student, profile)[0].normalized_value == "sql"
        for actor in (other, Actor(other.id, Role.ADMIN)):
            assert u.profiles.get(actor, profile) is None
            assert not u.profiles.claims(actor, profile)
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(insert, dict(profile=profile, owner=other.id))


def test_admin_password_login_and_passkey_change(engine):
    username = "admin-" + uuid4().hex
    origin = "http://localhost:8000"
    app = build_app(
        Settings(
            app_env="test",
            app_origin=origin,
            admin_username=username,
            admin_password="initial-password",
            admin_passkey="fixture-passkey-long",
        )
    )
    client = TestClient(app, base_url=origin)
    bad = client.post(
        BASE + "/auth/login",
        headers={"origin": origin},
        json={"username": username, "password": "wrong-password"},
    )
    assert bad.status_code == 401
    login = client.post(
        BASE + "/auth/login",
        headers={"origin": origin},
        json={"username": username, "password": "initial-password"},
    )
    assert login.status_code == 200 and "HttpOnly" in login.headers["set-cookie"]
    me = client.get(BASE + "/me").json()
    assert me["role"] == "admin"
    changed = client.post(
        BASE + "/auth/password",
        headers={"origin": origin, "x-csrf-token": me["csrf"]},
        json={"passkey": "incorrect-passkey-long", "password": "replacement-password"},
    )
    assert changed.status_code == 403
    changed = client.post(
        BASE + "/auth/password",
        headers={"origin": origin, "x-csrf-token": me["csrf"]},
        json={"passkey": "fixture-passkey-long", "password": "replacement-password"},
    )
    assert changed.status_code == 204 and client.get(BASE + "/me").status_code == 401
    login = client.post(
        BASE + "/auth/login",
        headers={"origin": origin},
        json={"username": username, "password": "replacement-password"},
    )
    assert login.status_code == 200


def test_public_cache():
    if not os.getenv("REDIS_URL"):
        pytest.skip("Requires REDIS_URL")
    cache = RedisPublicCache(os.environ["REDIS_URL"])
    key = str(uuid4())
    cache.put("v1", key, b"public", 30)
    assert cache.get("v1", key) == b"public" and cache.get("v2", key) is None
