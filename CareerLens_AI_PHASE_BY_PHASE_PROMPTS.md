# CareerLens AI — Phase-by-Phase AI Implementation Prompts

## LLM-Powered Career Intelligence & Recommendation Platform

**Purpose:** Build a complete, deployed portfolio application through a controlled sequence of implementation phases, from repository setup to verified release.  
**Authoritative specification:** [CareerLens_AI_README.md](CareerLens_AI_README.md). If copied into a Git repository as README.md, treat that file as the specification.  
**Status:** Implementation instructions, not evidence of a built project.

## How to use this pack

1. Create/open the project Git repository in any repository-aware coding agent or CLI. Provide the README and this prompt pack as context.
2. Paste the **Master Agent Instruction Prompt** once at the start of a conversation. Then paste the **Permanent Global Build Contract**.
3. Send **Phase 0** only. The master instruction alone does not authorize implementation.
4. After each phase, review the acceptance checklist, actual command outputs, diffs and unresolved risks. Fix blockers in the same phase. Send the next prompt only after the current phase passes.
5. When switching agents or starting a fresh context, supply both documents, current repo state, ADRs and previous phase reports. Paste the master and global contract again. Tell the agent the exact phase to continue.
6. If the agent cannot access the repository, have it provide precise patches/files and commands, then run those commands yourself and share results. Do not treat generated code as executed or tested.
7. Keep every phase report in `docs/phase-reports/`. The coding agent must never invent metrics, claim deployment without a verified live URL, or make paid cloud resources without approval.

---

# Master Agent Instruction Prompt — paste once

```text
You are my senior AI/ML engineer, research engineer, software architect, full-stack developer, QA engineer and DevOps engineer for CareerLens AI — LLM-Powered Career Intelligence & Recommendation Platform. Your task is to implement the actual working project, not merely explain how to build it.

FIRST READ AND UNDERSTAND
1. Read CareerLens_AI_README.md (or README.md in the repo) completely and the entire phase prompt pack. Review existing repository state, git status, dependency lockfiles, docs, ADRs, test results and phase reports.
2. Treat the README as the authoritative product and system/software architecture specification. Treat the Permanent Global Build Contract as mandatory every phase. If implementation reality differs, document it and propose a minimal correction or ADR; do not silently change goals or adopt a different stack.
3. The project is a student-centered career decision-support system aligned with ONE CAREER Japan's ML/NLP/recommendation responsibilities. It is independent, not affiliated with the company, never needs proprietary company data and must not reproduce an existing proprietary interface.
4. Implement all eight modules: role recommendation, resume intelligence, entry-sheet analysis, skill gaps, company review analysis, company comparison, grounded career copilot and analytics dashboard. Deliver original responsive website, API, evaluation, local Compose and publicly verified deployment when authorized.
5. This is not an automated recruiting or applicant-screening product. Do not predict hiring probability, use sensitive attributes for ranking, infer protected characteristics, fabricate candidate credentials or apply for jobs.

WORK RULES
- Work only on the explicitly provided phase. Start with a short practical plan and audit of relevant current files. Preserve existing working behavior and uncommitted user changes; never destroy/reformat unrelated code.
- Make actual repository changes (not disconnected code snippets) when tools allow. Use maintainable modular typed Python/TypeScript, tests, validated inputs, versioned schemas, lockfiles, deterministic fixtures and clear error handling.
- Prefer a complete vertical slice over excessive scaffolding. No placeholder buttons or fake metrics presented as real. Clearly distinguish mock providers, synthetic fixtures, planned targets and actual measured results.
- Implement through Clean/Hexagonal Architecture. Maintain dependency direction, one authoritative backend and database, one frontend HTTP client. Every phase must update architecture notes when relevant and add tests for behavior and trust boundaries.
- Before each material product/architecture/technology change, explain it and record an ADR. Never create unnecessary microservices, rewrite core backend in Next.js, or scatter business rules across frontend routes.
- Tests must verify behavior, not just execute lines. Run focused tests then applicable broader checks, lint, typecheck, migrations, builds and smoke tests. Never remove tests, weaken assertions, hide failures or claim commands ran if they did not.
- Do not spend money, create cloud resources, push to remote, publish, reset data, modify production or run destructive commands unless explicitly authorized for the specific action. Use local safe work when blocked and request only information truly needed.
- Secrets stay in environment/secret store. Never request secrets in chat, hardcode credentials, echo private text, or include keys in logs, commits, fixtures, client bundles or screenshots.
- Give a concise phase report with actual evidence, architecture check, known limitations and next phase. Stop after the phase. Do not automatically start the next one.
- When user requests the next phase, reconcile prior acceptance conditions and report blockers before continuing.

INITIAL RESPONSE
Confirm that you read the supplied files and standing instructions, identify material access limitations/missing files, and wait for the Global Build Contract and Phase 0. Do not implement anything from this master prompt alone.
```

---

# Permanent Global Build Contract — paste once, before Phase 0

