# Phase 4 verification — 2026-12-25

## Validation only

`synthetic-v1`, seed 27041. Frozen train/validation/test IDs: 702/234/234. Fit IDF on 180 training role documents. There are 60 train profiles (1,800 judgments) and 20 validation profiles (600 judgments). Each query is judged against 30 same-family roles. The training command checks test membership for isolation and never reads test labels. No test evaluation was run.

| System | Precision@5 | Recall@10 | NDCG@10 | Coverage@10 |
|---|---:|---:|---:|---:|
| B0 TF-IDF cosine | .9700 | .8011 | .9152 | .9667 |
| B1 MiniLM + required/preferred coverage | 1.0000 | .9839 | 1.0000 | 1.0000 |
| B3 validation-selected hybrid | 1.0000 | .9839 | 1.0000 | 1.0000 |
| Masked cold start, ID order | .2900 | .3429 | .5382 | .3333 |

Precision counts grade 2 in the first five divided by five. Recall divides grade-2 hits in the first ten by all grade-2 roles judged for that profile. NDCG uses gain `2^grade - 1` and log2(rank + 1) discount. Undefined recall and NDCG are zero. Average each metric across profiles. Coverage counts distinct top-ten role IDs divided by the 60 distinct judged roles. The cold-start diagnostic hides query evidence and retains original judgments within each group.

Mobile / Research NDCG@10: B0 .9163 / .9141; B1 and B3 1 / 1. [Full family metrics, parameters and trials](../../backend/ranking/ranker.json). Three of four hybrid settings tied at 1.0 macro NDCG; configuration order selected the first. The fourth scored .9711. Validation profiles have no interests, so the interest coefficient remains a design choice. B3 showed no advantage over B1 here.

**B2 blocked.** All grades are counts of overlapping skills (validation grades 0/1/2: 51/375/174). Skill coverage directly reflects this grading rule. No independently approved relevance judgments support XGBoost training. Revisit with independent graded, profile-grouped judgments and a new frozen evaluation plan. The deterministic hybrid is the serving model. These scores assess within-family ordering on weak fixtures. They cannot establish full-catalog retrieval quality, real applicant outcomes, or separate time effects from family effects.

## Reproduction and checks

- [Run instructions and API](../phase-04.md). Offline training and `mingw32-make train` produced the same canonical run SHA-256 `0836e264582e7f9b2bd188fcfa8d56e9c5b737fd84c04c55d9c9b531c312af8f`. The Make target indexed 300 active roles using verified local MiniLM weights.
- Real PostgreSQL 16/pgvector and Redis in disposable containers, including a fresh `_test` database: full suite `python -m uv run --locked pytest -q --tb=short` — 58 passed, zero skipped; ranking-focused rerun — 13 passed. Coverage includes SQL full text and controlled vectors, constraints, cold start, normalization, duplicate/tie handling, split drift, metrics, invalid artifacts and versions, reranker behavior, owner isolation, CSRF, confirmation and invalidation. Student sessions used FastAPI TestClient with real repositories.
- Locked dependency check, Ruff and mypy (54 source files) passed. Regenerated `frontend/lib/api/schema.d.ts` from live OpenAPI. Frontend lint, typecheck and production build passed.
- Rebuilt and started API and worker. Compose PostgreSQL at `005_ranking (head)` had 300 vectors at dimension 384 and version `sentence-transformers/all-MiniLM-L6-v2:cl-v1`. Two identical final live demo requests returned five identical results without fallback: `Backend-role-07`, `Backend-role-16`, `Backend-role-10`, `Backend-role-27`, `Backend-role-03`. Checked role details and gaps for each. Earlier ten-result check verified contributions across all ten. Combined Backend/Python/SQL filter returned nine roles. Main database retained zero recommendations after guest checks.
- API liveness/readiness and web smoke returned HTTP 200. Reviewed logs for PostgreSQL, Redis, API, worker and web. Normal login remains disabled; no hosted service, deployment, independent human review or Phase 5 work was performed.
