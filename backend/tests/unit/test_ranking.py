import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copytree, ignore_patterns

import pytest

from careerlens.adapters.outbound.minilm import validate
from careerlens.adapters.outbound.ranker import load_model
from careerlens.application.use_cases.rank import KEYWORD, rank
from careerlens.corpus import encoded
from careerlens.domain.ranking import (
    EMBEDDING,
    Requirement,
    RoleCard,
    combine,
    demo_profile,
    features,
    fit_idf,
    fuse,
    gap,
)
from careerlens.domain.resume import ProfileView
from careerlens.train import DATA, card, locked, metrics

ROLE = RoleCard(
    "a",
    "Backend",
    "Backend",
    "FastAPI SQL Python",
    None,
    {},
    [Requirement(s, s, i < 2, s, s) for i, s in enumerate(["fastapi", "sql", "python", "docker"])],
    "source",
    "v1",
    "demo://a",
    True,
)
ARTIFACT = Path("ranking/ranker.json")


def test_evidence_and_normalization():
    profile = demo_profile()
    g = gap(profile, ROLE)
    assert g.matched == ["fastapi"] and g.self_reported_missing == ["sql"]
    assert g.not_evidenced == ["docker", "python"] and g.self_reported_only == ["python"]
    f = features(profile, ROLE, {}, -0.2)
    assert f["semantic"] == 0 and f["required"] == 0.5 and f["preferred"] == 0
    assert features(profile, replace(ROLE, skills=[]), {}, None)["required"] is None
    assert combine({"x": None, "y": 1}, {"x": 0.7, "y": 0.3}) == {"y": 1}
    assert combine({"x": None}, {"x": 1}) == {}


@pytest.mark.parametrize(
    "field,value", [("work_mode", "remote"), ("location", "Delhi"), ("experience", "entry")]
)
def test_filter_before_scoring(field, value):
    p = replace(demo_profile(), preferences={field: value})
    yes = replace(ROLE, role_id="yes", constraints={field: value.lower()})
    no = replace(ROLE, role_id="no", constraints={field: "other"})
    result = rank(p, [ROLE, yes, no], KEYWORD, ["no", "a", "yes"], {"no": 1, "a": 1, "yes": 0}, 5)
    assert [r.role.role_id for r in result] == ["yes"]
    assert result[0].matched_constraints == [field]
    assert rank(p, [ROLE], KEYWORD, ["a"], {}, 2) == []


def test_empty_cold_duplicates_and_ties():
    assert fuse(["a", "b", "b"], ["b", "a"]) == ["a", "b"]
    p = ProfileView(1, {}, {}, [])
    b = replace(ROLE, role_id="b")
    cold = rank(p, [b, ROLE, b], KEYWORD, [], {}, 5)
    assert cold == rank(p, [ROLE, b], KEYWORD, [], {}, 5)
    assert [r.role.role_id for r in cold] == ["a", "b"]
    assert all(r.relevance_score == 0 and len(r.unknown_constraints) == 3 for r in cold)
    assert rank(demo_profile(), [ROLE], KEYWORD, [], {}, 1) == []


def test_optional_reranker_only_orders_shortlist():
    class Reverse:
        def order(self, query, candidates):
            self.seen = [r.role_id for r in candidates]
            return list(reversed(self.seen))

    reranker = Reverse()
    a = replace(ROLE, role_id="a")
    b = replace(ROLE, role_id="b")
    results = rank(demo_profile(), [a, b], KEYWORD, ["a", "b"], {}, 2, reranker)
    assert reranker.seen == ["a", "b"]
    assert [r.role.role_id for r in results] == ["b", "a"]


def test_unavailable_reranker_is_ignored():
    class Bad:
        def order(self, query, candidates):
            raise TimeoutError

    assert rank(demo_profile(), [ROLE], KEYWORD, ["a"], {}, 1, Bad())[0].role == ROLE


def test_metrics():
    assert metrics(["a"], {"a": 2}) == {"precision5": 0.2, "ndcg10": 1, "recall10": 1}
    assert metrics(["a"], {"a": 2, "b": 2})["recall10"] == 0.5
    assert metrics(["b", "a"], {"a": 2, "b": 0})["ndcg10"] == pytest.approx(0.63093)
    assert metrics([], {"a": 0})["ndcg10"] == 0
    with pytest.raises(ValueError):
        metrics(["a", "a"], {"a": 2})


def test_split_lock_and_idf_without_test_labels(tmp_path):
    model = load_model(ARTIFACT)
    folder = copytree(DATA, tmp_path / "data", ignore=ignore_patterns("test.labels.jsonl"))
    rows, train, val = locked(folder, model.manifest)
    assert len(train) == 60 and len(val) == 20 and train.keys().isdisjoint(val)
    assert {r.split for r in rows.values()} == {"train", "val"}
    assert model.idf == fit_idf(
        [card(r).document for r in rows.values() if r.kind == "role" and r.split == "train"]
    )
    (folder / "train.ids").write_bytes((folder / "val.ids").read_bytes())
    with pytest.raises(ValueError, match="Frozen split"):
        locked(folder, model.manifest)


def test_incompatible_files_and_vectors(tmp_path):
    for v, version in [
        ([1.0], "old"),
        ([1.0], EMBEDDING),
        ([0.0] * 384, EMBEDDING),
        ([1.0] + [0.0] * 383, "old"),
    ]:
        with pytest.raises(ValueError):
            validate(v, version)
    data = json.loads(ARTIFACT.read_bytes())
    data["run"]["embedding"] = "other"
    data["sha256"] = sha256(encoded(data["run"])).hexdigest()
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        load_model(path)