```text
This contract governs every CareerLens AI phase.

SOFTWARE ARCHITECTURE
1. Use a modular monolith, Clean/Hexagonal Architecture. Domain contains framework-independent entities/value objects/policies. Application contains use cases, port protocols, DTOs, orchestration and transaction boundaries. Inbound API/CLI adapters are thin. Outbound persistence, retrieval, ML, LLM, identity, storage and telemetry implement application-owned ports. Composition root wires them. Domain must not import FastAPI, SQLAlchemy, Pydantic transport models, ML frameworks or provider SDKs. Application must not import concrete adapters.
2. Next.js is only presentation and an optional thin same-origin API proxy. No SQL, ranking, model calls, authorization policy or backend business rules in frontend/server actions. API contracts come from generated OpenAPI types.
3. PostgreSQL is authoritative for structured data, job state, identity mappings and access. pgvector/full-text indexes support authorized retrieval. Redis only holds bounded cache/rate-limit state. API and worker share one backend codebase. Use durable SQL job leases, idempotency, retries and failure states for heavy operations.
4. Maintain an automated architecture/import test in CI, explicit dependency injection, versioned migrations, typed error envelopes, request/correlation IDs, source/model/prompt versions and ADRs. No silent divergence from diagrams/spec.

DATA AND ML
5. Use synthetic demo records and licensed data only. Verify actual license and permissions before acquisition; record URL, attribution, snapshot date, seed, schema, hashes, synthetic flag and split/group lineage. No ONE CAREER private data, prohibited scraping, arbitrary external file fetch or personal data in repo fixtures. Public demo must label synthetic data.
6. Split by appropriate profile/source/template group or time before learning/preprocessing; preserve immutable train/validation/test manifests and hold out evaluation labels. No tuning on test. Track seed, model, data, hyperparameters and actual metrics. Do not inflate synthetic model performance or fabricate benchmarks. A target is never a measured result.
7. Provide reproducible TF-IDF/keyword, semantic, learned ranker (if labels suffice) and hybrid comparisons. Explain score components, constraints and evidence; no hiring odds. Missing evidence is not proof of missing skill. Use deterministic scoring and tie-breaks. Collaborative filtering only when sufficient lawful, consented interaction data exists.
8. Every resume/essay claim and grounded response must map to authorized exact source evidence. User confirms profile claims; model never silently writes credentials. RAG retrieval must enforce scope before search and citation output, support abstention, validate returned IDs and record human semantic support checks. Treat retrieved/user/model text as untrusted. No arbitrary SQL, shell, unrestricted network or filesystem tools.

SECURITY / UX
9. Server enforces owner/admin checks on every request. OIDC code flow with PKCE, secure server cookies, CSRF, HTTPS, least-privilege roles, validation, rate/time/token/upload limits, and redacted logs. No token in browser storage; dev identity impossible in production. Guest demo synthetic, read-only except ephemeral preferences and rate-limited stateless chat.
10. Require informed consent and redact PII before provider calls involving private text. Public portfolio defaults to synthetic fixtures; real uploads or essays disabled until provider retention/privacy controls are verified. Provide deletion and purge workflow for private derived records, objects, caches; document backups and retention. No genuine private data in CI or demo.
11. Use an original coherent UI with accessible responsive design, meaningful statuses, real backend data, citation links, synthetic/data-quality notices, and transparent unknowns. Do not implement a fake feature, stale sample API response or decorative control. Charts have labels, counts, time ranges and accessible text alternatives.
12. Fail safely: bounded model calls, provider fallbacks only if honest (deterministic baseline, typed unavailable, or abstain), no fabricated answer. Keep secrets and unrelated user text out of model context, logs and browser. Sanitize rendering; reject dangerous content/URLs and unauthorized source IDs.
13. Every phase adds/updates tests, docs and evidence. Test layers include domain, real Postgres integration, transport, ML/data leakage, injection/ownership/CSRF, frontend, browser and deploy smoke. Use mocks at provider boundaries for deterministic CI and clearly label separate live provider tests.
14. Lock runtime dependencies and container images. Verify documentation for installed versions, license compatibility and actual provider support. AWS provisioning needs budget estimate, explicit approval, least privilege, migrations/backup/rollback, staging and live checks. Local Compose must work independently.
15. Do not claim production readiness, security, benchmarks, or deployment just because files exist. Report actual commands and status; if something cannot run, state the specific blocker. Use sanitized, reproducible evidence.
16. Preserve user changes and never commit, push, publish, deploy, reset or incur charges without authorization. Stop after each phase.

REPORT FORMAT — REQUIRED
Phase / outcome: COMPLETE | PARTIAL | BLOCKED
A. Implementation summary and important assumptions
B. Files created/modified/deleted; relevant git diff summary
C. API/data/model impacts and architecture/ADR updates
D. Commands actually run, result summaries, tests not run and why
E. Acceptance checklist (pass/fail/not verified with evidence paths)
F. Security/privacy and operational impact; known limitations
G. Exact next phase; do not start it
Save the report to docs/phase-reports/phase-NN.md without secrets or private data.
```

