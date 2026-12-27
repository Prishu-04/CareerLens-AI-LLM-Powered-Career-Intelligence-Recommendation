# CareerLens AI phase dependency and acceptance plan

Source of truth: `README.md` and `CareerLens_AI_PHASE_BY_PHASE_PROMPTS.md`. Execute only the phase explicitly requested; do not skip a gate or convert a target into a result. Each phase report records actual commands and evidence under `docs/phase-reports/`.

## Dependency / acceptance checklist

| Phase | Depends on | Acceptance gate / evidence to produce |
|---|---|---|
| 0 — audit and architecture lock | Specification and repository access | Inventory, all-module/route mapping, architecture and ADRs, risk register, data/evaluation contract and this phase report; no application code/resources |
| 1 — scaffold, local infrastructure, CI | Phase 0 decisions; compatible runtimes; Docker engine for runtime smoke | Locked Python/Node dependencies; modular skeleton/import test; health endpoints; Compose; CI; actual build/test/smoke evidence or exact environment blocker |
| 2 — schema, auth, jobs, fixtures | Phase 1 accepted | PostgreSQL migrations from empty/upgrade; idempotent seed and provenance; immutable split manifest; ownership/CSRF/OIDC tests; durable job lease/retry/idempotency; deletion contract |
| 3 — profile/resume extraction | Phase 2 schema/identity | Synthetic PDF/TXT and paste flow with exact evidence spans; user confirmation; validation, ownership, consent, provider-failure and deletion tests |
| 4 — recommendation/skill gaps | Phase 2 plus confirmed profile/catalog; Phase 3 profile slice | Search, constraints, matched/missing/unknown gaps; deterministic baseline and eligible candidates; leakage-resistant evaluation and honest validation result. Complete: [API](phase-04.md), [validation evidence](phase-reports/phase-04.md). B2 is explicitly blocked on independent grouped judgments. |
| 5 — company analytics/comparison | Phase 2 corpus/schema | Synthetic/permitted reviews with provenance, counts/date/sample suppression, aligned comparison, sentiment/theme validation and withdrawal tests |
| 6 — entry-sheet analysis | Phase 2 auth/jobs; Phase 3 evidence patterns | [Private drafts and consent-gated analysis](phase-06.md), evidence spans, injection, ownership, deletion and provider-failure tests [verified locally](phase-reports/phase-06.md). Independent ratings and live provider evaluation pending. |
| 7 — ingestion/RAG/copilot | Phase 2 source/vector schema and provider ports | [Ingestion, withdrawal and grounded chat](phase-07.md) with [synthetic validation evidence](phase-reports/phase-07.md). Human semantic review remains open. |
| 8 — complete API/dashboard/lifecycle | Phases 2–7 | [Versioned API map](phase-08.md), generated OpenAPI/TypeScript contracts, persisted dashboard, save/feedback, deletion and sanitized admin status. Backup expiry documented; no destructive production reset. |
| 9 — full responsive website | Phase 8 stable API; auth flow | README routes; typed API client; real API-driven states; Playwright flows and 390/768/1440px checks; accessibility and backend regression evidence |
| 10 — full evaluation/security | Phases 2–9; locked dataset and fixtures | Reproducible measured benchmark artifacts with denominators and limitations; architecture/security/full test evidence; critical gates pass or report BLOCKED |
| 11 — containers/IaC/staging readiness | Phase 10 integrity and critical security checks; explicit environment/budget authorization before resources. Local-only packaging and IaC work may proceed while hosted gates are blocked. | Hardened images, validated Terraform configuration and non-secret plan evidence, operations/rollback runbook. AWS staging is gated on disposition/remediation of all 16 Phase 10 high image findings and explicit approval of environment, region, cost range, services, expected LLM use and teardown. No public release. |
| 12 — public deployment | Phase 10 release blockers resolved; Phase 11 staging evidence; explicit publish, credential, domain/host and cost approval | Actual HTTPS reviewer reachability; synthetic core smoke, auth/privacy checks, deployment receipts, rollback/maintenance evidence. If a prerequisite is absent, record blocked status and do not provision or claim deployment. |
| 13 — final handover | Phases 0–12 completed or each blocked gate explicitly evidenced | Docs match actual code/results; reproducible clean-checkout commands; sanitized evidence; truthful live/local status and portfolio claims. Handover may report a blocked deployment but cannot imply release readiness. |

## Initial synthetic data contract

All demo and CI records are generated/curated synthetic, labeled at record and manifest level. Each dataset release has a schema version, deterministic seed/generator version, stable IDs, content hashes, creation date, synthetic flag, and group/lineage IDs for profile, company, source, template and near-duplicate relationships. Role/company/review/document sources include provenance and permission/license metadata even when synthetic. Annotations have rubric/version, annotator/review status, label timestamp, and split assignment; evaluation labels are not exposed as inference features. Dataset manifests are versioned and immutable after split sign-off. Any licensed external corpus is blocked until terms, redistribution, attribution, snapshot and use are reviewed and recorded. No real applicant/user content, ONE CAREER private data, restricted scraping or secrets enter repository fixtures, public demo or evaluation artifacts.

Initial size goals remain targets only: 300–500 synthetic roles, 8–12 role families, 20–30 fictional companies, 500–1,000 reviews, 100–200 profiles, 50–100 resume/essay examples and 100 RAG questions. Build only the smallest dataset needed for each accepted vertical slice; never treat generated template quantity as independent evaluation validity. Split by profile/source/template/near-duplicate group (or time where appropriate) before fitting. Maintain locked train/validation/test IDs, leakage checks and provenance. Human-reviewed independent labels are needed before making quality claims.

## Evaluation and evidence gates

