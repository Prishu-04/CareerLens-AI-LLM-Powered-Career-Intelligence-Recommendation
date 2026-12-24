"""Fit IDF on train only; select hybrid weights on validation only."""

import argparse
import json
import math
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean
from typing import Any

from careerlens.adapters.outbound.minilm import FILES, REVISION, ROOT, MiniLM, verify
from careerlens.corpus import Record, check, encoded
from careerlens.domain.ranking import (
    DIMENSION,
    EMBEDDING,
    VERSION,
    Requirement,
    RoleCard,
    Weights,
    combine,
    features,
    fit_idf,
    query_text,
)
from careerlens.domain.resume import ProfileView

DATA = Path("data/synthetic-v1")
OUTPUT = Path("ranking")
type Labels = dict[str, dict[str, int]]


def locked(folder: Path, expected: str) -> tuple[dict[str, Record], Labels, Labels]:
    data = (folder / "manifest.json").read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("Dataset manifest drift")
    hashes = json.loads(data)["hashes"]

    def lines(name: str) -> list[str]:
        raw = (folder / name).read_bytes()
        if sha256(raw).hexdigest() != hashes[name]:
            raise ValueError(f"Frozen split mismatch: {name}")
        return raw.decode().splitlines()

    rows = [Record(**json.loads(s)) for s in lines("records.jsonl")]
    check(rows)
    for split in ("train", "val", "test"):
        if lines(split + ".ids") != [r.id for r in rows if r.split == split]:
            raise ValueError("Split membership changed")
    allowed = {r.id: r for r in rows if r.split != "test"}

    def labels(split: str) -> Labels:
        result: Labels = defaultdict(dict)
        for line in lines(split + ".labels.jsonl"):
            item = json.loads(line)
            if "grade" not in item:
                continue
            p, r = allowed[item["id"]], allowed[item["role"]]
            if (
                p.split != split
                or r.split != split
                or p.kind != "profile"
                or r.kind != "role"
                or p.family != r.family
                or r.id in result[p.id]
                or item["grade"] not in (0, 1, 2)
            ):
                raise ValueError("Invalid grouped judgments")
            result[p.id][r.id] = item["grade"]
        if not result or any(len(group) != 30 for group in result.values()):
            raise ValueError("Incomplete query groups")
        return result

    return allowed, labels("train"), labels("val")


def metrics(order: list[str], grades: dict[str, int]) -> Weights:
    if len(order) != len(set(order)):
        raise ValueError("Duplicate ranking")

    def dcg(values: list[int]) -> float:
        return float(sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(values[:10])))

    ideal = dcg(sorted(grades.values(), reverse=True))
    actual = [grades.get(r, 0) for r in order]
    relevant = sum(g == 2 for g in grades.values())
    return {
        "precision5": sum(g == 2 for g in actual[:5]) / 5,
        "recall10": sum(g == 2 for g in actual[:10]) / relevant if relevant else 0.0,
        "ndcg10": dcg(actual) / ideal if ideal else 0.0,
    }


def card(r: Record) -> RoleCard:
    return RoleCard(
        r.id,
        r.title,
        r.family,
        r.body,
        r.company,
        {},
        [Requirement(t, t.lower(), i < 2, t, r.id) for i, t in enumerate(r.skills)],
        r.id,
        r.version,
        "synthetic://" + r.id,
        True,
    )


def train(config: dict[str, Any], model: MiniLM) -> dict[str, Any]:
    records, training, validation = locked(DATA, config["manifest"])
    roles = {r.id: card(r) for r in records.values() if r.kind == "role"}
    idf = fit_idf([r.document for rid, r in roles.items() if records[rid].split == "train"])
    profiles = {
        p: ProfileView(1, {}, {}, [s.lower() for s in records[p].skills]) for p in validation
    }
    docs = {rid: role.document for rid, role in roles.items() if records[rid].split == "val"}
    docs.update({p: query_text(v) for p, v in profiles.items()})
    vectors = dict(zip(docs, model.encode(list(docs.values())), strict=True))
    values = {
        p: {
            rid: features(profiles[p], roles[rid], idf, math.sumprod(vectors[p], vectors[rid]))
            for rid in group
        }
        for p, group in validation.items()
    }

    def evaluate(weights: Weights, family: str = "", cold: bool = False) -> Weights:
        rows = []
        seen: set[str] = set()
        available: set[str] = set()
        for pid, group in validation.items():
            if family and records[pid].family != family:
                continue
            scores = {
                rid: round(sum(combine(f, weights).values()), 8) for rid, f in values[pid].items()
            }
            order = sorted(group) if cold else sorted(group, key=lambda rid: (-scores[rid], rid))
            seen.update(order[:10])
            available.update(group)
            rows.append(metrics(order, group))
        result = {k: round(mean(r[k] for r in rows), 8) for k in rows[0]}
        result["coverage10"] = round(len(seen) / len(available), 8)
        return result

    trials = [evaluate(w) for w in config["grid"]]
    best = max(range(len(trials)), key=lambda i: trials[i]["ndcg10"])
    systems = {"B0": config["b0"], "B1": config["b1"], "B3": config["grid"][best]}
    return dict(
        version=VERSION,
        embedding=EMBEDDING,
        dimension=DIMENSION,
        revision=REVISION,
        files=FILES,
        parameters=config,
        idf=idf,
        weights=config["grid"][best],
        selected=best,
        train_queries=len(training),
        validation_queries=len(validation),
        validation_trials=trials,
        families={
            family: {name: evaluate(w, family) for name, w in systems.items()}
            for family in sorted({records[p].family for p in validation})
        },
        masked_cold_start=evaluate({}, cold=True),
        validation=dict(B0=evaluate(config["b0"]), B1=evaluate(config["b1"]), B3=trials[best]),
        B2="blocked: overlap-generated labels only; no independent approved judgments",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fetch", action="store_true", help="Download pinned public MiniLM files if absent"
    )
    args = parser.parse_args()
    config = json.loads((OUTPUT / "config.json").read_bytes())
    verify(ROOT, args.fetch)
    run = train(config, MiniLM())
    digest = sha256(encoded(run)).hexdigest()
    artifact = json.dumps(dict(sha256=digest, run=run), sort_keys=True, indent=2) + "\n"
    path = Path("artifacts/runs") / digest
    path.mkdir(parents=True, exist_ok=True)
    for target in (path / "run.json", OUTPUT / "ranker.json"):
        target.write_bytes(artifact.encode())
    print(digest, run["validation"], run["B2"])


if __name__ == "__main__":
    main()