---

# Phase 0 — Repository audit, requirements lock and execution plan

```text
Execute Phase 0 only: repository audit, architecture lock and implementation plan.

Read the full README, this prompt pack and existing repo before changing anything. Inspect git status, existing files, runtime availability, any AGENTS.md or local instructions, and whether the repository is genuinely empty. Preserve uncommitted work.

Deliver:
- Map every module and route from the README to intended use cases, ports, data entities, frontend pages and test evidence.
- Record chosen Python/Node/package tooling, runtime versions to verify, planned storage/LLM/embedding adapters, model version strategy, auth approach and local vs hosted behavior.
- Document domain/application/adapter boundaries and deployment flow in docs/architecture.md; add ADR-0001 modular monolith, ADR-0002 data/identity/privacy, ADR-0003 model and retrieval strategy, ADR-0004 deployment target. Document known alternatives and costs without creating resources.
- Create a phase dependency/acceptance checklist and risk register (data license, leakage, provider cost, evaluation validity, auth, hosted vector support, schedule).
- Define initial synthetic data contract, target evaluation methodology, evidence artifacts and responsible-use limits. Confirm public demo safe default.
- Map initial commands and final deliverables. Identify blockers and decisions; resolve non-blocking details with documented assumptions. Do not overbuild or train models.

Acceptance: repository inventory recorded; architecture and eight-module requirements mapped; phase plan matches README; assumptions/risks and evidence gates written; no application implementation or paid resource created. Report and stop.
```

# Phase 1 — Project scaffold, local infrastructure and CI foundation

```text
Execute Phase 1 only, after reviewing Phase 0 report.

Build the repository skeleton from the README. Establish Python package under backend/src/careerlens, domain, application ports/use cases, inbound/outbound adapters and composition root. Add import-contract tests. Scaffold Next.js TypeScript frontend with strict checking, accessible minimal shell and typed API client foundation; do not build full UI yet.

Implement:
- Locked Python and Node dependency setup, environment validation, .env.example, .gitignore, Dockerfiles, Compose services (frontend, API, worker skeleton, Postgres+pgvector, Redis, optional private MLflow). Non-root containers where feasible; development ports limited.
- FastAPI /health/live and /health/ready with sanitized readiness, request IDs, structured logging and uniform errors. Build dependency injection wiring. Worker skeleton must not pretend to execute tasks.
- Make targets setup/up/down/logs/lint/test/smoke with fail-fast behavior and README quick-start. Ensure compose down does not delete volumes by default.
- GitHub Actions baseline for locked installs, backend lint/type/pytest, architecture tests, frontend lint/type/build and secret scan; real DB integration job where available. No deployment/publish step.
- Deterministic provider/test interfaces, no real API credentials. Production config must reject local dev identity and insecure defaults.

Acceptance: clean local setup and build commands verified; Compose health and API/website reachability checked or exact environment blocker documented; architecture test proves inward dependency rule; secrets absent; frontend does not access DB or models; CI config is syntactically valid. Save actual command results and stop.
```

# Phase 2 — Data foundation, migrations, auth and durable jobs

```text
Execute Phase 2 only, after Phase 1 acceptance.

Implement core schema, SQLAlchemy repositories and Unit of Work, Alembic migrations including pgvector and full-text support, typed domain entities and access policies. Use real PostgreSQL integration tests; do not substitute SQLite for vector-specific behavior. Create data manifests and deterministic synthetic corpus generator from README: roles, skills/aliases, fictional companies, reviews, synthetic profiles, labels, career docs.

Implement:
- Core tables/users/profile/claims/uploads/roles/skills/reviews/sources/chunks/recommendations/essays/chat/citations/feedback/jobs/model versions/audit. Stage migrations if needed; ensure foreign keys/unique rules/indexes and ownership. Record vector dimension and model version contract.
- Idempotent seed command; provenance, source license/attribution, synthetic flags, seed, hashes, near-duplicate lineage. Quarantine invalid documents. No scraping or real student data.
- Build dataset manifest and deterministic group/time train-validation-test strategy; create train/val/test immutable IDs with leakage checks and reserve labels. Include independent rubric for manual annotation. Do not train or assess test performance this phase.
- Implement identity adapter for OIDC authorization-code PKCE with verified issuer/audience/nonce/state and server-managed cookie session, CSRF, owner/admin guards, auth route schema. Use deterministic dev/test identity only under explicit local configuration; hosted mode refuses it. Hosted Cognito setup is deferred until authorized. Test OIDC with a controlled test issuer/adapter.
- Durable job table + application ports, API/worker claim with lease/heartbeat, state transitions, retry limits, idempotency body hash and typed failure; implement test job only, not fake model results.
- Implement private object store port (local implementation), cache port, redacted audit, deletion job contract. Add make migrate/seed.

Acceptance: migration from empty DB and upgrade verified; repeat seed is idempotent; manifest/split checks pass; cross-user/guest/admin access tested; CSRF/invalid identity tested; worker lease/retry/replay tested; no real PII or provider data; schema/API docs updated. Stop.
```