- **Recommendation:** compare keyword/TF-IDF, semantic, eligible learned and hybrid on the same fixed relevance queries. Report Precision@5, Recall@10 (with denominator), NDCG@10, coverage and role-family/cold-start slices. Tune only validation; test once after lock. No learned ranker claim without label adequacy.
- **Extraction and gaps:** span/entity precision, recall and F1 by class; report evidence-validity and unknown-vs-missing behavior. Use labeled documents independent of prompting/templates where possible.
- **Essay:** independently reviewed rubric usefulness/agreement; count unsupported claims/quotes; provider/mock distinction and exact prompt/model version.
- **Company:** sentiment macro/class F1 and confusion matrix; theme coherence via documented human rubric; report review count/time window and suppressed small groups.
- **Copilot:** retrieval Recall@5/MRR; citation ID/source-version correctness; separate human semantic support/faithfulness review; answerable vs unanswerable abstention precision/recall; injection/withdrawal tests.
- **System:** actual focused and broad tests, migrations against real PostgreSQL+pgvector, architecture/import test, type/lint/build, API contracts, responsive browser checks, security/ownership tests and smoke. Measure non-LLM and provider/job latency separately with environment and concurrency. Do not report performance until run.
- **Evidence artifacts:** sanitized command output and commit reference; versioned dataset/split manifests; evaluation JSON/CSV/Markdown and figures; model/data cards; test/build reports; API schema; deployment evidence only if authorized and verified. Keep private text, secret values and raw identity out of reports.

README aspirational targets (not attained): Recall@10 >= 0.90, Precision@5 >= 0.85, NDCG@10 >= 0.85, extraction F1 >= 0.90, skill-gap macro F1 >= 0.85, essay usefulness >= 4/5, sentiment macro F1 >= 0.85, RAG Recall@5 >= 0.90, faithfulness >= 0.90, citation correctness >= 0.95, abstention recall >= 0.90 on unanswerable questions, and p95 non-LLM API <= 500 ms under documented conditions. Failure means report and analyze; never tune on held-out test or lower a gate to claim success.

## Risk register

| Risk | Likelihood / impact | Mitigation and acceptance evidence | Owner/gate |
|---|---|---|---|
| Data license/provenance unclear | Medium / High | Synthetic-first; verify source terms before acquisition; record URI/license/attribution/date/hash and withdrawal path; reject unapproved imports | Data/ingestion phases 2, 5, 7, 10 |
| Synthetic/template leakage or circular labels | High / High | Group profiles, sources and template lineage before preprocessing; immutable manifests; independent human-reviewed subset; leakage checks and cold-start reporting | Data/ML phases 2, 4, 5, 7, 10 |
| Provider privacy, retention or spend | Medium / High | Deterministic local/test adapters; real private-text calls disabled until consent/redaction and retention checks; server budgets/timeouts; no credentials in repo | Phases 3, 6, 7, 9–12 |
| Evaluation validity/generalization overclaimed | High / High | Predeclare metrics/splits, preserve denominators and errors; separate targets/results; explicitly limit synthetic claims; independent review | Phases 2, 4–7, 10, 13 |
| Auth/IDOR/CSRF/private corpus leakage | Medium / Critical | Owner/admin checks in every use case; PKCE, secure cookies, CSRF, scope-before-retrieval, negative tests and redacted logs | Phases 2–9, 10 |
| Hosted pgvector/engine incompatibility | Medium / High | Confirm PostgreSQL engine, extension/version, vector dimension and migration in target region before provisioning; local real-DB integration tests | Phases 1–2, 7, 11 |
| Toolchain/runtime mismatch | Medium / Medium | Phase 1 ADR-0005 pins installed Python 3.14.7 + Node 24.21.0; verify dependency wheels, CI and containers | Phase 1 |
| Local container environment unavailable | Resolved locally | Docker Desktop recovered in Phase 1; Compose builds and service health verified | Phases 1–2 |
| Terraform absent / cloud cost unknown | Current / High | Install/verify Terraform only when IaC phase is requested; estimate region/service/usage costs; get explicit approval; never provision on assumption | Phases 11–12 |
| Scope/schedule pressure encourages fake modules | High / High | Preserve phase dependencies, vertical slices, acceptance evidence, stop after each phase; disable honestly rather than present inert/fake feature | All phases |

## Command and deliverable map

Phase 1 must establish and verify the README targets `make setup`, `make up/down`, `make migrate`, `make seed`, `make ingest`, `make train`, `make test`, `make evaluate`, `make lint`, `make smoke`, `make logs`. Phase 0 did not create or run these commands; they are not available yet. `make down` must preserve named volumes by default. Package manager and runtime locks, .env.example, Compose and Make targets are Phase 1 deliverables. Later phases implement commands only when their underlying behavior exists; no no-op command may imply work was performed.

Final deliverables, each backed by evidence: original responsive eight-module website; versioned FastAPI/OpenAPI and migrations; deterministic synthetic/permitted data manifests; trained/evaluated baselines and candidate models where justified; grounded copilot with citations/abstention; auth/privacy/ownership/deletion controls; real PostgreSQL/pgvector tests; CI and browser tests; reproducible local Compose; model/data/security/API/deployment docs; IaC and staging/public URL only when authorized and actually verified. Not a Phase 0 deliverable to implement these features.

## Open decisions and blockers

Non-blocking planning assumptions: choose `uv` and npm unless compatibility checks justify alternatives; target Python 3.12 and Node 22; use the README's modular monolith and AWS target; deterministic fixtures are default; preserve framework/provider adapter replaceability. Phase 1 must verify actual versions and lock them.

Later verification still needs hosted CI evidence, model artifact and license review, independent labels, and any required cloud approvals. Phase 2 uses synthetic fixtures and a controlled OIDC issuer. No production or provider action is authorized.
