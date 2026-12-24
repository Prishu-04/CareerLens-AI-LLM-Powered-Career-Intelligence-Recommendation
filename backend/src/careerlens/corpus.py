"""Offline synthetic v1. Nothing in this module reads external data."""

import argparse
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from random import Random

SEED = 27041
VERSION = "synthetic-v1"
LICENSE = "LicenseRef-CareerLens-Synthetic-Internal"
ATTRIBUTION = "CareerLens synthetic generator v1; internal fixtures only"
FAMILIES = (
    ("Backend", "Build payment services with", "Python SQL FastAPI PostgreSQL OpenAPI"),
    ("Interface", "Prototype accessible dashboards using", "TypeScript React CSS WCAG HTML"),
    ("Analytics", "Explore transit delays through", "Pandas Tableau Excel Statistics DuckDB"),
    ("Operations", "Maintain release pipelines via", "Linux Docker Kubernetes Terraform Grafana"),
    ("Design", "Sketch onboarding flows in", "Figma Sketch Wireframing Prototyping Typography"),
    ("Quality", "Check checkout regressions with", "Playwright Selenium Pytest JUnit Cypress"),
    ("Mobile", "Ship offline maps using", "Swift Kotlin Flutter Dart Android"),
    ("Research", "Study reader behavior using", "Interviews Surveys Sampling Usability Synthesis"),
    ("Streaming", "Process sensor events with", "Kafka Flink Spark Scala Avro"),
    ("Embedded", "Debug power controllers via", "Rust RTOS ARM UART Firmware"),
)


