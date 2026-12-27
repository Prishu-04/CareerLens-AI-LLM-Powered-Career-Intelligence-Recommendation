"""Build a separate US occupation catalog and evaluate related-occupation retrieval."""

import csv
import io
import json
import math
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler

from careerlens.adapters.outbound.minilm import REVISION, ROOT, MiniLM, verify
from careerlens.domain.ranking import tokens
from careerlens.train import metrics

BASE = "https://www.onetcenter.org/dl_files/database/db_31_1_csv/"
OUT = Path("artifacts/occupations")
CODE = "O*NET-SOC Code"
DOMAINS = ("essential_skills", "transferable_skills", "knowledge", "abilities")
HASHES = {
    "occupation_data": "a09eae1d6609686e44e05b7290993a1c8b523d8ca224bc0eedc194c855c3ee02",
    "related_occupations": "fc2a719a21dbd3805ddfb6d510c013c9e0c366b46273701b88c683a50ef3fe6b",
    "essential_skills": "68c4d31d8c55077238395dca40cc4e6d32e6a608b5474bb8264b1f98ae415bd7",
    "transferable_skills": "f17d0419e818a3bf2f55076510c76c4aef01cc8f5aee2670d2f44f6f44ac60f7",
    "knowledge": "88092e17d16096cdebe292fee4389deb460edda24ae8b4637212c69c71562f55",
    "abilities": "7e9cd79791ce6014e1d26d0a449ae5b1e7aa7ef52d39b3934c3bb8d438104b88",
}


def partition(code: str) -> str:
    if code[:2] in {"15", "19", "29", "47"}:
        return "test"
    if code[:2] in {"13", "17", "25", "51"}:
        return "validation"
    return "train"


def source(name: str) -> Iterator[dict[str, str]]:
    path = OUT / "raw" / (name + ".csv")
    archive = OUT.parent / "onet31.zip"
    if archive.exists():
        with ZipFile(archive) as bundle:
            with bundle.open("db_31_1_csv/" + path.name) as member:
                data = member.read(32 * 1024**2)
    elif path.exists():
        data = path.read_bytes()
    else:
        with urlopen(BASE + path.name, timeout=120) as response:
            data = response.read(32 * 1024**2)
    if sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected O*NET source bytes: {name}")
    if not path.exists() and not archive.exists():
        path.write_bytes(data)
    return csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))


def ratings(
    occupations: Mapping[str, Mapping[str, str]],
) -> Iterator[tuple[str, str, str, str, float, str, str, str]]:
    seen = set()
    for domain in DOMAINS:
        for row in source(domain):
            if row["Scale ID"] != "IM" or row["Recommend Suppress"] != "N":
                continue
            code, element = row[CODE], row["Element ID"]
            score = float(row["Data Value"])
            if (code, element) in seen or not 1 <= score <= 5 or not element:
                raise ValueError("Duplicate or invalid importance record")
            if code not in occupations or occupations[code]["Title"] != row["Title"]:
                raise ValueError("Invalid occupation reference")
            seen.add((code, element))
            yield (
                code,
                element,
                domain,
                row["Element Name"],
                score,
                row["Date"],
                row["Domain Source"],
                partition(code),
            )


