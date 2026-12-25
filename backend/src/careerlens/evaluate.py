"""Evaluate frozen ranking systems once on the immutable synthetic test split."""

import csv
import json
import math
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean
from typing import Any

from careerlens.adapters.outbound.minilm import MiniLM
from careerlens.corpus import Record, encoded, generate, snapshots
from careerlens.domain.ranking import (
    Weights,
    combine,
    features,
    fit_idf,
    query_text,
)
from careerlens.domain.resume import ProfileView
from careerlens.train import DATA, OUTPUT, card, metrics

RESULTS = Path("evaluation")


def verified_data() -> tuple[dict[str, Record], dict[str, dict[str, int]]]:
    """Verify every frozen byte before loading test labels for scoring."""
    expected = snapshots(generate())
    for name, content in expected.items():
        if (DATA / name).read_bytes() != content:
            raise ValueError(f"Frozen dataset integrity failure: {name}")
    manifest_hash = sha256((DATA / "manifest.json").read_bytes()).hexdigest()
    artifact = json.loads((OUTPUT / "ranker.json").read_bytes())
    run = artifact["run"]
    if (
        manifest_hash != run["parameters"]["manifest"]
        or sha256(encoded(run)).hexdigest() != artifact["sha256"]
    ):
        raise ValueError("Frozen ranking artifact does not match the verified dataset")
    rows = {
        r.id: r
        for r in (
            Record(**json.loads(s))
            for s in expected["records.jsonl"].decode().splitlines()
        )
    }
    test_ids = expected["test.ids"].decode().splitlines()
    if test_ids != [r.id for r in rows.values() if r.split == "test"]:
        raise ValueError("Test split membership mismatch")
    labels: dict[str, dict[str, int]] = {}
    for line in expected["test.labels.jsonl"].decode().splitlines():
        item = json.loads(line)
        if "grade" not in item:
            continue
        profile, role = rows[item["id"]], rows[item["role"]]
        if (
            profile.split != "test"
            or role.split != "test"
            or profile.kind != "profile"
            or role.kind != "role"
            or profile.family != role.family
            or item["grade"] not in (0, 1, 2)
        ):
            raise ValueError("Invalid grouped test judgment")
        labels.setdefault(profile.id, {})[role.id] = item["grade"]
    if not labels or any(len(group) != 30 for group in labels.values()):
        raise ValueError("Incomplete held-out query groups")
    return rows, labels


def bootstrap(values: list[float], seed: int) -> list[float]:
    rng = Random(seed)
    estimates = sorted(mean(rng.choices(values, k=len(values))) for _ in range(5000))
    return [estimates[124], estimates[4874]]


