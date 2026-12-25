# Phase 10 evaluation and release readiness

**Status: BLOCKED for release.** Local synthetic checks pass, but independent human labels, real permitted data, live-provider evidence, high-severity container findings, and staging restore/purge evidence remain outstanding. The results below are engineering evidence, not a claim of real applicant or employment performance.

## Dataset integrity and scope

`synthetic-v1` was regenerated and compared byte for byte against every frozen file. Its manifest hash is `d1cac99f6b5002e1c5c1a8fbb46fc3e8c5c7824d7058366a7d45c9dbfc81b143`. All 1,404 records carry `synthetic: true`, `LicenseRef-CareerLens-Synthetic-Internal`, generator attribution and lineage. No third-party source is present in this dataset. Train, validation and test contain 702, 234 and 234 records, grouped by family. The test split contains the `Embedded` and `Streaming` families only.

The frozen ranking artifact checksum and manifest binding both verified. IDF uses train role documents; hybrid weights were selected on validation and held fixed for test. No parameters were changed after test scoring. The 20 held-out profiles have 30 same-family judged roles each (600 judgments). Grades are deterministic skill-overlap counts, so the input and target are not independent. This is a split integrity pass, not an independent evaluation-data pass.

## Ranking

The targets below come from the project’s aspirational goals in the README. They are not release claims.

