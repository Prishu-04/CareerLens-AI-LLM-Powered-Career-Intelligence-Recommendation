from dataclasses import dataclass

from careerlens.application.ports.ranking import Reranker
from careerlens.domain.ranking import (
    FIELDS,
    Ranked,
    RoleCard,
    Weights,
    combine,
    constraints,
    eligible,
    features,
    fuse,
    gap,
    query_text,
)
from careerlens.domain.resume import ProfileView


@dataclass(frozen=True)
class Model:
    version: str
    weights: Weights
    idf: Weights
    manifest: str | None
    validation: dict[str, float]


KEYWORD = Model(
    "keyword-coverage-v1",
    {"lexical": 0.4, "required": 0.3, "preferred": 0.2, "interest": 0.1},
    {},
    None,
    {},
)


def rank(
    profile: ProfileView,
    catalog: list[RoleCard],
    model: Model,
    fts: list[str],
    similarities: dict[str, float],
    limit: int,
    reranker: Reranker | None = None,
) -> list[Ranked]:
    pool = {r.role_id: r for r in catalog if eligible(profile, r)}
    vector = sorted(
        (rid for rid in similarities if rid in pool), key=lambda r: (-similarities[r], r)
    )
    fused = fuse([r for r in fts if r in pool][:60], vector[:60])
    if not fused and not query_text(profile):
        fused = sorted(pool)
    candidate_order = fused[:60]
    evaluated = []
    for rid in candidate_order:
        role = pool[rid]
        values = features(profile, role, model.idf, similarities.get(rid))
        contributions = combine(values, model.weights)
        score = round(sum(contributions.values()), 8)
        evaluated.append((score, rid, values, contributions))
    evaluated.sort(key=lambda row: (-row[0], row[1]))
    if reranker and candidate_order:
        # The optional provider may only order the already retrieved shortlist.
        # Apply it after feature scoring so it cannot alter score semantics.
        try:
            proposed = reranker.order(query_text(profile), [pool[r] for r in candidate_order])
            if len(proposed) == len(candidate_order) and set(proposed) == set(candidate_order):
                positions = {rid: index for index, rid in enumerate(proposed)}
                evaluated.sort(key=lambda row: (positions[row[1]], -row[0], row[1]))
        except TimeoutError, ConnectionError:
            pass
    results = []
    for i, (score, rid, values, parts) in enumerate(evaluated[:limit], 1):
        role = pool[rid]
        details = gap(profile, role)
        matched = ", ".join(details.matched) or "none"
        explanation = (
            f"Confirmed matches: {matched}. "
            + ", ".join(f"{k}: {v:.3f}" for k, v in sorted(parts.items()))
            + f" (weighted contributions). Role evidence: {role.source_id} ({role.source_version})."
        )
        results.append(
            Ranked(
                role,
                score,
                values,
                parts,
                details,
                [k for k in FIELDS if role.constraints.get(k) is None],
                sorted(constraints(profile)),
                explanation,
                i,
            )
        )
    return results
