"""Pure, shared serving and offline feature definitions."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from uuid import UUID

from careerlens.domain.resume import ProfileView

EMBEDDING = "sentence-transformers/all-MiniLM-L6-v2:cl-v1"
DIMENSION = 384
VERSION = "career-hybrid-v1"
FIELDS = ("location", "work_mode", "experience")
type Weights = dict[str, float]


@dataclass(frozen=True)
class Requirement:
    id: str
    name: str
    required: bool
    evidence: str
    source_id: str


@dataclass(frozen=True)
class RoleCard:
    role_id: str
    title: str
    family: str
    description: str
    company_id: str | None
    constraints: dict[str, str | None]
    skills: list[Requirement]
    source_id: str
    source_version: str
    source_uri: str
    synthetic: bool

    @property
    def document(self) -> str:
        return f"{self.title} {self.family} {self.description}"


@dataclass(frozen=True)
class Gap:
    role_id: str
    matched: list[str]
    not_evidenced: list[str]
    self_reported_missing: list[str]
    self_reported_only: list[str]
    source_ids: list[str]


@dataclass(frozen=True)
class Ranked:
    role: RoleCard
    relevance_score: float
    components: dict[str, float | None]
    contributions: Weights
    gap: Gap
    unknown_constraints: list[str]
    matched_constraints: list[str]
    explanation: str
    rank: int
    recommendation_id: UUID | None = None


@dataclass(frozen=True)
class Ranking:
    profile_version: int
    model_version: str
    results: list[Ranked]
    synthetic_guest: bool
    fallback: str | None
    excluded_by_constraints: int
    score_meaning: str = "Relative role relevance; never a hiring probability."


def demo_profile() -> ProfileView:
    return ProfileView(
        1,
        {"interests": ["Backend"]},
        {"python": "self_reported", "sql": "missing"},
        ["fastapi", "postgresql"],
        synthetic=True,
    )


def gap(profile: ProfileView, role: RoleCard) -> Gap:
    skills = {s.name for s in role.skills}
    matched = skills.intersection(profile.confirmed_skills)
    missing = {s for s in skills - matched if profile.reports.get(s) == "missing"}
    unknown = skills - matched - missing
    return Gap(
        role.role_id,
        sorted(matched),
        sorted(unknown),
        sorted(missing),
        sorted(s for s in unknown if profile.reports.get(s) == "self_reported"),
        sorted({role.source_id, *(s.source_id for s in role.skills)}),
    )


def constraints(profile: ProfileView) -> dict[str, str]:
    return {
        k: v.strip().casefold()
        for k in FIELDS
        if isinstance(v := profile.preferences.get(k), str)
        and v.strip().casefold() not in ("", "any")
    }


def eligible(profile: ProfileView, role: RoleCard) -> bool:
    return all(
        (role.constraints.get(k) or "").strip().casefold() == value
        for k, value in constraints(profile).items()
    )


def tokens(value: str) -> list[str]:
    return re.findall(r"[\w+#]+", value.casefold())


def fit_idf(documents: list[str]) -> Weights:
    df = Counter(t for text in documents for t in set(tokens(text)))
    return {
        word: math.log((len(documents) + 1) / (count + 1)) + 1 for word, count in sorted(df.items())
    }


def lexical(query: str, doc: str, idf: Weights) -> float:
    def vector(s: str) -> Weights:
        # Unseen skill tokens retain a fixed keyword weight independent of validation data.
        return {t: n * idf.get(t, 1.0) for t, n in Counter(tokens(s)).items()}

    a, b = vector(query), vector(doc)
    length = math.hypot(*a.values()) * math.hypot(*b.values())
    return min(1.0, sum(w * b.get(t, 0) for t, w in a.items()) / length) if length else 0.0


def query_text(profile: ProfileView) -> str:
    interests = profile.preferences.get("interests")
    return " ".join(
        sorted(set(profile.confirmed_skills))
        + (sorted(str(x).strip().lower() for x in interests) if isinstance(interests, list) else [])
    ).strip()


def features(
    profile: ProfileView, role: RoleCard, idf: Weights, semantic: float | None
) -> dict[str, float | None]:
    matched = set(profile.confirmed_skills)

    def coverage(required: bool) -> float | None:
        group = {s.name for s in role.skills if s.required == required}
        return len(group & matched) / len(group) if group else None

    interests = profile.preferences.get("interests")
    terms = set(tokens(" ".join(map(str, interests)))) if isinstance(interests, list) else set()
    return {
        "lexical": lexical(query_text(profile), role.document, idf),
        "semantic": None if semantic is None else max(0.0, min(1.0, semantic)),
        "required": coverage(True),
        "preferred": coverage(False),
        "interest": len(terms.intersection(tokens(role.document))) / len(terms) if terms else None,
    }


def combine(values: dict[str, float | None], weights: Weights) -> Weights:
    total = sum(w for k, w in weights.items() if values.get(k) is not None)
    return (
        {k: w * v / total for k, w in weights.items() if (v := values.get(k)) is not None}
        if total
        else {}
    )


def fuse(*lists: list[str], k: int = 60) -> list[str]:
    scores: Weights = {}
    for group in lists:
        for i, rid in enumerate(dict.fromkeys(group), 1):
            scores[rid] = scores.get(rid, 0) + 1 / (k + i)
    return sorted(scores, key=lambda rid: (-scores[rid], rid))
