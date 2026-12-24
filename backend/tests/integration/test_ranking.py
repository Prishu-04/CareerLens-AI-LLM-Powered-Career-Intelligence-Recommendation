from sqlalchemy import text

from careerlens.adapters.outbound.catalog import full_text, index_roles, semantic
from careerlens.adapters.outbound.extraction_job import run_extraction
from careerlens.adapters.outbound.recommendations import SqlRecommendations
from careerlens.domain.ranking import EMBEDDING
from tests.integration.test_resume import PROFILE, UPLOADS, engine, workspace  # noqa: F401

API = "/api/v1"
POST = API + "/recommendations"


class FixtureEncoder:
    version = EMBEDDING

    def encode(self, texts):
        return [
            [1.0, 0.0] + [0.0] * 382 if "Backend" in s else [0.0, 1.0] + [0.0] * 382 for s in texts
        ]


def test_real_sql_retrieval_and_fallback(engine, tmp_path):  # noqa: F811
    encoder = FixtureEncoder()
    with engine.connect() as db:
        assert index_roles(db, encoder) == 300
        other = db.scalar(text("select id from roles where family!='Backend' order by id limit 1"))
        ids = ["Backend-role-02", other]
        assert full_text(db, "Backend", ids) == ids[:1]
        v = encoder.encode(["Backend"])[0]
        assert semantic(db, v, EMBEDDING, ids) == {ids[0]: 1, ids[1]: 0}
        db.execute(text("update roles set title='changed' where id=:r"), dict(r=ids[0]))
        assert ids[0] not in semantic(db, v, EMBEDDING, ids)
    service = SqlRecommendations(engine, tmp_path / "missing")
    result = service.recommend(None, 3)
    assert result.fallback == "ranker_unavailable" and result.results
    assert all(r.components["semantic"] is None for r in result.results)
    encoder.version = "incompatible"
    degraded = SqlRecommendations(engine, encoder=lambda: encoder).recommend(None, 3)
    assert degraded.fallback == "encoder_unavailable" and degraded.results
    assert all(r.components["semantic"] is None for r in degraded.results)


def test_guest_catalog_and_privacy(engine, workspace):  # noqa: F811
    guest, _, _ = workspace
    guest.cookies.clear()
    roles = guest.get(API + "/roles?q=SQL&skill=python&family=Backend&limit=3").json()
    assert len(roles) == 3 and all(r["family"] == "Backend" for r in roles)
    assert guest.get(API + "/roles/" + roles[0]["role_id"]).json() == roles[0]
    assert guest.get(API + "/roles/absent").status_code == 404
    assert guest.post(POST, json={}).status_code == 401
    demo = API + "/demo/recommendations"
    assert guest.post(demo, json={}).status_code == 422
    with engine.connect() as db:
        count = text("select count(*) from recommendations")
        before = db.scalar(count)
        data = guest.post(demo, json={"synthetic": True, "limit": 2}).json()
        assert data["synthetic_guest"] and len(data["results"]) == 2
        first = data["results"][0]
        assert first["recommendation_id"] is None and db.scalar(count) == before
        params = {"synthetic": "true", "role_id": first["role"]["role_id"]}
        assert guest.get(API + "/demo/skill-gap", params=params).json() == first["gap"]


def test_student_confirm_save_owner_and_invalidate(engine, workspace):  # noqa: F811
    student, other, objects = workspace
    assert student.post(POST, json={}, headers={"X-CSRF-Token": "bad"}).status_code == 403
    upload = student.post(UPLOADS, json={"text": "Built SQL skills"}).json()
    url = UPLOADS + "/" + upload["id"]
    assert student.post(url + "/extract").status_code == 202 and run_extraction(engine, objects)
    (claim,) = student.get(url + "/claims").json()
    assert student.post(POST, json={"limit": 1}).json()["fallback"] == "cold_start"
    choice = {"version": 1, "decisions": {claim["id"]: "confirmed"}}
    assert student.put(PROFILE + "/claims", json=choice).status_code == 200
    data = student.post(POST, json={"limit": 1}).json()
    item = data["results"][0]
    assert item["gap"]["matched"] == ["sql"] and item["role"]["source_id"] in item["explanation"]
    rid = item["role"]["role_id"]
    assert student.get(API + "/roles/" + rid + "/skill-gap").json() == item["gap"]
    assert student.get(API + "/skill-gap?role_id=" + rid).json() == item["gap"]
    saved = POST + "/" + item["recommendation_id"]
    assert student.get(saved).json() == data and other.get(saved).status_code == 404
    assert student.delete(url).status_code == 204 and student.get(saved).status_code == 404
    version = student.get(PROFILE).json()["version"]
    edit = {"version": version, "preferences": {"experience": "entry"}, "reports": {}}
    assert student.put(PROFILE, json=edit).status_code == 200
    empty = student.post(POST, json={}).json()
    assert empty["results"] == [] and empty["excluded_by_constraints"] == 300