def encoded(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def fingerprint(value: object) -> str:
    return sha256(encoded(value)).hexdigest()


@dataclass(frozen=True)
class Record:
    id: str
    kind: str
    family: str
    lineage: str
    day: str
    body: str
    company: str = ""
    skills: tuple[str, ...] = ()
    title: str = ""
    license: str = LICENSE
    attribution: str = ATTRIBUTION
    synthetic: bool = True
    seed: int = SEED
    version: str = VERSION

    @property
    def split(self) -> str:
        return "train" if self.day < "2022" else "val" if self.day < "2024" else "test"

    def reason(self) -> str | None:
        if not self.synthetic or self.license != LICENSE or self.attribution != ATTRIBUTION:
            return "unapproved_source"
        if not self.body.strip() or any(x in self.body for x in ("\x00", "@", "://", "<", ">")):
            return "invalid_text"
        if self.kind not in {
            "company",
            "role",
            "skill",
            "review",
            "guide",
            "profile",
            "example",
            "question",
        }:
            return "unknown_kind"
        return None


def generate() -> list[Record]:
    rng = Random(SEED)
    records = []
    for group, (family, template, vocabulary) in enumerate(FAMILIES):
        skills = vocabulary.split()
        choices = list(permutations(skills, 3))
        rng.shuffle(choices)

        def add(
            kind: str,
            index: int,
            body: str,
            company: str = "",
            tags: tuple[str, ...] = (),
            title: str = "",
            family: str = family,
            group: int = group,
        ) -> str:
            rid = f"{family}-{kind}-{index:02}"
            day = date(2016 + group, 1, 1) + timedelta(days=index)
            records.append(
                Record(
                    rid,
                    kind,
                    family,
                    f"{family}:{kind}",
                    day.isoformat(),
                    body,
                    company,
                    tags,
                    title,
                )
            )
            return rid

        for i, skill in enumerate(skills):
            add("skill", i, skill, title=skill.lower() + " skills")
        companies = [add("company", i, f"Fictional {family} Lab {i}") for i in range(2)]
        for i, tags in enumerate(choices[:30]):
            title = f"{tags[0]} {family} " + ("Associate", "Specialist", "Engineer")[i % 3]
            add(
                "role",
                i,
                f"{template} {tags[0]} and {tags[1]}. Prefer {tags[2]}.",
                companies[i % 2],
                tags,
                title,
            )
        for i in range(50):
            tone = ("clear", "confusing", "routine")[i % 3]
            topic = ("planning", "handover", "coaching", "documentation", "scheduling")[i // 10]
            add(
                "review",
                i,
                f"{family} {skills[i % 5]} team: {tone} {topic} at {companies[i % 2]}.",
                companies[i % 2],
            )
        for i in range(10):
            pair = choices[i + 30][:2]
            add("profile", i, f"{family} portfolio: {pair[0]}, {pair[1]}.", tags=pair)
            add(
                "question",
                i,
                f"Which {family} guide covers {skills[i % 5]}?"
                if i < 5
                else f"What is the guaranteed salary for {skills[i % 5]} in {family}?",
            )
        for i, skill in enumerate(skills):
            add("guide", i, f"{family}: {template} {skill}. Document one tradeoff and a check.")
            add("example", i, f"My {family} project used {skill} for a prototype.", tags=(skill,))
    return records


def check(rows: list[Record]) -> None:
    seen: dict[tuple[str, str], str] = {}
    tokens: dict[str, list[tuple[str, set[str]]]] = {}
    vocabulary = {r.body: r.split for r in rows if r.kind == "skill"}
    ids = {r.id: r.split for r in rows}
    if len(ids) != len(rows) or set(ids.values()) != {"train", "val", "test"}:
        raise ValueError("duplicate ID or missing partition")
    for r in rows:
        if any(vocabulary.get(skill) != r.split for skill in r.skills):
            raise ValueError("unknown skill or vocabulary leakage")
        words = set(re.findall(r"[a-z]+", r.body.lower()))
        for split, other in tokens.setdefault(r.kind, []):
            if split != r.split and len(words & other) >= 0.85 * len(words | other):
                raise ValueError("near duplicate across partitions")
        tokens[r.kind].append((r.split, words))
        if r.reason() or (r.company and ids.get(r.company) != r.split):
            raise ValueError("invalid record or company leakage")
        keys = [
            ("family", r.family),
            ("lineage", r.lineage),
            ("text", re.sub(r"\W+|\d+", "", r.body.casefold())),
        ]
        if r.kind == "role":
            keys.extend([("title", r.title.casefold()), ("skills", str(sorted(r.skills)))])
        for key in keys:
            if seen.setdefault(key, r.split) != r.split:
                raise ValueError("split leakage")


def reserved(rows: list[Record]) -> list[dict[str, object]]:
    labels: list[dict[str, object]] = []
    for r in rows:
        index = int(r.id.split("-")[-1])
        if r.kind == "profile":
            for role in rows:
                if role.kind == "role" and r.family == role.family:
                    labels.append(
                        dict(id=r.id, role=role.id, grade=len(set(r.skills) & set(role.skills)))
                    )
        if r.kind == "question":
            labels.append(
                dict(id=r.id, source=f"{r.family}-guide-{index:02}" if index < 5 else None)
            )
        if r.kind == "example":
            start = r.body.index(r.skills[0])
            labels.append(dict(id=r.id, span=[start, start + len(r.skills[0])]))
        if r.kind == "review":
            labels.append(dict(id=r.id, tone=("positive", "negative", "neutral")[index % 3]))
    return labels


def snapshots(rows: list[Record]) -> dict[str, bytes]:
    check(rows)
    files = {}
    for split in ("train", "val", "test"):
        subset = [r for r in rows if r.split == split]
        files[split + ".ids"] = "".join(r.id + "\n" for r in subset).encode()
        files[split + ".labels.jsonl"] = b"".join(
            encoded(item) + b"\n" for item in reserved(subset)
        )
    files["records.jsonl"] = b"".join(encoded(asdict(r)) + b"\n" for r in rows)
    files["manifest.jsonl"] = b"".join(
        encoded(
            dict(
                id=r.id,
                uri="synthetic://" + r.id,
                lineage=r.lineage,
                group=r.family,
                split=r.split,
                effective=r.day,
                seed=SEED,
                version=VERSION,
                synthetic=True,
                license=r.license,
                attribution=r.attribution,
                raw=fingerprint(asdict(r)),
                processed=fingerprint(r.body.strip()),
            )
        )
        + b"\n"
        for r in rows
    )
    summary = dict(
        counts=Counter(r.kind for r in rows),
        seed=SEED,
        version=VERSION,
        hashes={k: sha256(v).hexdigest() for k, v in files.items()},
    )
    files["manifest.json"] = json.dumps(summary, sort_keys=True, indent=2).encode() + b"\n"
    return files


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    folder = Path("data") / VERSION
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in snapshots(generate()).items():
        path = folder / name
        if args.write and not path.exists():
            with path.open("xb") as out:
                out.write(content)
        if path.read_bytes() != content:
            raise ValueError(f"Frozen dataset changed: {name}")
    print("Verified synthetic-v1 manifests, partitions and reserved label hashes")


if __name__ == "__main__":
    main()