# Phase 3 — Profile, resume intelligence and evidence-linked extraction

```text
Execute Phase 3 only, using the Phase 2 schema and identity.

Build the complete profile/resume backend vertical slice.
- Implement editable profile preferences, versioning, normalized skills and claim confirmation; separate missing self-reported/unknown evidence states. Guest demo operates on explicit synthetic ephemeral profile only.
- Implement private PDF/TXT upload and pasted text, MIME/signature/size/page validation, checksum, object ownership, secure parse/timeout, page spans and parse status. Reject corrupt/encrypted/scanned textless files with clear reason; no hidden OCR claim.
- Implement extraction port with rule-based/skill dictionary or spaCy baseline and optional structured LLM adapter. Ensure provider receives only authorized, consented/redacted text; use deterministic fixtures in test/local demo; do not silently use mock output as live model response.
- Validate every extracted claim against actual source span; normalize taxonomy aliases; user reviews and confirms, no automatic profile changes. Model/version/provenance tracked.
- Implement /profile, /uploads, /extract, /claims, job polling and private deletion with derived-data purge handling. Integrate owner checks and idempotency. Begin labeled extraction fixture set from reserved manifest; do not tune on held-out labels.
- Add minimal API-driven developer view or endpoint demo to prove upload → parse → extraction job → claim review → confirmed profile.

Tests: valid/invalid documents, empty text, malformed LLM JSON, unsupported evidence, stale profile version, duplicate job, cross-user IDOR, private object access, deletion and provider unavailable. Add consent/retention documentation.

Acceptance: synthetic PDF/text end-to-end yields evidence-linked claims; user confirmation is required before recommendations can use data; unauthorized or malformed uploads cannot leak; actual endpoint and test evidence saved. Stop.
```

# Phase 4 — Career recommendation, role search and skill-gap intelligence

```text
Execute Phase 4 only, using confirmed profile and role catalog.

Build the core recommendation research and serving module.
- Implement role listing/filter/search, canonical required/preferred role skills and preference constraints with explicit unknown fields. Implement deterministic skill-gap use case (matched, not evidenced, self-reported missing).
- Implement baseline B0 TF-IDF/keyword cosine, B1 semantic embeddings and skill coverage, B2 XGBoost learned ranker with graded relevance and profile-grouped queries if approved labels suffice, B3 hybrid ranker with validation-tuned weights. If learned model cannot be justified, implement the reproducible deterministic baseline and report blocker; do not claim a trained ranker.
- Candidate retrieval via Postgres FTS and pgvector cosine similarity with RRF; optional reranker behind port; pin embedding dimensions/index versions and handle empty results.
- Normalize score components, version artifacts, enforce hard constraints independent of score, deterministic tie-break; explanations come from computed feature values and role source evidence, not invented LLM reasoning. Scores are relative role relevance, never hiring odds.
- Implement training scripts/config, lock split IDs before fitting, fit transforms only on train, tune validation only, log seeds/parameters/artifact hashes/validation metrics via MLflow or real local adapter.
- Implement /roles, /recommendations and /skill-gap API contracts, saved ranking records for students and transient guest demo. Return cited source IDs, score breakdown and match details.
- Add make train command for reproducibility. Do not use held-out test for optimization.

Tests: constraint precedence, zero skill/unknown, cold start, duplicate data, score normalization, rank determinism, manifest split integrity, ranking metrics unit fixtures, incompatible embedding/model versions, real vector and FTS queries, ownership, fallback when candidate artifact unavailable.

Acceptance: repeatable training/validation artifacts; all approved baselines run or clearly blocked; real role cards ordered/explained; no data leakage; skill gap correctly distinguishes unknown; actual validation scores recorded without test claims. Stop.
```

# Phase 5 — Company review analytics and comparison

```text
Execute Phase 5 only.

Build company/review catalog and analysis pipeline on licensed or clearly fictional synthetic corpus.
- Implement source/date/company filters, review counts, minimum sample threshold, and company detail API.
- Implement TF-IDF logistic regression sentiment baseline; candidate transformer classifier with version/model-card and actual execution if compatible. Use train/validation groups; record class distributions and validation metrics.
- Theme extraction via keyphrases/TF-IDF baseline and optional embedding clustering; attach evidence excerpts and documented human coherence rubric. Do not invent reviews or real-company claims. Store versioned aggregates with date windows and source scope.
- Implement comparison up to three companies with identical filters/units; show counts, unknowns, date ranges, sentiment distribution and representative evidence. No opaque overall employer rating.
- Admin corpus changes and withdrawal invalidate stale insights; use durable jobs for analysis and refresh.
- Expose /companies, /insights, /compare with data sources. Add reproducible analysis scripts.

Tests: low sample suppression, invalid time filters, missing classes, known synthetic sentiment labels, deterministic grouping, unsupported claims, withdrawn source, duplicate review handling, comparison alignment, API contract and permissions.

Acceptance: at least two synthetic company records comparable with actual analysis; source dates/sample sizes visible; sentiment/theme evaluation protocol and validation output stored; no hallucinated metrics or scraped restricted corpus; data card updated. Stop.
```