| Frozen system | Precision@5 (target ≥ .85) | Recall@10 (target ≥ .90) | NDCG@10 (target ≥ .85) | Coverage@10 |
|---|---:|---:|---:|---:|
| TF-IDF | .940 [.850, 1.000] | .857 [.797, .912] | .930 [.904, .953] | .867 |
| Semantic + skill coverage | .960 [.900, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | .950 |
| Validation-selected hybrid | .960 [.900, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | .933 |

Intervals are percentile bootstrap intervals from 5,000 resamples of the 20 profile groups (seed 27041); they describe these fixtures only. Coverage is distinct roles in the union of top-ten results divided by 60 test roles. Per-family results, denominators, frozen weights, sample errors and dataset hashes are in [the versioned JSON run](../backend/evaluation/phase10-0836e264582e.json) and [per-profile CSV](../backend/evaluation/phase10-0836e264582e.csv). No hybrid errors occurred under these generated labels. B2 learned ranking remains blocked because there are no independent approved relevance judgments.

![Synthetic-only test NDCG@10 comparison](evaluation-ranking.svg)

## Other model evidence

| Area | Project target | Evidence measured here | Status and limit |
|---|---|---|---|
| Extraction | Entity F1 ≥ .90 | Integration tests exercise parsing, exact offsets, malformed files, prompt injection, owner checks and consent; no independent entity gold set or F1 | **Unmeasured** |
| Skill gaps | Macro F1 ≥ .85 | Deterministic synthetic skill matching and tests; no independent human labels | **Unmeasured** |
| Essay feedback | Human usefulness ≥ 4/5; unsupported claims 0 | Five fictional cases, 25/25 evidence spans verified for baseline and mock; 0 human reviewers | **Blocked** for usefulness and live-provider claims |
| Sentiment | Macro F1 ≥ .85 | Synthetic validation 100/100, macro F1 1.00 (34 negative, 32 neutral, 34 positive); labels are encoded in generator wording | Fixture sanity only; no test or real-review result |
| Themes | Human coherence and coverage | No independent annotation set | **Unmeasured** |
| RAG retrieval | Recall@5 ≥ .90 | Phase 7 validation: lexical, vector and hybrid each 10/10; one relevant guide per answerable query | Fixture-only, repeated guide lookup template |
| RAG citations | Citation correctness ≥ .95 | Phase 7 validation: exact source/version/quote/offset 10/10 | Structural check only; semantic support review pending |
| RAG faithfulness | ≥ .90 | No independent semantic ratings | **Unmeasured** |
| Abstention | Recall ≥ .90 on unanswerable | Phase 7 validation: 10/10 synthetic unanswerable questions abstained | Small, template-based validation set |

No live provider request or calibrated LLM judge was used. Existing mock and simulated transport evidence is labeled as such in [prior phase reports](phase-reports/phase-06.md) and [RAG report](phase-reports/phase-07.md). Human review packets do not contain completed independent ratings.

## Runtime benchmark

Reproduce with `make benchmark`. The captured run used Windows 11, AMD Ryzen 7 8840HS (16 logical CPUs, 32 GiB RAM), Python 3.14.7 and local Docker Compose services. Requests used loopback HTTP, a 15-second timeout, serial warm service state and then four concurrent requests for catalog and recommendation endpoints. “First request” is only a first-request observation; it is not a cold-start container measurement. Percentiles are nearest-rank estimates from the stated small sample counts.

| Path | Requests | Serial p95 | Four-way p95 | Result |
|---|---:|---:|---:|---|
| Readiness, non-LLM | 20 | 122.9 ms | — | 20 × HTTP 200 |
| Role catalog, non-LLM | 20 | 33.0 ms | 26.8 ms | all HTTP 200 |
| Recommendation inference | 20 | 80.4 ms | 125.2 ms | all HTTP 200 |
| RAG mock end-to-end | 5 | 43.8 ms | — | all HTTP 200 |

The 20-request non-LLM p95 observations are below the README’s 500 ms aspiration in this local setup. An earlier eight-request recommendation sample just after API container recreation had a 2,980 ms max/p95 outlier; later 20-request samples did not reproduce it. The outlier is retained in [the earlier run](../backend/evaluation/phase10-benchmark-20261225T122557Z.json), so performance is not considered robustly cleared from this single host. Mock-provider cost was $0; token use is unavailable because mock mode has no provider accounting. Live LLM latency, token/cost, async authenticated job latency, cold container startup and production network/hardware were not measured. First-request times are recorded separately but do not represent a cold process. The latest successful 20-request versioned output is [here](../backend/evaluation/phase10-benchmark-20261225T122818Z.json).

## Checks and security evidence

- Backend: `python -m uv run --locked pytest -q` with dedicated PostgreSQL/Redis integration settings: **120 passed, 0 skipped**. The disposable `_test` database had migrations applied by the integration fixtures. The suite includes ownership, CSRF, file handling, prompt/citation checks, budgets, rate limits, worker leases, retries and deletion behavior.
- Frontend lint, typecheck and production build passed. Playwright passed **6/6** against an isolated API and worker using the dedicated `_test` database with local development identity enabled. The initial Compose run was 5/6 because local identity was disabled; the final isolated run exercised the signed-in student journey successfully.
- Ruff and strict mypy passed. `docker compose config --quiet` passed. `make smoke` returned HTTP 200 for API liveness/readiness and web shell.
- `npm audit` found 0 known vulnerabilities across 436 packages. `uv audit --locked` found 0 known vulnerabilities across 70 packages. Tracked-file secret-pattern scan found no matching keys; only `.env.example` is tracked.
- Initial Docker Scout scan found **9 critical, 38 high, 63 medium and 55 low** findings. The API/worker image was rebuilt from pinned Python 3.14.11 slim Bookworm with current Debian updates and the locked Python environment. The rebuilt scan found **2 critical, 16 high, 49 medium and 50 low**. Debian attributes the remaining two critical CVEs (CVE-2026-151128 and CVE-2026-151129) to Perl `Module::Load`; the rebuilt image has `perl-base` but no `Module/Load.pm`, and the application has no Perl call path. The reviewed [OpenVEX statement](security/careerlens-api-vex.json) was consumed by Scout, yielding **0 applicable critical** findings. This does not close the 16 high findings; they require explicit triage before release. The image scan does not provide a clean security sign-off.
- A backup of the disposable `phase10_test` PostgreSQL database was restored into a separate empty `phase10_restore_test` database. Restored migration revision was `009_workspace`; 43 user fixture rows were present. No production or primary application database was used for the restore drill.
- Dependency architecture tests passed as part of the backend suite. The final rebuilt-image Docker Scout scan and its reviewed OpenVEX disposition are documented above.

## Release blockers and next evidence needed

1. Approve a real-data source inventory with explicit licenses, provenance, synthetic flags, privacy review and immutable group-aware train/validation/test manifests; obtain independent relevance, extraction, skill-gap, essay and RAG annotations before claiming model quality.
2. Complete independent human scoring and semantic citation/faithfulness review with reviewer agreement and calibrated judging protocol.
3. Triage the 16 remaining high Docker Scout findings and record dispositions; do not treat VEX suppression of the two absent-code Perl findings as a clean image scan. Run credentialed provider and authenticated asynchronous job benchmarks only in an approved isolated environment; report tokens, cost, timeout and concurrency.
4. Repeat a backup/restore and deletion-purge drill in the approved staging environment before any public release.

No release, deployment or work beyond Phase 10 was performed.
