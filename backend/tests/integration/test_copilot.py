import os
from hashlib import sha256
from uuid import uuid4

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

from careerlens.adapters.outbound.chat_llm import OpenAIGenerator
from careerlens.adapters.outbound.copilot import SqlCopilot
from careerlens.adapters.outbound.ingestion import publish, run_ingest
from careerlens.adapters.outbound.retrieval import retrieve
from careerlens.composition import build_app
from careerlens.config import Settings
from careerlens.domain.ranking import EMBEDDING

BASE = "/api/v1"
CHAT = BASE + "/chat/sessions"
ADMIN = BASE + "/admin/corpus/"
QUESTION = "Which Mobile guide covers Swift?"
SOURCE = "Mobile-guide-00"


class FixtureEncoder:
    version = EMBEDDING

    def encode(self, texts):
        return [[1.0] + [0.0] * 383 for _ in texts]


@pytest.fixture(scope="module")
def stack(tmp_path_factory):
    url = os.getenv("DATABASE_URL")
    if not url or not (make_url(url).database or "").endswith("_test"):
        pytest.skip("Dedicated PostgreSQL _test database required")
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(
        app_env="test",
        chat_provider="mock",
        local_dev_identity_enabled=True,
        object_root=str(tmp_path_factory.mktemp("chat")),
    )
    app = build_app(settings)
    engine = app.state.database.engine

    def login(admin):
        client = TestClient(app, base_url="http://localhost:8000")
        token = uuid4().hex
        with app.state.database() as u:
            actor = u.sessions.issue(
                "local:development", uuid4().hex, sha256(token.encode()).hexdigest(), "ok"
            )
        if admin:
            with engine.begin() as db:
                db.execute(text("UPDATE users SET role='admin' WHERE id=:id"), dict(id=actor.id))
        client.cookies.set("session", token)
        client.headers.update(
            {
                "Origin": "http://localhost:8000",
                "X-CSRF-Token": "ok",
                "Idempotency-Key": uuid4().hex,
            }
        )
        return client

    student, admin = login(False), login(True)
    with engine.begin() as db:
        db.execute(text("DELETE FROM chat_limits"))
        publish(db, FixtureEncoder())
    yield engine, student, admin, settings
    engine.dispose()


def test_admin_job_and_atomicity(stack):
    engine, student, admin, _ = stack
    payload = {"version": "synthetic-v1"}
    url = ADMIN + "reindex"
    assert student.post(url, json=payload).status_code == 403
    assert student.get(BASE + "/admin/jobs").status_code == 403
    assert admin.post(url, json=dict(**payload, url="https://invalid.example")).status_code == 422
    result = admin.post(url, json=payload)
    assert result.status_code == 202
    assert admin.post(url, json=payload).json() == result.json()
    assert run_ingest(engine, FixtureEncoder())
    assert admin.get(BASE + "/jobs/" + result.json()["id"]).json()["state"] == "succeeded"
    assert admin.get(ADMIN + "events").json()[0]["action"] == "reindex"
    assert admin.get(BASE + "/admin/jobs").status_code == 200
    with engine.connect() as db:
        ordinary = retrieve(db, QUESTION, FixtureEncoder())
        ranked = retrieve(
            db,
            QUESTION,
            FixtureEncoder(),
            rerank=lambda q, cards: [float(i) for i in range(len(cards))],
        )
        assert len(ranked) == 5 and ranked[0] != ordinary[0]
        db.execute(
            text("UPDATE source_documents SET lineage='changed' WHERE id=:s"), dict(s=SOURCE)
        )
        assert SOURCE not in [c.document_id for c in retrieve(db, QUESTION, FixtureEncoder())]

    class Broken(FixtureEncoder):
        batches = 0

        def encode(self, texts):
            self.batches += 1
            if self.batches == 2:
                return [[1]] * len(texts)
            return super().encode(texts)

    sql = text("SELECT publication,epoch FROM corpus_state")
    with engine.connect() as db:
        old = db.execute(sql).one()
        for encoder in (Broken(), FixtureEncoder()):
            if type(encoder) is FixtureEncoder:
                encoder.version = "wrong"
            with pytest.raises(ValueError), db.begin_nested():
                publish(db, encoder, "reindex")
            assert db.execute(sql).one() == old
            assert (
                db.scalar(
                    text("SELECT count(*) FROM document_chunks WHERE publication>:p"),
                    dict(p=old[0]),
                )
                == 0
            )