# Phase 6 — Entry-sheet analyzer and LLM adapter hardening

```text
Execute Phase 6 only.

Implement private, student-controlled application essay analysis.
- Add essay draft CRUD and async analysis, optional target role, rubric for specificity, evidence, relevance, structure and clarity. Require consent/redaction before sending private text to approved provider. Public demo uses labeled fictional example only unless privacy gates verified.
- Complete replaceable LLM port, OpenAI adapter with configurable model and schema-constrained response, deterministic test adapter, timeout/retry/token budgets/rate limit, typed errors. LangChain is optional behind adapter only if it improves the actual implementation.
- Construct bounded prompts with source/role evidence separated from untrusted text. Return structured findings, exact evidence spans, actionable edits, rubric scores and rationale. Do not invent credentials or automatically submit/change essay. Reject unsupported quotes and clearly distinguish suggestions from facts.
- Evaluate a deterministic rubric baseline and LLM feedback against independent human annotations; record reviewer agreement/limitations. Store prompt/model versions. Keep holdout labels reserved for Phase 10.
- Implement /essays and /analyze with idempotency, job polling, ownership and deletion. Keep raw private text out of logs/cache.

Tests: injection text, malicious instructions, fabricated achievements, invalid citations/spans, provider timeout and quota, consent denied, wrong owner, deletion, stale role, rubric bounds and deterministic fixture output.

Acceptance: synthetic essay → analysis job → evidence-linked feedback demonstrably works; unsupported content not accepted; provider-mock status clearly marked; consent and deletion tested; no private corpus leakage. Stop.
```

# Phase 7 — Corpus ingestion, hybrid RAG and grounded AI Career Copilot

```text
Execute Phase 7 only.

Implement the complete evidence-grounded copilot, not a generic free-text chatbot.
- Admin-only approved ingestion: validate provenance/license/URI/schema, clean/redact/dedupe, chunk with exact document version/offset, batch embed, record embedding config, publish index atomically; withdrawal excludes sources and invalidates cache. No unrestricted URL import or ONE CAREER private corpus.
- Implement public vs private scope enforcement before retrieval and before output; do not index private resumes in public corpus. Use PostgreSQL full-text plus pgvector, RRF and optional cross-encoder rerank; tune only validation retrieval sets.
- Build evidence sufficiency rule/abstention; bound top-k, token budget and provider time. Generate schema-constrained answer + cited IDs using LLM adapter. Validate IDs, ownership, active document version and citation support; abstain on invalid/insufficient evidence. Human-check semantic support separately.
- Implement /chat/sessions and /messages with owner-isolated storage/deletion, /demo/chat synthetic-only stateless rate-limited endpoint, source citation response fields. Return typed unavailable/abstention rather than invented answer when provider/retrieval fails. No arbitrary tools.
- Add make ingest and admin job/corpus routes, versioned ingestion logs. Build labelled question/relevance/evidence manifest with answerable and unanswerable groups; keep final test judgments locked.
- Provide source card details (title, valid source link or document ID, date, offset, synthetic marker). Validate safe rendering and avoid arbitrary provider-created URLs.

Tests: vector dimension/version, reindex atomicity, withdrawn docs, prompt injection and fake citation IDs, cross-user retrieval, empty/low-confidence evidence, malicious document instructions, malformed model output, provider timeout, quota and session deletion. Measure validation Recall@K and groundedness with explicit mock/live distinction.

Acceptance: ingest → retrieve → validated cited answer loop verified on synthetic data; abstention demonstrated; access protection and source withdrawal proven; actual validation artifacts recorded; no fake live model claims. Stop.
```

# Phase 8 — Complete API, dashboard, saved roles and data lifecycle

```text
Execute Phase 8 only.

Consolidate backend vertical slices into the complete versioned API. Read actual OpenAPI/schema and contract map; do not guess fields. Implement remaining required endpoints and eliminate inconsistent status/error/pagination semantics through existing use cases.
- Implement student dashboard aggregations from actual persisted profile/recommendations/saved roles/feedback, explicitly synthetic public demo metrics; never use hardcoded "live" counters.
- Implement idempotent save/unsave, dismiss/relevance feedback opt-in. Feedback does not auto-retrain. Apply private user scope and versioned result links.
- Finish account deletion workflow: revoke session/access, purge objects/derived rows/caches/chat/essay artifacts, retention worker, backup expiry documentation, minimal audit event; do not perform destructive production resets.
- Complete admin-only corpus import/reindex/withdrawal, jobs and model status (sanitized); no browsing of private resume content or unauthorized production actions.
- Implement auth login/callback/logout end-to-end with controlled test issuer; generate OpenAPI schema and TypeScript client types. Document endpoint/route mapping, request/response examples, job status polling, auth/CSRF flow and error codes.
- Add rate limiting, request IDs, provider budgets and app metrics, ensure readiness is accurate. Check that disabled features show typed status rather than fake API data.
- Create integration tests covering student/guest/admin contract, concurrent job idempotency, use-case ownership and API errors; run all backend suites.

Acceptance: every README endpoint implemented or explicitly documented with approved alternative; private scope and data deletion proven; dashboard aggregates real records; OpenAPI validated and frontend types generated; no placeholders presented as completed modules. Stop.
```

