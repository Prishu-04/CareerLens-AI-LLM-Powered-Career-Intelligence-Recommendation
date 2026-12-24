# CareerLens AI architecture lock (Phase 0)

**Status:** Architecture baseline with Phase 1 foundation in progress. The product and system specification is `README.md`; the phase gates are in `CareerLens_AI_PHASE_BY_PHASE_PROMPTS.md`. Feature modules, data workflows and deployment are not implemented by the foundation scaffold.

## Repository audit and constraints

Audit date: 2026-12-24. Current branch `main` is clean at `49f947f` (`Refactor code structure for improved readability and maintainability`). Tracked files are `.gitignore` and `CareerLens_AI_README.md`. `CareerLens_AI_PHASE_BY_PHASE_PROMPTS.md` exists on disk but is ignored by the sole `.gitignore` rule and is not tracked. No source code, tests, docs/ADRs, phase reports, dependency manifests or lockfiles exist. No repository `AGENTS.md` was found; workspace instructions supplied by the environment remain applicable. Remote `origin` exists; Phase 0 did not contact it or push.

Available: Git 2.56.1, Python 3.14.7 (`py` launcher reports 3.14.4), Node 24.21.0/npm 11.19.0, Docker CLI 29.9.3/Compose 5.7.1. `uv`, pnpm and Terraform are not installed. Docker CLI cannot reach the Docker Desktop Linux engine, so containers, Compose services and database checks cannot currently run. These are environment observations, not project test results.

## Locked architecture

Use a modular monolith: one Python backend package, deployed as API and worker processes from the same revision; one Next.js presentation client; one authoritative PostgreSQL database, with pgvector/full-text retrieval; Redis only for bounded disposable cache/rate limiting. No microservices. The frontend calls a single typed HTTP client and may use a thin same-origin proxy; it never owns business rules, authorization, persistence or model calls.

Dependency direction:

```text
Next.js UI -> typed HTTP client / optional thin proxy -> FastAPI inbound adapters
                                                     -> application use cases + owned ports
                                                     -> framework-independent domain
Composition root -> inbound adapters + application + outbound adapter implementations
Outbound adapters -> PostgreSQL/pgvector, object storage, cache, identity, ML, LLM, telemetry
Worker inbound adapter -> same application use cases and ports -> same outbound adapters
```

Domain owns entities, value objects, invariants, policies and domain errors and imports no web, ORM, transport-schema, ML or provider frameworks. Application owns DTOs, use cases, port protocols, orchestration and transaction boundaries; it imports no concrete adapters. Inbound adapters validate/translate requests and call use cases. Outbound adapters implement application-owned ports. Composition root performs explicit dependency injection. An automated import-boundary test is required from Phase 1 onward.

### Planned toolchain (verify before pinning in Phase 1)

| Area | Phase 0 decision / assumption | Verification before implementation |
|---|---|---|
| Python | CPython 3.14.7; `uv` 0.14.0; Ruff + mypy + pytest | Pinned in `.python-version`, `backend/pyproject.toml`, lockfile and CI; see ADR-0005. Local lock/sync is verified; Docker image build remains blocked by daemon |
| Web | Node.js 24.21.0; npm and `package-lock.json`; strict TypeScript Next.js/React | Pinned in `.nvmrc`, frontend engine, lockfile, CI and images; npm install/typecheck/lint verified; see ADR-0005 |
| Backend | FastAPI, Pydantic, SQLAlchemy 2, Alembic; generated OpenAPI client types | Confirm compatible versions; pin dependencies and image digests/tags in Phase 1 |
| Data | PostgreSQL with pgvector; Alembic migrations; Redis optional/supporting only | Confirm selected PostgreSQL image, extension, host support and vector dimension before migrations |
| Document storage | Local private volume adapter for local mode; S3 adapter for hosted mode | Validate retention/deletion behavior and provider/SDK licensing |
| Identity | OIDC authorization-code + PKCE, server-side secure cookie session; Cognito planned hosted provider; controlled local/test identity only | Validate issuer/audience/state/nonce/CSRF and prove dev identity cannot start in hosted mode |
| LLM | Replaceable backend-owned provider port; OpenAI adapter is planned, deterministic test adapter for tests | Verify model/API structured-output support, retention terms, consent, region, quotas and actual cost before enabling private text |
| Embeddings | Replaceable embedding port; pin model, dimension and version; no model chosen yet | Compare license, deployment footprint, dimensions and host support; never mix vector versions in an index |
| Ranking | Reproducible TF-IDF baseline first; semantic and hybrid candidate; learned ranker only with sufficient independent labels | Freeze grouped split and validate on development data; no claim of learned ranking absent evidence |
| Deployment | Local Compose first; AWS ECS/Fargate, RDS PostgreSQL+pgvector and S3 are target only | Compose syntax and exact registry tags/manifests checked; Docker daemon unavailable. Hosted/provider choice, region, budget and approval are blockers before resource creation |