def write_json(path: Path, body: object) -> None:
    data = json.dumps(body, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes((data + "\n").encode())
    tmp.replace(path)


def fit(
    codes: list[str],
    docs: list[str],
    matrix: np.ndarray,
    targets: Mapping[str, Mapping[str, int]],
) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    train = np.array([partition(c) == "train" for c in codes])
    vectorizer = TfidfVectorizer(tokenizer=tokens, token_pattern=None, lowercase=False)
    vectorizer.fit([doc for doc, include in zip(docs, train, strict=True) if include])
    verify(ROOT, fetch=True)
    vectors = MiniLM().encode(docs)
    scaler = StandardScaler().fit(matrix[train])
    standardized = scaler.transform(matrix)
    signals = {
        "tfidf": cosine_similarity(vectorizer.transform(docs)),
        "semantic": cosine_similarity(vectors),
        "ratings": cosine_similarity(standardized),
    }
    # Exclude held-out occupations on BOTH ends, including reciprocal links.
    i, j = np.where(np.outer(train, train) & ~np.eye(len(codes), dtype=bool))
    x = np.column_stack([signal[i, j] for signal in signals.values()])
    y = np.array([targets[codes[a]].get(codes[b], 0) > 0 for a, b in zip(i, j, strict=True)])
    model = LogisticRegression(class_weight="balanced", max_iter=500).fit(x, y)
    if model.n_iter_[0] >= 500:
        raise RuntimeError("Ranker did not converge")
    weights = dict(zip(signals, model.coef_[0].tolist(), strict=True))
    signals["hybrid"] = sum(weights[k] * v for k, v in signals.items())
    return signals, {
        "weights": weights,
        "training_pairs": len(y),
        "positive_pairs": int(y.sum()),
        "intercept_omitted_for_ranking": model.intercept_[0].item(),
    }


def evaluate(
    codes: list[str],
    targets: Mapping[str, Mapping[str, int]],
    signals: Mapping[str, np.ndarray],
) -> tuple[dict[str, dict[str, dict[str, float | int]]], dict[str, list[str]]]:
    report, matches = {}, {}
    for name, scores in signals.items():
        groups = defaultdict(list)
        coverage = defaultdict(set)
        for i, code in enumerate(codes):
            order = [codes[j] for j in np.argsort(-scores[i], kind="stable") if j != i][:10]
            if name == "hybrid":
                matches[code] = order[:5]
            split = partition(code)
            if split != "train" and 2 in targets[code].values():
                groups[split].append(metrics(order, dict(targets[code])))
                coverage[split].update(order)
        report[name] = {
            split: dict(
                queries=len(rows),
                coverage10=len(coverage[split]) / len(codes),
                **{k: math.fsum(r[k] for r in rows) / len(rows) for k in rows[0]},
            )
            for split, rows in groups.items()
        }
    return report, matches


def main() -> None:
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    (OUT / "public").mkdir(exist_ok=True)
    occupations = {row[CODE]: row for row in source("occupation_data")}
    rows = sorted(ratings(occupations))
    if len(rows) <= 100000:
        raise ValueError("Insufficient distinct ratings")
    data = io.StringIO(newline="")
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(
        ["soc", "element_id", "domain", "element", "importance", "date", "source", "split"]
    )
    writer.writerows(rows)
    payload = data.getvalue().encode()
    values: defaultdict[str, dict[str, float]] = defaultdict(dict)
    skills: defaultdict[str, list[tuple[str, float]]] = defaultdict(list)
    for code, element, domain, name, score, *_ in rows:
        values[code][element] = score
        if domain.endswith("skills"):
            skills[code].append((name, score))
    codes = sorted(values)
    elements = sorted({row[1] for row in rows})
    matrix = np.array([[values[c].get(e, np.nan) for e in elements] for c in codes])
    # Missing/suppressed values carry no signal after train-only mean imputation.
    means = np.nanmean(matrix[[partition(c) == "train" for c in codes]], axis=0)
    matrix = np.where(np.isnan(matrix), means, matrix)
    targets: defaultdict[str, dict[str, int]] = defaultdict(dict)
    for row in source("related_occupations"):
        a, b = row[CODE], row["Related O*NET-SOC Code"]
        if a != b and a in values and b in values:
            targets[a][b] = 2 if row["Relatedness Tier"].startswith("Primary") else 1
    docs = [occupations[c]["Title"] + " " + occupations[c]["Description"] for c in codes]
    signals, model = fit(codes, docs, matrix, targets)
    scores, matches = evaluate(codes, targets, signals)
    catalog = {
        c: dict(
            title=occupations[c]["Title"],
            description=occupations[c]["Description"],
            skills=sorted(skills[c], key=lambda pair: -pair[1])[:6],
            matches=matches[c],
        )
        for c in codes
    }
    report = dict(
        source=BASE,
        sha256=HASHES,
        license="CC BY 4.0",
        encoder_revision=REVISION,
        ratings=len(rows),
        ratings_sha256=sha256(payload).hexdigest(),
        occupations=len(codes),
        elements=len(elements),
        domains=Counter(r[2] for r in rows),
        splits=Counter(map(partition, codes)),
        links=sum(map(len, targets.values())),
        model=model,
        results=scores,
    )
    (OUT / "ratings.csv").write_bytes(payload)
    (OUT / "public/ratings.csv").write_bytes(payload)
    write_json(OUT / "public/catalog.json", catalog)
    write_json(Path("evaluation/occupations-31-1.json"), report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