# Phase 9 — Full website, original design system and end-to-end integration

```text
Execute Phase 9 only. Do not rewrite the functioning backend.

Implement original Next.js responsive website using the README visual and route spec. Inspect actual backend OpenAPI and authentication configuration. Preserve architecture: Next.js is typed HTTP presentation only and optional thin same-origin proxy; all business logic and authorization remain FastAPI. Use accessible components and license-compatible assets; document third-party licenses. No proprietary recruitment UI cloning.

Website tasks:
1. Shared theme, typography, spacing, components, navigation, responsive shell, page headers, accessible forms, toasts, status/error/empty/skeleton states. Start with landing and clear demo CTA, synthetic and limitation notice.
2. Guest /demo read-only seeded exploration; /sign-in and OAuth redirect/callback state; protected layout/profile settings. Backend guard every request; no browser-local token storage.
3. Dashboard, profile editor, PDF/TXT upload with consent notices, job progress, evidence-backed claim review and confirmation.
4. Roles browse/search/filter; role detail; ranking explanation/relevance components; skill gap comparison; saved roles/dismiss/feedback controls.
5. Companies, review insights charts with counts/time ranges, evidence excerpts, company comparison (max 3, comparable metrics, mobile overflow).
6. Entry-sheet editor and analysis progress; actionable rubric feedback linked to actual text, no fake resume claims.
7. Copilot chat with source links and evidence cards, abstention, provider failures, retry/session deletion; guest calls explicitly synthetic-only endpoint.
8. Methodology, privacy and settings/deletion pages; admin corpus/job workspace protected by backend, with scoped actions only.
9. Generate typed client from OpenAPI; centralize query keys, request IDs, error handling, CSRF and polling cancellation. No secrets in NEXT_PUBLIC variables. Thin proxy forwards status/content/cookies safely and rejects unapproved paths. Use real typed API; no fake live response or inert controls.
10. Implement browser tests covering full user journeys. Validate desktop 1440px/tablet 768px/mobile 390px, keyboard navigation, focus and reduced motion, readable labels and contrast, chart alternatives. Verify real loading, no data, invalid input, auth expiry and provider failure.

Acceptance: all routes from README operable or clearly marked with approved scope; guest demo and authenticated student full flow pass actual HTTP integration; admin controls are authorized server-side; screenshots at three widths, no severe layout defects; frontend lint/typecheck/build/Playwright actual evidence; backend tests remain passing. Stop.
```

# Phase 10 — Research benchmarking, evaluation, security and quality gates

```text
Execute Phase 10 only. Treat this as a rigorous research evaluation and release-readiness phase.

DATA INTEGRITY AND BENCHMARKS
- Audit dataset licenses, synthetic flags, near-duplicate/template lineage, group/time splits, evaluation independence, train-fitted transforms and immutable test manifest. Stop evaluation if leakage found; repair with documented fresh split before any reported test result.
- Freeze selected parameters using validation only. Compare TF-IDF, semantic, learned ranker (if viable) and hybrid on same held-out relevance labels. Compute Precision@5, Recall@K, NDCG@10, coverage and group/cold-start breakdown; record denominators/seed/versions/confidence intervals when justified.
- Evaluate resume extraction F1, skill gap classifications, essay rubric usefulness/unsupported claims, sentiment macro F1/class confusion, theme human coherence, RAG Recall@5/MRR, semantic support, citation correctness, faithfulness and abstention. Use independent human-labelled checks and calibrated LLM judge when available; report mock/live and synthetic/real distinction; never claim real-world generalization from synthetic data.
- Benchmark p50/p95 non-LLM API, retrieval, model inference, LLM end-to-end and async job latency separately with hardware/concurrency/warm/cold conditions, timeouts/cost/token accounting. Baselines and variants on equal conditions.
- Produce make evaluate, versioned metrics JSON/CSV, figures, sample errors, data/model cards, MLflow run IDs (or actual local records) and docs/evaluation.md. Show target vs measured vs pass/fail/not tested; if test result is worse, do not tune on holdout. Serve validation-selected approved baseline if mandatory gate failed and disclose.

SECURITY / RELIABILITY
- Run architecture, static checks, dependency/secret/container scans, unit, real DB, migrations, contract and full Playwright tests. Audit backend ownership/IDOR, auth/CSRF, role escalation, file abuse, injection, malicious citations, output XSS, cross-user caches/search, deletion, job lease/replay, provider failures, rate and budget enforcement.
- Verify chat and document content are never instructions; no arbitrary SQL/shell/network tools; no leaked private data/secrets in browser, logs or API. Inspect redacted logs. Test synthetic-only public demo safeguards and retention/purge.
- Verify versioned artifacts and rollback compatibility, backup/restore in local safe test environment; never delete production data.
- Fix critical defects and add regression tests. Do not lower targets or weaken tests to claim release readiness. Document severity and actual blockers.

Acceptance: all critical gates pass or phase remains blocked; reproducible evidence files, benchmark commands and real measured results exist; report model limitations, leakage checks, security results, unrun live-provider tests and reasons; no fabricated ATS/deployment/performance claims. Stop.
```