Runtime and direct dependency versions are pinned for Phase 1. Python, Node, PostgreSQL/pgvector, Redis, uv and optional MLflow image references use registry-verified manifest digests. Docker layers/health cannot be exercised because the local daemon is unavailable. No cloud resources are created.

## Module, route, use-case, port and evidence map

Feature packages belong under `backend/src/careerlens/application/use_cases/` and framework-independent domain packages under `domain/`. Ports are owned by application and implemented under `adapters/outbound/`. Data entities below are planned from the README's core relational model, not existing tables. UI routes and API routes are planned; test evidence is required in later phases as mapped here.

| Module / user-facing routes | API route(s) from README | Application use case(s) | Principal ports | Planned entities/data | Minimum behavioral evidence |
|---|---|---|---|---|---|
| Role recommendation: `/roles`, `/roles/[id]`, `/recommendations` | `GET /roles`, `GET /roles/{id}`, `POST /recommendations`, `GET /recommendations/{id}`, `PUT/DELETE /saved-roles/{role_id}`, `POST /feedback` | Search/filter roles; retrieve candidates; enforce user constraints; compute/version rank; explain score; save/unsave; opt-in feedback | Role repository/search, profile reader, ranker/model registry, clock, unit of work | roles, role_skills, skills/aliases, sources, profiles/claims, recommendations, saved_roles, feedback, model_versions | Filter precedence, deterministic score/tie-break, constraint handling, cold-start/empty, score explanation, profile ownership, save idempotency, split integrity and ranking metric fixtures |
| Resume intelligence: `/profile` | `GET/PUT /profile`, `POST /uploads`, `GET/DELETE /uploads/{id}`, `POST /uploads/{id}/extract`, `GET /uploads/{id}/claims`, `PUT /profile/claims`, `GET /jobs/{id}`, `DELETE /me` | Update versioned profile; validate/store upload; parse page-aware spans; enqueue extraction; validate/normalize claims; confirm claims; request deletion | Profile/claim repository, private object store, extraction provider, taxonomy, job queue, identity/ownership, unit of work | users, profiles, profile_claims, uploads, jobs, skills/aliases, audit_events | File signature/size/page validation; exact-span validation; unsupported claim rejection; confirmation required; stale version; cross-owner denial; provider unavailable; deletion and purge contract |
| Entry-sheet analysis: `/entry-sheet` | `POST /essays`, `POST /essays/{id}/analyze`, `GET /essays/{id}`, `DELETE /essays/{id}`, `GET /jobs/{id}` | Save/delete private draft; consent/redact; enqueue rubric feedback; verify quotes/spans against source | Essay repository, object/private storage, LLM port, role repository, job queue, consent policy, unit of work | essays, essay_feedback, roles, jobs, audit_events | Exact supported evidence, no invented credential/quote, injection resistance, consent denial, timeout/malformed output, owner isolation and deletion |
| Skill gaps: `/skill-gap` | `GET /roles/{id}/skill-gap` (guest ephemeral equivalent via recommendation/demo flow) | Compare confirmed/self-reported profile claims with role required/preferred skills; preserve unknown vs self-reported missing | Profile/claim repository, role/skill repository, taxonomy | profiles, profile_claims, roles, role_skills, skills/aliases | Matched/missing/not-evidenced distinction, alias normalization, no-evidence behavior, role/profile authorization |
| Company review analysis: `/companies`, `/companies/[id]` | `GET /companies`, `GET /companies/{id}`, `GET /companies/{id}/insights` | Browse permitted corpus; filter date/company; compute or retrieve versioned sentiment/theme aggregates; suppress inadequate samples | Company/review repository, sentiment/theme model, source/provenance repository, unit of work | companies, reviews, review_insights, source_documents, model_versions | Filter boundaries, min-sample suppression, date/count alignment, withdrawn source exclusion, sentiment fixture metrics, supported excerpts |
| Company comparison: `/compare` | `POST /companies/compare` | Validate 1–3 companies and identical comparison filters; align dimensions and represent unavailable evidence as unknown | Company/review repository, insight repository, provenance reader | companies, reviews, review_insights, sources | Max-three enforcement, consistent date/units, unknown not zero, source counts, no overall “best employer” score |
| Grounded career copilot: `/copilot` | `POST /chat/sessions`, `GET /chat/sessions`, `POST /chat/sessions/{id}/messages`, `GET/DELETE /chat/sessions/{id}`, `POST /demo/chat` | Scope-check and retrieve evidence; fuse/rerank; assess sufficiency; generate bounded structured response; validate citations; abstain; manage owner-scoped session | Scoped retrieval, vector/FTS repository, embedding and LLM ports, source repository, session repository, rate limiter, unit of work | source_documents, document_chunks, chat_sessions/messages, citations, jobs/model_versions | Retrieval scope, citation ID/version/source validation, injection and malicious URL tests, abstention, provider timeout, cross-user isolation, withdrawal and session deletion |
| Analytics dashboard: `/dashboard` | `GET /dashboard` | Aggregate only persisted/authorized profile, recommendation, saved-role, skill and company data | Dashboard read/query port over authoritative repositories | profiles/claims, recommendations, saved_roles, feedback, roles, companies/reviews | Aggregation matches seeded DB state; empty and unavailable states; synthetic labels; owner isolation; no hardcoded live metrics |