def test_sessions_and_withdrawal(stack, monkeypatch):
    engine, student, admin, _ = stack
    monkeypatch.setattr("careerlens.adapters.outbound.copilot.local_encoder", FixtureEncoder)
    url = CHAT + "/" + student.post(CHAT).json()["id"]
    message = url + "/messages"
    payload = dict(question=QUESTION)
    assert admin.get(url).status_code == 404
    assert admin.delete(url).status_code == 404
    assert admin.post(message, json=payload).status_code == 404
    assert student.post(message, json=dict(**payload, scope="private")).status_code == 422
    response = student.post(message, json=payload)
    turn = response.json()
    assert response.headers["cache-control"] == "no-store"
    assert turn["result"]["status"] == "answered", turn
    card = turn["result"]["citations"][0]
    assert card["document_id"] == SOURCE and card["synthetic"]
    assert student.post(message, json=payload).json() == turn
    assert student.post(message, json=dict(question="other")).status_code == 409
    assert student.get(url).json() == [turn]
    withdraw = ADMIN + SOURCE + "/withdraw"
    assert student.post(withdraw).status_code == 403
    try:
        assert admin.post(withdraw).status_code == 204
        assert student.get(url).json()[0]["result"]["answer"] is None
        assert student.post(message, json=payload).json()["result"]["citations"] == []
        with engine.connect() as db:
            assert SOURCE not in [c.document_id for c in retrieve(db, QUESTION, FixtureEncoder())]
    finally:
        with engine.begin() as db:
            db.execute(
                text("UPDATE source_documents SET status='active' WHERE id=:s"), dict(s=SOURCE)
            )
    assert student.delete(url).status_code == 204
    assert student.get(url).status_code == 404
    with engine.connect() as db:
        for table, col in [("citations", "message_id"), ("chat_messages", "id")]:
            assert not db.scalar(
                text(f"SELECT 1 FROM {table} WHERE {col}=:id"), dict(id=turn["id"])
            )


def test_demo(stack, monkeypatch):
    monkeypatch.setattr("careerlens.adapters.outbound.copilot.local_encoder", FixtureEncoder)
    engine, student, _, _ = stack
    url = BASE + "/demo/chat"
    with engine.connect() as db:
        n = db.scalar(text("SELECT count(*) FROM chat_messages"))
        assert student.post(url, json=dict(question="<script>", synthetic=True)).status_code == 422
        for i in range(10):
            result = student.post(
                url, json=dict(question=QUESTION if i == 0 else "unrelated", synthetic=True)
            )
            assert result.json()["status"] == ("answered" if not i else "abstained")
        assert student.post(url, json=dict(question=QUESTION, synthetic=True)).status_code == 429
        assert db.scalar(text("SELECT count(*) FROM chat_messages")) == n


@pytest.mark.parametrize("failure", ["provider_timeout", "quota", "unsupported_output"])
def test_provider(stack, failure):
    engine, _, _, settings = stack
    settings = settings.model_copy(
        update={"daily_llm_budget": 100000, "user_daily_llm_budget": 100000}
    )
    service = SqlCopilot(engine, settings, FixtureEncoder)

    def reply(request):
        assert b"json_schema" in request.content and b"tools" not in request.content
        if failure == "provider_timeout":
            raise httpx.ReadTimeout("timeout")
        return httpx.Response(429 if failure == "quota" else 200, text="malformed")

    service.provider = OpenAIGenerator("fixture", "test", httpx.MockTransport(reply))
    assert service.respond(QUESTION, False).reason == "consent_required"
    assert service.respond(QUESTION, True).reason == failure
    service.encoder = lambda: None
    assert service.respond(QUESTION, True).status == "unavailable"