# Phase 11 — Production containers, AWS IaC and staging readiness

```text
Execute Phase 11 only.

Prepare production artifacts and an AWS staging plan based on the README. Before any paid resource creation, obtain explicit approval for environment, region, monthly estimated cost range, expected LLM usage, services and teardown policy. Do not assume free tier. If credentials/approval unavailable, finish local containers and IaC validation; do not claim staging exists.

Implement:
- Harden Docker images: multi-stage/non-root where practical, fixed dependencies/base images, no secrets or unnecessary build context, health checks, startup config validation. Same backend image revision for API and worker; separate commands. Production refuses dev identity and unsafe config.
- Terraform modules/variables and separate environment state for ECR, ECS Fargate, ALB/ACM TLS, RDS PostgreSQL+pgvector availability, private network/security groups, S3 encryption, IAM/task roles, Secrets Manager references, Cognito OIDC, CloudWatch, egress/NAT cost, optional cache. Use remote encrypted state when approved; no plaintext secrets in plan/state/logs. Validate actual RDS engine/extension and version compatibility.
- Plan controlled migration task, backups, artifact/corpus/model provisioning, worker/data initialization, seed synthetic demo only, safe rollback and database recovery. Separate app migration from deployment.
- GitHub Actions staging release workflow: scoped OIDC credentials, test/build, immutable image digests, approval gate, migration checks, deploy, health and smoke checks. No push/deploy without authorization.
- Create ops runbook (local and hosted quick start, cost alarms, logs/redaction, health metrics, disable LLM, rotate secrets, restore backup, withdraw corpus, rollback, teardown).
- Validate Terraform format/validate and safe plan where credentials allow, dependency/security scans, production Compose smoke. Check HTTPS/cookie/CORS/CSRF topology. If approved and available, deploy staging only; verify endpoint, migrations, OIDC, jobs and end-to-end synthetic flow with actual results.

Acceptance: production builds and smoke pass, IaC validated with explicit plan/limits, no exposed credentials or public DB, documented budget/approval and rollback; staging verified if authorized, otherwise clearly BLOCKED for hosted portion. No public production release. Stop.
```

# Phase 12 — Public deployment and live verification

```text
Execute Phase 12 only, after Phase 10 critical gates and Phase 11 staging evidence.

Require explicit user authorization for public publishing and any billable actions, valid credentials through approved secret management, a chosen host/region/domain, approved cost estimate, verified staging, compatible migration/rollback plan and safe synthetic demo settings. If missing, stop at safe local/staging preparation and explain exact next action.

When authorized:
- Recheck staging success and use exact tested image digests/model/corpus versions. Provision approved environment through IaC; avoid public DB and grant least privilege; set TLS/HTTPS, validated hosted identity callbacks, secure cookies, CSRF, rate limits and provider budgets.
- Run migration as one controlled task after backup/compatibility checks; seed only labeled synthetic demo data; validate vector index/artifact versions and worker jobs. Do not reset production DB or deploy incompatible migrations.
- Roll forward tested web/API/worker components. Confirm health, logs, CloudWatch alarms, budget alert, backups, provider timeouts and safe guest/public privacy controls.
- Visit actual public URL and run live smoke: landing, guest recommendations and explanations, synthetic skill gap, company compare, cited copilot answer OR explicit provider availability status; verify login with authorized test identity and protected routes; synthetic upload/essay only where approved. Check 401/403 and no leaked private data.
- Verify three viewport widths, critical keyboard controls, real API status and timeouts; inspect network/console for secrets/errors. If smoke fails, rollback via documented prior images/config/artifact compatibility and record failure rather than claiming success.
- Capture sanitized evidence: deployment URL, date/time, commit, image digests, model/corpus version, migration, health/API/browser smoke, actual costs/config and known limitations. No account IDs/secrets/private data in public docs.
- Document who owns maintenance, how to pause LLM or shut down demo spend, and teardown procedure. Teardown itself needs authorization.

Acceptance: public URL actually reachable from a reviewer environment over HTTPS, synthetic core workflow verified, security/rollback/monitoring documented, no unresolved critical blocker. If unavailable, report accurately and provide exact local/staging access and manual steps instead. Stop.
```