### Cross-cutting routes and pages

| UI route(s) | API route(s) | Use case/adapter responsibility | Required evidence |
|---|---|---|---|
| `/`, `/demo` | Public role/company reads; `POST /recommendations` for explicit synthetic guest input; `POST /demo/chat` | Public landing and read-only synthetic demo; ephemeral preferences; rate-limited stateless synthetic-only chat | No persistent guest writes or access to private IDs; synthetic disclosure; guest limits; deterministic demo path |
| `/sign-in`, protected layouts | `GET /auth/login`, `GET /auth/callback`, `POST /auth/logout`, `GET /me` | OIDC PKCE initiation/callback, session, identity mapping and authorization context | Invalid state/nonce/issuer/audience/expiry, CSRF, secure cookie, hosted-mode dev identity rejection, protected request denial |
| `/saved` | `PUT/DELETE /saved-roles/{role_id}`, `POST /feedback` | Owner-scoped save and voluntary feedback | Idempotency, ownership, opt-in, feedback not automatically used for training |
| `/settings`, `/privacy` | `DELETE /me`, `DELETE /uploads/{id}`, `DELETE /essays/{id}`, `DELETE /chat/sessions/{id}` | Consent, retention, deletion request and purge lifecycle | Access revocation and derived-object purge contract; retention/backups disclosed; no unsupported immediate-backup-erasure claim |
| `/methodology` | Model/corpus metadata as supported by API | Explain actual data/model versions, measured evidence, limitations and synthetic status | Values match provenance/evaluation artifacts; targets clearly distinct from measurements |
| `/admin/corpus`, `/admin/jobs` | `POST /admin/corpus/import`, `POST /admin/corpus/reindex`, `GET /admin/corpus`, `POST /admin/corpus/{id}/withdraw`, `GET /admin/models`, `GET /admin/jobs` | Admin-only approved corpus lifecycle and sanitized job/model status | Non-admin denial; provenance/license validation; no arbitrary URL fetch; withdrawal invalidation; no private-resume browsing |
| All pages | `GET /health/live`, `GET /health/ready` | Process liveness and sanitized essential-dependency readiness; request IDs and typed errors | Error envelope/ID tests, readiness accurately reflects dependencies without leaking secrets |

