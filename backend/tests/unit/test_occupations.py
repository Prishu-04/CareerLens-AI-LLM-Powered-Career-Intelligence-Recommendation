"""Small offline checks for the O*NET import and held-out ranking protocol."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest

spec = spec_from_file_location(
    "occupations", Path(__file__).parents[2] / "scripts" / "occupations.py"
)
assert spec and spec.loader
pipeline = module_from_spec(spec)
spec.loader.exec_module(pipeline)


def test_corrupt_cache_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "OUT", tmp_path)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw/occupation_data.csv").write_bytes(b"incomplete")
    with pytest.raises(ValueError, match="Unexpected"):
        pipeline.source("occupation_data")


def test_rating_filter_and_unique_keys(monkeypatch):
    code = "15-1252.00"
    occupations = {code: {"Title": "Software Developers"}}
    row = {
        pipeline.CODE: code,
        "Title": "Software Developers",
        "Scale ID": "IM",
        "Recommend Suppress": "N",
        "Element ID": "test",
        "Element Name": "Skill",
        "Data Value": "3.1",
        "Date": "01/2024",
        "Domain Source": "Analyst",
    }
    rows = [row, row | {"Recommend Suppress": "Y"}, row | {"Scale ID": "LV"}]
    monkeypatch.setattr(pipeline, "DOMAINS", ("essential_skills",))
    monkeypatch.setattr(pipeline, "source", lambda _: rows)
    assert [r[-1] for r in pipeline.ratings(occupations)] == ["test"]
    rows.append(row)
    with pytest.raises(ValueError, match="Duplicate"):
        list(pipeline.ratings(occupations))


def test_ranking_excludes_self_and_separates_queries():
    codes = ["11-0000.00", "15-0000.00", "25-0000.00"]
    labels = {code: {codes[0]: 2} for code in codes[1:]}
    result, neighbors = pipeline.evaluate(codes, labels, {"hybrid": np.eye(3)})
    assert all(code not in neighbors[code] for code in codes)
    assert set(result["hybrid"]) == {"validation", "test"}
    assert all(s["queries"] == 1 and s["ndcg10"] == 1 for s in result["hybrid"].values())