def main() -> None:
    rows, labels = verified_data()
    artifact = json.loads((OUTPUT / "ranker.json").read_bytes())
    run: dict[str, Any] = artifact["run"]
    train_roles = [
        card(r).document for r in rows.values() if r.kind == "role" and r.split == "train"
    ]
    idf = fit_idf(train_roles)
    profiles = {
        pid: ProfileView(1, {}, {}, [skill.lower() for skill in rows[pid].skills])
        for pid in labels
    }
    roles = {
        rid: card(row)
        for rid, row in rows.items()
        if row.kind == "role" and row.split == "test"
    }
    documents = {pid: query_text(profile) for pid, profile in profiles.items()}
    documents.update({rid: role.document for rid, role in roles.items()})
    vectors = dict(zip(documents, MiniLM().encode(list(documents.values())), strict=True))
    per_query: list[dict[str, Any]] = []
    orders_by_query: dict[tuple[str, str], list[str]] = {}
    systems: dict[str, Weights] = {
        "tfidf": run["parameters"]["b0"],
        "semantic": run["parameters"]["b1"],
        "hybrid": run["weights"],
    }
    for pid, grades in labels.items():
        values = {
            rid: features(profiles[pid], role, idf, math.sumprod(vectors[pid], vectors[rid]))
            for rid, role in roles.items()
            if role.family == rows[pid].family
        }
        for system, weights in systems.items():
            order = sorted(
                values,
                key=lambda rid: (-sum(combine(values[rid], weights).values()), rid),
            )
            orders_by_query[(pid, system)] = order
            per_query.append(
                {
                    "profile_id": pid,
                    "family": rows[pid].family,
                    "system": system,
                    **metrics(order, grades),
                }
            )

    metrics_names = ("precision5", "recall10", "ndcg10")
    aggregate: dict[str, Any] = {}
    for system in systems:
        selected = [r for r in per_query if r["system"] == system]
        aggregate[system] = {
            metric: {
                "mean": mean(r[metric] for r in selected),
                "denominator_profiles": len(selected),
                "bootstrap_95_ci": bootstrap([r[metric] for r in selected], 27041),
            }
            for metric in metrics_names
        }
        aggregate[system]["coverage10"] = {
            "mean_distinct_role_fraction": len(
                {
                    rid
                    for pid, grades in labels.items()
                    for rid in sorted(
                        grades,
                        key=lambda x: (
                            -sum(
                                combine(
                                    features(
                                        profiles[pid],
                                        roles[x],
                                        idf,
                                        math.sumprod(vectors[pid], vectors[x]),
                                    ),
                                    systems[system],
                                ).values()
                            ),
                            x,
                        ),
                    )[:10]
                }
            )
            / len({rid for group in labels.values() for rid in group}),
            "denominator_distinct_test_roles": len(
                {rid for group in labels.values() for rid in group}
            ),
        }
    families = sorted({r["family"] for r in per_query})
    breakdown = {
        family: {
            system: {
                metric: mean(
                    r[metric]
                    for r in per_query
                    if r["family"] == family and r["system"] == system
                )
                for metric in metrics_names
            }
            for system in systems
        }
        for family in families
    }
    sample_errors: dict[str, list[dict[str, Any]]] = {}
    for system in systems:
        sample_errors[system] = []
        for item in per_query:
            if item["system"] != system or (
                item["precision5"] == 1 and item["recall10"] == 1 and item["ndcg10"] == 1
            ):
                continue
            pid = item["profile_id"]
            order = orders_by_query[(pid, system)]
            sample_errors[system].append(
                {
                    "profile_id": pid,
                    "family": item["family"],
                    "metrics": {name: item[name] for name in metrics_names},
                    "relevant_grade2_missed_at_10": [
                        rid
                        for rid, grade in labels[pid].items()
                        if grade == 2 and rid not in order[:10]
                    ],
                    "top10_role_ids": order[:10],
                }
            )
            if len(sample_errors[system]) == 10:
                break
    digest = artifact["sha256"]
    report = {
        "protocol": "phase10-frozen-test-v1",
        "dataset": "synthetic-v1",
        "synthetic_only": True,
        "data_manifest_sha256": sha256((DATA / "manifest.json").read_bytes()).hexdigest(),
        "training_run_sha256": digest,
        "split": "test",
        "split_sha256": sha256((DATA / "test.ids").read_bytes()).hexdigest(),
        "profile_groups": len(labels),
        "judgments": sum(map(len, labels.values())),
        "held_out_families": families,
        "parameters_frozen_from_validation": {name: systems[name] for name in systems},
        "training_fit": (
            "IDF fit on train role documents only; hybrid weights selected on validation only"
        ),
        "embedding": run["embedding"],
        "embedding_revision": run["revision"],
        "metrics": aggregate,
        "family_breakdown": breakdown,
        "sample_errors": sample_errors,
        "limitations": [
            (
                "All records and judgments are generated internally and carry "
                "LicenseRef-CareerLens-Synthetic-Internal."
            ),
            (
                "Only two entire families are held out; this is not a real applicant "
                "or full-catalog estimate."
            ),
            (
                "Relevance grades are generated from skill overlap, so ranking "
                "features and labels are not independent."
            ),
            (
                "Bootstrap intervals resample profile groups and do not represent "
                "population uncertainty."
            ),
            "No learned ranker has independent judgments; B2 remains blocked.",
        ],
    }
    RESULTS.mkdir(exist_ok=True)
    stem = f"phase10-{digest[:12]}"
    (RESULTS / f"{stem}.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
    with (RESULTS / f"{stem}.csv").open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=["profile_id", "family", "system", *metrics_names])
        writer.writeheader()
        writer.writerows(per_query)
    print(json.dumps({"run": stem, "metrics": aggregate}, indent=2))


if __name__ == "__main__":
    main()
