from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

from careerlens.adapters.outbound.storage import LocalObjects
from careerlens.composition import build_app
from careerlens.config import Settings
from careerlens.corpus import VERSION, check, generate, snapshots


def test_frozen_synthetic_snapshot_and_negative_controls():
    rows = generate()
    for name, data in snapshots(rows).items():
        assert (Path("data") / VERSION / name).read_bytes() == data
    for changed in (
        dict(day="2025-01-01"),
        dict(id=rows[1].id),
        dict(body=rows[-1].body),
        dict(lineage=rows[-1].lineage),
        dict(license=""),
    ):
        with pytest.raises(ValueError):
            check([replace(rows[0], **changed), *rows[1:]])


def test_object_isolation(tmp_path):
    objects = LocalObjects(str(tmp_path))
    owner = uuid4()
    key = objects.put(owner, b"synthetic")
    assert objects.read(owner, key) == b"synthetic"
    with pytest.raises(FileNotFoundError):
        objects.read(uuid4(), key)
    objects.delete(owner, key)
    with pytest.raises(FileNotFoundError):
        objects.read(owner, key)


def test_identity_boundary_and_contract():
    with pytest.raises(ValueError):
        Settings(local_dev_identity_enabled=True, app_origin="https://host.invalid")
    schema = build_app(Settings(app_env="test")).openapi()
    assert schema["components"]["securitySchemes"]["APIKeyCookie"]["in"] == "cookie"
    route = schema["paths"]["/api/v1/jobs/test"]["post"]
    assert route["security"] and "202" in route["responses"]
    assert {p["name"].lower() for p in route["parameters"]} == {
        "x-csrf-token",
        "origin",
        "idempotency-key",
    }
