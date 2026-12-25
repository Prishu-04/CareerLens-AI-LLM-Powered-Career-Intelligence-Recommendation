"""Run only against a disposable, dedicated PostgreSQL database ending in _test."""

import os
import time
from base64 import urlsafe_b64encode
from dataclasses import replace
from hashlib import sha256
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import rsa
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
ISSUER = "https://issuer.invalid"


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


class Issuer:
    def __init__(self):
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.subject = str(uuid4())
        self.override = {}
        self.pkce = False
        self.signer = self.key

    def __call__(self, request):
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json=dict(
                    issuer=ISSUER,
                    authorization_endpoint=ISSUER + "/authorize",
                    token_endpoint=ISSUER + "/token",
                    jwks_uri=ISSUER + "/keys",
                ),
            )
        if request.url.path == "/keys":
            assert "authorization" not in request.headers
            key = jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key(), as_dict=True)
            return httpx.Response(200, json={"keys": [dict(key, kid="fixture")]})
        form = parse_qs(request.content.decode())
        challenge = (
            urlsafe_b64encode(sha256(form["code_verifier"][0].encode()).digest())
            .decode()
            .rstrip("=")
        )
        self.pkce = challenge == self.query["code_challenge"][0] and form["code"] == ["one"]
        now = int(time.time())
        claims = dict(
            iss=ISSUER,
            aud="client",
            sub=self.subject,
            iat=now,
            exp=now + 60,
            nonce=self.query["nonce"][0],
            role="admin",
        )
        claims.update(self.override)
        token = jwt.encode(claims, self.signer, algorithm="RS256", headers={"kid": "fixture"})
        return httpx.Response(200, json=dict(id_token=token))

    def begin(self, client):
        response = client.get(BASE + "/auth/login", follow_redirects=False)
        assert response.status_code == 303
        self.query = parse_qs(urlsplit(response.headers["location"]).query)
        assert self.query["code_challenge_method"] == ["S256"]
        return BASE + "/auth/callback?code=one&state=" + self.query["state"][0]


def test_oidc_access_csrf_replay_and_audit(engine):
    issuer = Issuer()
    app = build_app(
        Settings(
            app_env="test",
            app_origin=ORIGIN,
            cookie_secure=True,
            oidc_issuer=ISSUER,
            oidc_client_id="client",
            oidc_client_secret="fixture-only",
        ),
        test_transport=httpx.MockTransport(issuer),
    )
    student = TestClient(app, base_url=ORIGIN)
    other = TestClient(app, base_url=ORIGIN)
    assert student.get(BASE + "/me").status_code == 401
    for issuer.override in [dict(iss="wrong"), dict(aud="bad"), dict(nonce="bad"), dict(exp=1)]:
        assert student.get(issuer.begin(student)).status_code == 401
    issuer.override = {}
    issuer.signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert student.get(issuer.begin(student)).status_code == 401
    issuer.signer = issuer.key
    callback = issuer.begin(student)
    assert other.get(callback).status_code == 401
    assert student.get(callback + "bad").status_code == 401
    response = student.get(callback)
    assert response.status_code == 200 and issuer.pkce
    assert response.json()["role"] == "student"
    assert student.get(BASE + "/dashboard").json()["saved_count"] == 0
    assert "HttpOnly" in response.history[0].headers["set-cookie"]
    assert student.get(callback).status_code == 401
    assert student.get(BASE + "/admin/corpus").status_code == 403
    headers = {"origin": ORIGIN, "idempotency-key": "probe"}
    submit = BASE + "/jobs/test"
    assert student.post(submit, headers=headers, json={"sequence": 1}).status_code == 403
    headers["x-csrf-token"] = response.json()["csrf"]
    assert (
        student.post(
            submit, headers={**headers, "origin": "https://other.invalid"}, json={"sequence": 1}
        ).status_code
        == 403
    )
    task = student.post(submit, headers=headers, json={"sequence": 1})
    assert task.status_code == 202
    assert student.post(submit, headers=headers, json={"sequence": 1}).json() == task.json()
    assert student.post(submit, headers=headers, json={"sequence": 2}).status_code == 409
    url = BASE + "/jobs/" + task.json()["id"]
    assert other.get(url).status_code == 401
    issuer.subject = str(uuid4())
    user = other.get(issuer.begin(other)).json()
    assert other.get(url).status_code == 404
    with engine.begin() as db:
        db.execute(text("UPDATE users SET role='admin' WHERE id=:id"), dict(id=user["id"]))
        audit = str(db.execute(text("TABLE audit_events")).all())
        assert issuer.subject not in audit and headers["x-csrf-token"] not in audit
    assert other.get(BASE + "/admin/corpus").status_code == 200
    assert other.get(url).status_code == 404
    assert run_once(app.state.database, lambda: None)
    assert student.get(url).json()["state"] == "succeeded"
    cookie = student.cookies["__Host-session"]
    assert student.post(BASE + "/auth/logout", headers=headers).status_code == 204
    student.cookies.set("__Host-session", cookie)
    assert student.get(BASE + "/me").status_code == 401
    assert student.get(BASE + "/dashboard").status_code == 401


def test_dev_opt_in():
    for enabled, code in [(False, 503), (True, 200)]:
        client = TestClient(
            build_app(Settings(app_env="test", local_dev_identity_enabled=enabled)),
            base_url="http://localhost:8000",
        )
        assert client.get(BASE + "/auth/login").status_code == code


def test_public_cache():
    if not os.getenv("REDIS_URL"):
        pytest.skip("Requires REDIS_URL")
    cache = RedisPublicCache(os.environ["REDIS_URL"])
    key = str(uuid4())
    cache.put("v1", key, b"public", 30)
    assert cache.get("v1", key) == b"public" and cache.get("v2", key) is None