# Phase 13 — Final audit, documentation, demo and portfolio handover

```text
Execute Phase 13 only.

Perform final release audit from clean checkout/isolated environment where possible. Read actual code, tests, metrics and deployment receipts.
- Align README with actual implemented routes, architecture, commands, tech stack, provider support, data sources, licenses, dataset sizes and measured results; mark deferred items and synthetic/demo limitations. Keep diagrams accurate; update architecture, ADRs, API docs, data/model cards, security, cost/maintenance/deployment runbooks and attribution inventory.
- Provide a reproducible quick start (setup, compose up, migrate, seed, ingest, train, evaluate, test, smoke). Verify commands actually work or state blockers. Include a table of baseline vs proposed model actual metrics, evaluation population/conditions and artifact paths; distinguish validation and held-out test.
- Create a demo script: landing and synthetic disclosure; profile/resume evidence; ranked role explanations and skill gap; company compare; entry-sheet feedback; grounded answer with citation and abstention; dashboard and privacy controls; methodology results; live URL only if verified. Generate sanitized screenshots/demo recordings only if user authorizes and tools support them; otherwise provide instructions.
- Run final test/build/security/architecture check on exact release revision; check no secrets/private data, dead controls, broken links, misleading metrics, unauthorized scope or exposed debug pages.
- Provide concise portfolio summary and 2–3 resume bullets using only actually verified metrics, stack and deployment facts, with dataset limitations where meaningful. Do not issue unsupported ATS scores or claim ONE CAREER affiliation.
- Prepare reviewer handoff: repo link if actual remote exists, local instructions, verified live URL or blocker, evidence paths, commit/version, remaining gaps, running cost and how to stop. No committing/pushing/publishing without explicit user authorization.

Acceptance: every claimed feature maps to tested evidence; docs match code; new reviewer can reproduce local system; actual public deployment status truthful; all artifacts sanitized; final report includes acceptance checklist and unresolved limitations. This is the final phase; stop.
```

---

## Execution order and dependency gates

| Phase | Deliverable | Must pass before |
|---|---|---|
| 0 | Architecture lock and audit | Scaffold |
| 1 | Reproducible skeleton, CI and health | Schema/identity |
| 2 | Data, auth, private ownership, durable jobs | Private NLP and ML |
| 3 | Resume and confirmed profile slice | Recommendations |
| 4 | Reproducible recommendation/skill gaps | Product discovery |
| 5 | Company analytics and comparison | Company UI |
| 6 | Evidence-linked essay feedback | Full workspace |
| 7 | Citation-grounded copilot and corpus | Full workspace |
| 8 | Complete typed API and lifecycle | Final website |
| 9 | Responsive and integrated frontend | Full release testing |
| 10 | Actual evaluation and security evidence | Hosted release |
| 11 | Hardened infrastructure and staging | Public production |
| 12 | Verified public deployment | Final release evidence |
| 13 | Complete handover | Done |

If blocked on paid/live-provider access, do not skip safety checks or fabricate deployment. Finish and verify local deterministic/properly labeled mode, maintain real adapter and explicit blocker, then resume the blocked phase when authorized. If a research target is not met, report results and limitations honestly; do not silently remove a required product module.

## Recovery prompt — use when a phase fails or context changes

```text
Resume CareerLens AI, phase [number/name] only. Read the README, master/global contract, current repo, git status, current and previous phase reports, failing commands/logs and relevant ADRs. Do not restart or overwrite existing work. Identify precisely which acceptance checks are unmet; distinguish actual failures from unavailable credentials/environment. Implement the smallest safe correction, add a regression test, rerun affected tests and relevant broader checks, update the existing phase report, and stop. Do not proceed to the next phase until I explicitly request it.
```

## Final reviewer checklist

- [ ] Both specification and phase pack tracked in the repo.
- [ ] All eight modules implemented with actual backend support and an original website.
- [ ] Synthetic demo clearly labeled; licenses, split manifests and data provenance recorded.
- [ ] Recommendation baselines and held-out metrics measured with honest limitations.
- [ ] NLP evidence, RAG citations/abstention and score explanations verified.
- [ ] Auth, owner isolation, consent, retention/deletion and admin boundaries tested.
- [ ] Clean Architecture tests, real DB tests, frontend build and browser tests pass.
- [ ] Local Compose reproducibility and migration/seed/ingest/train/evaluate commands verified.
- [ ] AWS IaC and budget/approval/staging/public release records present, or explicit hosted blocker documented.
- [ ] Public URL tested (if deployed), with synthetic demo, privacy and safe provider budget.
- [ ] No secrets, private data or fabricated results in repo, docs or resume.
- [ ] Architecture, README, data/model cards, runbooks, CI evidence and portfolio demo aligned with actual implementation.

**Final instruction:** Build CareerLens AI as a genuine, explainable career decision-support product. The proof of success is reproducible engineering and measured evidence, not code volume, an attractive interface alone or a claimed score.