Every API handler is an inbound adapter only; ownership is derived from authenticated context and enforced in backend use cases/policies. Generated OpenAPI types feed one centralized frontend HTTP client. No frontend route is an authorization boundary.

## Runtime and deployment flow

Local target: developer tools -> Compose web/API/worker/PostgreSQL+pgvector/Redis and optional MLflow; private local object volume; deterministic synthetic fixtures and mocked providers by default. Migrations are an explicit one-shot operation. PostgreSQL owns structured records and durable job state. Redis and vector/full-text indexes are supporting/derived only. API and worker use the same backend image/revision.

Hosted target (not authorized or provisioned): public HTTPS ALB -> web task -> private API/worker tasks -> private RDS PostgreSQL+pgvector and S3; optional cache only if justified; OIDC/Cognito and external LLM via backend adapters; secrets through AWS Secrets Manager/IAM; logs/metrics through CloudWatch. Build immutable images, verify staging, apply compatible migration after backup/approval, and verify public smoke before claiming deployment. A public URL is a release claim only after live verification. Cost varies materially with database, ALB, networking/NAT, storage, logs, identity and LLM usage; no free-tier assumption.

Alternatives recorded: Poetry/pip-tools vs `uv` (uv 0.14.0 pinned in Phase 1); pnpm vs npm (npm lockfile); local identity vs OIDC (local only for explicitly enabled dev/test, OIDC for hosted); local deterministic extract/rank providers vs external LLM (deterministic default, external adapter optional and consent-gated); hosted AWS vs local only (AWS is a target, not an authorization). Any material change requires an ADR before implementation.

## Initial data/evaluation and responsible-use contract

Use reproducible, explicitly synthetic fixtures plus only independently verified licensed data. Each source/record manifest must preserve source URI, license/permission and attribution, snapshot/effective date, schema/version, content hash, generator seed when synthetic, synthetic flag, normalization/model versions and group/near-duplicate lineage. No restricted scraping, ONE CAREER data, real student data, or private resume in Git, logs, demo or public corpus. Evaluation labels must be separated from serving features and held out by profile/source/template lineage before fitting. Split manifests are immutable after review; preprocessing fits on train, tuning uses validation, test is used only for final evaluation.

Start with deterministic TF-IDF/keyword and transparent skill-coverage baseline. Compare semantic and hybrid only when actual pinned adapters/data permit. Train a learned ranker only if sufficient independent graded labels and leakage-resistant groups exist; otherwise report it as blocked and serve the documented deterministic baseline. Use query-level Precision@5, Recall@K, NDCG@10 and role-family coverage for ranking; entity/span precision/recall/F1 for extraction; macro/class-wise F1 for sentiment; and retrieval Recall@5/MRR, citation-ID correctness, separately human-rated semantic support and answerable/unanswerable abstention metrics for RAG. Report numerator/denominator, dataset/split/version/seed, environment, actual result and limitations. Synthetic targets in the README are aspirations, never current results or real-world generalization evidence.

Responsible-use limits: career decision support only, never applicant screening, hiring probability or application automation. Do not use or infer protected characteristics. Scores are relative role relevance. Preserve self-report vs evidence and missing vs unknown. User confirms claims. Private text requires informed consent and verified provider-retention controls before external processing; otherwise keep uploads/essay features disabled in public mode. Guest reads are synthetic and guest writes are ephemeral only, apart from bounded stateless chat. No fabricated credentials, company claims, metrics or citations.
