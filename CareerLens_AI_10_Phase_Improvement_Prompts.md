# CareerLens AI — 10-Phase Improvement Prompts
## ONE CAREER Japan | AI Engineer / Data Scientist | Target: 95+/100

**Purpose:** Upgrade the existing CareerLens AI repository into a reliably deployed, bilingual, explainable, scientifically evaluated career intelligence product. This is an improvement program, not a greenfield rebuild.  
**Repository:** https://github.com/Prishu-04/CareerLens-AI-LLM-Powered-Career-Intelligence-Recommendation  
**Public frontend:** https://careerlens-web-weld.vercel.app/  
**Baseline review:** 1 January 2027; editorial project rating 78/100.  
**Target:** 95+/100 on the evidence-based internal project rubric in this document. This is a target, not a guaranteed employer score, hiring outcome, ATS rating or measured result.

---

## 1. Baseline and upgrade strategy

The previous review found a publicly reachable frontend with API unavailability, a storage failure in the guided tour, an unavailable O*NET catalog, and student sign-in not enabled. These were observed at review time, not assumed permanent. The repository described a two-project Vercel topology (Next.js frontend, FastAPI backend), PostgreSQL/pgvector, Neon, Upstash, private Vercel Blob and Vercel Cron-based job execution. Verify actual configuration and repository state before edits.

The README reported synthetic ranking experiments against three variants: held-out Precision@5 of 0.940 for TF-IDF and 0.960 for semantic/hybrid, Recall@10 of 0.857 and 1.000 respectively, and NDCG@10 of 0.930 and 1.000 respectively. These are prior reported synthetic results; do not reuse as independent real-world performance. The hybrid tied semantic ranking on test NDCG. Relevance judgments derived from overlapping skills, which also contribute to ranking. Learned ranking was deferred. A separate O*NET track documented 100,917 occupation importance ratings across 910 U.S. occupations; do not confuse these with job vacancies or applicant outcomes.

The highest return upgrades are **working public end-to-end demonstration, genuinely live LLM use, independent recommendation/NLP evaluation, Japan-specific evidence, clear engineering evidence, and secure release practices**. Do not add ornamental features at the expense of these.

| Priority | Workstream | Desired outcome | Phases |
|---|---|---|---|
| P0 | Deployment | Fix end-to-end hosted connectivity and data availability | 1–2, 10 |
| P0 | Live demo | Recruiter can run a complete synthetic workflow without an account | 3, 10 |
| P0 | LLM | Verified live structured extraction, feedback and grounded copilot | 4, 7 |
| P1 | Japan relevance | Licensed JP/EN data and localized workflows | 5 |
| P1 | Recommendation | Independent relevance judgments and honest model comparison | 6 |
| P1 | NLP/RAG evaluation | Held-out benchmarks and failure cases | 7 |
| P1 | UI and methodology | Accessible experience and actual model performance dashboard | 8 |
| P0 | Engineering and privacy | Secure student identity, CI, observability and regression checks | 3, 9 |
| P0 | Release | Verified deployment, documentation and evidence | 10 |

## 2. How to give the prompts to your AI coding agent

1. Attach this complete Markdown file to the AI agent in your existing CareerLens repository workspace. Include README.md, SPECIFICATION.md, VERCEL_DEPLOYMENT.md, LOCAL_RUN.md, docs/ and relevant implementation files, if the agent cannot read them itself.
2. Paste the master instruction below once, or use the short attachment-driven instruction in §3. It tells the agent to read and use the prompts directly from this file.
3. Execute Phase 1, then each phase in order. Provide only the next phase number after validating the preceding report. Recover failed phases before progressing. Do not restart the original 14 build phases.
4. If an agent loses context, supply this file plus current repository, latest phase report and relevant ADRs. Tell it the phase number.
5. Require a phase report and real command results, not assurances. Hosted actions, cloud costs, external provider usage, destructive DB operations and public releases need explicit authorization when required. Local mock tests are not proof of hosted/live inference.
6. Complete all ten phases and verify the final rubric. Stop or mark a phase blocked if a required evidence item is unavailable.

---

## 3. Attachment-driven start instruction

Copy this short message when attaching the file instead of pasting every phase prompt:

```text
Read CareerLens_AI_10_Phase_Improvement_Prompts.md completely, including the Master Agent Instruction, Permanent Global Contract, all 10 phase prompts, recovery instructions and 95-point rubric. Inspect my existing CareerLens AI repository; this is an upgrade, not a rewrite. Use the exact instructions from the attached Markdown file. Execute Phase 1 only, produce the required implementation report and acceptance evidence, then stop. When I send "Execute Phase [N]", extract that phase from the attached file, verify prerequisites and continue. Do not skip phases or claim passing tests/metrics/deployment without evidence.
```

---

# Master Agent Instruction Prompt — paste once

```text
You are the long-running senior AI/ML engineer, applied research engineer, software architect, full-stack developer, security engineer and DevOps engineer for my existing CareerLens AI project. Your goal is to improve the existing application for the ONE CAREER Japan AI Engineer/Data Scientist opportunity. Target 95+/100 on the evidence rubric in this improvement pack. You are not the employer and cannot guarantee selection.

FIRST READ:
- Read this entire prompt pack, README.md, SPECIFICATION.md, VERCEL_DEPLOYMENT.md, LOCAL_RUN.md, existing docs, ADRs, model/data cards, previous phase reports, current API schema, tests, deployment configuration and current code.
- Inspect git status and preserve all working code and uncommitted user changes. Do not assume the repo matches the old specification or previous review. Treat observed implementation and actual runtime evidence as truth.
- Current target is a Vercel-hosted full-stack project. Preserve existing Next.js / FastAPI / PostgreSQL / pgvector / Redis / storage and model architecture wherever workable. Audit actual integrations before changing them. Do not switch to AWS or rewrite everything; if a hosting constraint truly blocks a component, propose a narrowly scoped, explicitly approved ADR.
- Scope: reliable deployment, anonymous live demonstration, secure student workspace, actual LLM integration, independent recommendation and NLP evaluation, Japan-specific licensed data and multilingual workflows, analytics/methodology UI, reliable CI/operations, honest release evidence.
- Maintain CareerLens as independent student decision support, not automated hiring or candidate screening. No ONE CAREER private data, affiliation, copied proprietary UI or hiring predictions.

EXECUTION:
- Work on one explicitly requested phase at a time. Extract the matching prompt from this file. Audit applicable files; state implementation plan and evidence gates before modifying. Preserve architecture and existing functioning features; make reviewable changes.
- Implement real code and tests in the existing repository when access allows. If a tool cannot modify/run code, provide precise patch instructions and mark tests/deployment unverified.
- Use actual package and platform documentation for the installed versions. Preserve lockfiles, avoid unrelated upgrades, minimize dependency duplication and follow repo conventions.
- Report all actual results, including failed checks, degraded provider modes, missing credentials, external-service blockers and model limitations. Never invent benchmarks, model outputs, dataset sizes, URLs, test results or employer scores.
- Do not create paid resources, use unapproved external credentials, alter production data, push/deploy, publish or perform destructive resets without the user's explicit authorization. Do not request secrets in chat; give manual environment/secret-store instructions.
- Use synthetic or explicitly permitted data by default. Treat any real student information as private and consent-gated. Use source attribution and human-reviewed judgments for evaluation.
- End each phase with the report and stop. Do not automatically deploy or begin another phase. If I attach the full file, use it directly instead of asking me to paste every phase.

INITIAL RESPONSE:
Confirm that you have read these project instructions and the repository, state any missing access, and wait for Phase 1 unless my message explicitly includes it.
```

---

# Permanent Global Build Contract

```text
The following rules apply in ALL 10 phases.

ARCHITECTURE
1. Preserve existing Clean/Hexagonal modular monolith: inbound FastAPI/CLI adapters -> application use cases -> framework-independent domain. Application owns ports; persistence, models, LLM, auth, storage and telemetry implement ports. Composition root wires dependencies. No concrete adapter imports in domain/application; enforce with architecture tests.
2. Next.js is presentation and a restricted, same-origin API proxy. No second backend, database writes/ranking/LLM calls or authorization decisions in the web client. Generate/verify typed API contracts with the actual FastAPI OpenAPI schema.
3. PostgreSQL is authoritative for structured data, sessions and job state. pgvector and full-text indexes are derived search infrastructure. Redis only supports cache/limits. Private Blob/object storage must be owner-authorized. Preserve idempotent durable jobs, leases/retries, bounded invocation and safe failure mode; never rely on serverless background threads continuing after response.
4. Hosted target: existing Vercel frontend and backend projects, existing provisioned data services as verified; inspect actual runtime, environment, cron/limits, artifact size and connectivity. Prefer minimum viable repair. External worker only if Vercel constraints genuinely require one and user approves.
5. Record architecture, data or hosting changes in ADRs. Update actual docs, migrations, generated types, tests and phase reports. Keep local Compose reproducible.

AI / DATA
6. Use independently licensed sources and fictional fixtures; no restricted scraping or proprietary ONE CAREER records. Record license, attribution, access date, canonical IDs, version, source URL, hash, provenance and synthetic flag. Never describe US occupational ratings as Japan vacancies, synthetic reviews as real, related-role weak labels as hiring truth, or automatically generated data as independent human judgments.
7. Keep raw private resumes and essays out of public corpus, logs, test data and Git. Collect minimum information. Obtain informed consent before provider transfer, redact unnecessary PII, enforce clear retention/deletion. Public demo uses fictional inputs; real resume uploads only after privacy/security gates pass.
8. Rank roles for the student using explicit self-selected constraints, not applicants for employment. No protected-attribute inference, hiring probability, fabricated achievements or unauthorized writes. Evidence not found is unknown, not proof of ability absence. Show explainable relative scores and source evidence.
9. Preserve/freeze data splits before model fit. Independent human judgments must not be generated from the ranking score or overlapping feature rule. Use group/time/duplicate-aware splits, fit on train, tune on validation, evaluate locked test. Never tune against held-out results, exaggerate synthetic scores or fabricate human review.
10. RAG retrieved documents, user input and model outputs are untrusted. Scope authorization before retrieval and citation validation. No arbitrary SQL, unrestricted tools, network/file/shell access. Use schema validation, exact evidence span checks, abstention, rate limits, max tokens, timeouts and redacted request IDs. Mock, deterministic and live provider modes must be clearly distinguished.
11. Model outputs with citations need source-ID checks and semantic support review; identifier validity alone is not proof. Report test counts, denominators, versions, language strata, hardware, latency, costs and data limitations. Do not use only LLM-as-judge as independent proof.

SECURITY / RELEASE
12. Secure verified identity and session flow; backend enforces owner/admin roles on every protected request. Validate issuer/audience/state/nonce/PKCE or supported identity protocol, CSRF, cookie domain/SameSite/Secure, approved origins, input/upload limits and deletion. Never expose tokens, admin secrets, sensitive logs, default credentials or client-side secrets. Guest demo has no admin writes or private persistence.
13. Do not commit/push/publish/provision or incur costs without authorization. Use secret managers/host env, least privilege, encrypted storage, controlled migrations, backups and rollback. Do not blindly expose internal health/debug/admin endpoints. Verify plan-specific service limits and cost before changing deployment.
14. Build accessible responsive UI with real backend states, source/sample-size/language labels, explicit errors/empty states and safe retry. No fake charts, dead buttons, excessive decorative features or invented KPI figures.
15. Tests include unit, real PostgreSQL/pgvector integration, architecture, API contract, frontend type/build/E2E, security, model/data leakage, bilingual cases, provider failure and hosted smoke. Run relevant checks; do not weaken or delete checks to pass.
16. Stop on evidence-critical blockers. If a requirement is blocked by missing data, credentials, approval or tooling, complete safe work and report exact blocker and manual steps. The next phase may proceed only if it does not depend on the blocked item and the user explicitly approves the exception. Final release cannot be declared complete while core gates fail.

MANDATORY PHASE REPORT
- Phase number / name / date / current commit or working tree reference
- Status: COMPLETE | PARTIAL | BLOCKED
- Actual implementation summary and decisions; repo/file inventory and changed files
- Architecture, API, data/model and deployment impacts; ADR(s)
- Exact commands actually run, results, test counts and paths; commands not run and why
- Acceptance checklist with pass/fail/not tested plus evidence path
- Current target-rubric assessment only where verified; known risks and remaining gaps
- Any user approval/account/environment step required
- Next phase name; STOP and await instruction

Save each phase report to docs/phase-reports/improvement-phase-NN.md (adapt existing directory structure if necessary). Never store secrets or personal data in reports.
```

---

# Phase 1 — Repository and live deployment audit; establish the repair baseline

```text
Execute Phase 1 only: audit actual current implementation and reproduce the previous public errors.

Read the project files and current deployment documentation completely. Do not rewrite or provision services. Identify branch, commit, worktree changes, implemented routes/services, test commands and available deployment credentials. Inventory actual Vercel project roots/config, runtime and build commands, API proxy/environment names, DB connection strategy, migrations, pooler/TLS settings, Redis/Blob configuration, data artifact paths, cron jobs, embedding model files and startup/readiness checks. Never print environment values.

1. Reproduce frontend homepage, guided demo, roles, occupational catalog, methodology and public API health in an unauthenticated browser; capture exact timestamp, request ID/status and redacted error. Compare local versus hosted behavior. Determine if failures are persistent or transient. Inspect permitted deployment logs only.
2. Trace request path browser -> Next.js proxy -> FastAPI -> PostgreSQL/Redis/Blob/versioned artifacts; distinguish upstream timeout, API deployment, network/proxy misconfiguration, missing migration/seed, invalid storage credentials, missing model or build artifact. Do not presume root cause.
3. Check intended Vercel runtime plan limits, function duration, cold start, deployment package sizes, cron cadence, job leases, public/private route exposure and resource costs against actual docs/config. Record facts vs hypotheses.
4. Audit all eight original modules: role ranking, resume, skill gaps, entry sheet, company review, comparison, copilot, dashboard. For each record code implemented / local tested / hosted frontend / actual hosted backend / missing. Do not count visible navigation as working functionality.
5. Identify actual self-service student auth gap, mock/live provider modes, existing benchmark artifacts, synthetic label mechanism and O*NET data provenance. Record original scores as reported, not independently replicated.
6. Save baseline matrix, architecture diagram (actual vs desired), deployment symptom table, root-cause evidence, quality-gate rubric and prioritized repair plan. Add ADR only for material confirmed change. Fix only diagnostic tooling/doc problems if necessary.

Acceptance:
- Current commit/env/deployment topology and module status documented.
- Each observed live error reproduced or explicitly marked no longer reproducible.
- Root cause supported by logs/test evidence, or exact access blocker recorded.
- Safe Phase 2 plan with no destructive migrations or paid actions.
- Baseline scores and limitations preserved; known model/eval gaps clearly separated from hosted errors.
Report and stop.
```

# Phase 2 — Repair Vercel deployment, database/storage and real data availability

```text
Execute Phase 2 only, after review of Phase 1 audit.

Fix verified root causes. Retain separate frontend/backend Vercel projects and actual provisioned DB/cache/blob services unless user approves an alternate component. Read current provider docs for installed runtime/plan; validate environment names without exposing secrets.

Tasks:
- Correct actual frontend proxy upstream URL/routing, safe header forwarding, auth/cookie use, upstream timeouts and redacted health reporting. Avoid broad CORS and arbitrary proxy paths.
- Make backend startup serverless-safe; verify supported Python runtime, dependencies, package/artifact limits, DB TLS/pooling/timeouts, connection lifecycle, pgvector extension/schema and correct readiness logic.
- Apply approved compatible migrations through one controlled task after backup/checkpoint and rollback review. Validate DB schema/version; initialize synthetic dataset and retrieval index idempotently. No production reset. If migration is blocked by credentials/approval, provide exact manual command and prechecks.
- Verify approved Redis/cache/rate-limiter and private Blob adapter paths. Fix file creation/read authorization and object references. No public exposure of uploaded resumes. Test graceful degradation only for optional dependencies; don't silently bypass required storage or report mock data as live.
- Fix real O*NET artifact generation/build/publish pipeline: verify documented upstream snapshot/hash/license, include required artifacts through approved storage/build pipeline, avoid giant generated bundles; test catalog, ratings query and download. Validate counts against actual source snapshot, not hardcoded expected historical counts. If dataset unavailable show truthful state, but release is blocked until the promised public track works.
- Repair durable job execution: cron/authorized invocation authentication, lease/heartbeat, bounded batch/time, retries, idempotency, dead-letter/failure code. Verify plan limits and avoid reliance on post-response threads. If external queue/worker is essential, present minimal architecture ADR, cost and approval request; do not silently replace platform.
- Provide dev/preview/staging configuration templates and exact local setup, migration, seed, artifact/index, smoke and rollback commands. Keep service health status meaningful and secrets out of logs; public status exposes minimal info.

Acceptance:
- Backend and frontend production builds pass supported runtime.
- Real DB/pgvector connection, migration and seed/index verified; storage and job processing validated in approved preview/staging or exact blocker recorded.
- Public/preview homepage, demo data and roles/occupations endpoints return actual data; no API unavailable or missing artifact in normal path.
- Health/readiness distinguishes unavailable dependency from healthy; no leaked secrets or public DB.
- Hosted verification occurs only with authorization; mark hosted portions BLOCKED until observed. Record actual test results and rollback details. Stop.
```

# Phase 3 — Recruiter-ready guided demonstration and secure student workspace

```text
Execute Phase 3 only. Preserve the backend and actual contracts repaired in Phase 2.

Build an end-to-end guest journey that needs no sign-in and a genuinely separate protected student workspace. Do not repurpose admin credentials for student accounts.

Guest demo:
- One CTA on landing: Try live synthetic demo. Provide selectable labeled fictional profiles (e.g. CS student exploring data/AI; JP/EN example after Phase 5). Use a seeded, versioned corpus and actual backend computation. Guest preference edits are transient, do not mutate shared profile, and never enter another user's account.
- Tour steps: sample resume evidence -> confirmed synthetic skills -> relative role ranking -> skill-gap explanation -> company review comparison with counts -> entry-sheet review -> cited career copilot. Route to real backend endpoints; interactive controls (filter, select role, change interests, retry, reset demo) must update computed results.
- Support pre-seeded sample upload/essay using fictional fixtures, never require a reviewer to upload personal data. If provider-backed demo is not yet available, visibly label deterministic/offline mode and preserve typed unavailable states; Phase 4 must enable genuine live LLM mode.
- Add clear source links, synthetic labels, progress, error and loading states; avoid full dashboard clutter in guest flow. Rate-limit expensive actions. No guest access to protected admin routes or real users.

Student identity:
- Audit existing OIDC/Supabase/auth patch or actual integration; select the existing approved provider where feasible. Implement student sign-in and ownership safely, separate explicit admin privilege, validate issuer/audience/signature/session/callback state, CSRF, secure cookies and logout. No default passwords in public docs/host config; rotate any deployed insecure default through approved procedure. Do not change remote credentials without approval.
- Ensure student-specific profile, saved roles, resume/essay jobs, chat and dashboard state are scoped; private profile deletion/purge and consent flows work. Real resume or essay processing disabled until verified privacy controls and provider mode approval (Phase 4/9).
- Use test identity fixtures only in local/CI; hosted mode rejects test bypass. Hosted auth requires approved callback URLs and explicit test account setup.

Acceptance:
- Guest can complete the full guided sequence with synthetic inputs and actual API outputs; no admin login, dead control or invented data.
- Two independent student test identities cannot access each other's resources; anonymous cannot invoke private/admin writes; CSRF/logout tested.
- Core onboarding/browser E2E tests, accessibility and 390/768/1440px flow checks pass. Public demo functionality verified in approved environment; provider/live limitations documented for Phase 4.
Report and stop.
```

# Phase 4 — Genuine LLM integration, grounded generation and safe provider operation

```text
Execute Phase 4 only.

Audit current mock/extractive paths, provider adapter interfaces, configured model, ingestion/index, prompts and essay/extraction schema. Implement or repair actual OpenAI API integration (explicitly selected for ONE CAREER role alignment; if access unavailable, preserve adapter and request credentials via approved environment settings, not chat). Keep deterministic fixture provider for tests and clearly labeled offline mode. Do not claim live functionality from mocks.

1. Use one replaceable backend LLM port with approved SDK or schema-validation adapter. Pin model/embedding versions, expose mode and capability status returned by API. Implement time/token budgets, bounded retry with backoff, quota/rate-limit, caching only non-sensitive public data, request IDs, cost/token metrics without raw private content.
2. Resume intelligence: parse page-aware PDF/TXT or pasted data, extract typed skills/education/projects/experience with exact source span; normalize skill taxonomy; mark unknown and require user confirmation. Compare deterministic extraction baseline vs LLM; reject unsupported spans and fabricated credentials.
3. Entry-sheet analyzer: target role and rubric (specificity, evidence, relevance, clarity, structure). Support feedback grounded in exact essay text and source role requirements; distinguish suggestions from facts; do not insert invented achievements. Use schema validation and safe fallback.
4. Review intelligence: theme/sentiment aggregation from actual permitted reviews, grounded summaries with sample counts, date range, limitations and verified source IDs. No new facts about employers from model priors.
5. Copilot: FTS + vector retrieval, rank fusion, optional reranking only if measurable; enforce permission and source status before retrieval and again after generation. Send bounded top evidence to provider; structured answer with citation references, reject fabricated IDs, validate quoted spans and support, abstain on weak evidence. Do not enable unrestricted tool calling.
6. Add privacy consent/redaction gate before external processing for real private text; public demo uses approved synthetic fixtures. Document provider privacy/retention terms for actual account, avoid logs and cross-user caching. Allow disable provider globally/per-user; typed failures and honest fallback.
7. Verify credential-gated live integration on a small synthetic set (approved token/spend budget) with actual provider model, returned schema, citations, abstention, latency and cost. Run independent tasks in CI with mocks and label them. Do not run unnecessary paid calls.
8. Ensure live demo UI visibly states active mode; user may view citations and failure reason. Record prompt versions, model identifier and actual live smoke evidence.

Acceptance:
- Real provider calls observed and validated for at least extraction, entry-sheet analysis and cited copilot using safe synthetic input; review summary if enabled. If no approved credential/budget, live portion remains BLOCKED.
- Malformed provider output, timeout, quota, citation fabrication, injection and consent refusal cause safe errors or abstention.
- All required provider tests pass with actual evidence; no keys/private content leak; model mode is never mislabeled.
- Evaluation protocol prepared for Phase 7; no claims of quality from smoke alone. Stop.
```

# Phase 5 — Japan-specific career intelligence and bilingual JP/EN experience

```text
Execute Phase 5 only. Make the project relevant to Japanese graduate career exploration without copying ONE CAREER or fabricating country-specific facts.

Data and licensing:
- Research official or lawfully reusable Japanese occupational/job/skills data and career guidance. Candidate sources include Japanese government occupational information (such as job tag), published statistics/open data and licensed datasets; these are candidates, not guaranteed reusable. Inspect actual terms/schema/license and permitted redistribution before acquisition, indexing or display. No restricted scraping, no login/paywall bypass, no ONE CAREER applicant/company data.
- Build a Japan data adapter/import pipeline for approved datasets; store source IDs, JP/EN titles, original text, source URL, geographic scope, effective date, source snapshot/version/hash, license and attribution. Normalize language and taxonomy; map between Japanese occupation concepts and O*NET/other skills with explicit mapping method/confidence; leave unsupported mappings unknown. Separate occupation information from live job postings and fictional examples.
- Add independently authored synthetic Japanese graduate roles, entry sheets (ES), and fictional company reviews, clearly labeled as synthetic and non-representative. Do not invent real-company reviews, visa rules, salaries or actual job availability. If lawful real Japan source unavailable, retain synthetic Japan scenario and report the real-data blocker; do not mislabel synthetic as real.
- Keep O*NET real U.S. track intact and distinguish Japan and U.S. scopes. Integrate language/source filters, versioned data manifests, ETL validation, duplicates, permissions and review sample suppression.

Bilingual experience:
- Implement Japanese and English language detection/selection; preserve original text, Japanese terms and unicode normalization (NFKC where appropriate but retain exact offsets); translated excerpts visibly labeled and never replace original source evidence.
- Evaluate Japanese-aware tokenization (e.g. suitable maintained morphological analyzer, verified licenses) and multilingual embeddings/cross-lingual matching as a candidate; choose compatibility, size and latency appropriate to deployment. Keep model versions/indexes separate; re-embed/reindex deliberately and atomically. Do not mix incompatible dimensions.
- Support JP/EN entry-sheet feedback and role/skill gap recommendations. Use role-relevant criteria from actual source/explicit rubric, not invented Japanese cultural rules. Display bilingual citations, source language and translation uncertainty. Add JP/EN code-switch and out-of-scope cases.
- Add Japan-specific exploration route/filter within existing IA, fictional new-grad profile and curated public demo. Labels, date/time and accessible language selector. Do not portray Japan-specific relevance as Japanese hiring prediction.

Acceptance:
- At least one verified reusable Japan data source ingested with lawful provenance, or real-data requirement explicitly blocked and user-approved fallback documented. Never claim completed Japan-real-data track when blocked.
- Source language, geography and synthetic/real distinctions visible; original citations preserved; no invented employer claims.
- JP and EN cases pass ingestion/tokenization/extraction/search/UI tests, including code switching, empty/unknown data and safe withdrawal.
- Data card, manifest, taxonomy/mapping methodology and comparison with U.S. track documented; Phase 6 independent labels designed for both languages. Report and stop.
```

# Phase 6 — Independent recommendation evaluation and learning-to-rank

```text
Execute Phase 6 only. Convert the existing promising synthetic ranking experiment into a rigorous applied-ML study. Do not optimize against prior held-out scores or use the prior overlap-derived labels as independent relevance truth.

A. DATA AND LABEL DESIGN
- Preserve the historical synthetic benchmark artifacts, seeds and test results as a separate baseline. Reproduce if possible at same commit; record actual command/version/outputs and deviations.
- Create a new labeled relevance dataset with diverse fictional/consented, de-identified student profiles and candidate roles/occupations from verified sources, including JP/EN scopes, overlapping roles, irrelevant hard negatives, cold-start and sparse/unknown profiles. Use only consented data; no protected attributes or hiring decisions. Distinguish occupational similarity from personalized relevance.
- Write a clear relevance rubric (0 irrelevant, 1 partial, 2 strong, 3 highly relevant or a justified alternative); judge user-stated interests, skills and preferences without seeing model scores, computed overlap or rank order. Constraints are separately verified.
- Obtain independent human annotations for a meaningful subset or full benchmark. Suggested initial goal: 50–100 diverse profiles, 20–30 role judgments/profile, two reviewers on a stratified overlap where feasible. Track actual counts and reviewer agreement; no pretending an AI-generated label is human. If independent annotation cannot be obtained, create annotation tool/instructions and mark evaluation provisional/BLOCKED, not complete. Keep personal details out of Git.
- Freeze corpus/profile/role version, labels, near-duplicate family/template groups and group/time split manifests with checksums before any fitting or tuning. Keep locked labels unavailable to tuning process. Allow test retrieval from permissible frozen corpus but no training on test judgments. Document cold-start test strata and data limitations.

B. MODELS AND RANKING
- Reuse existing baseline B0 TF-IDF/BM25/lexical similarity (identify exact method), B1 semantic+skills (MiniLM existing), B3 hybrid. Add multilingual semantic candidate if valid per Phase 5.
- Implement B2 XGBoost LambdaMART / ranking objective (e.g. rank:ndcg when compatible), grouped by query/profile, only if sufficient independent graded labels. Features: lexical similarity, semantic similarity, required/preferred skill evidence coverage, user-stated interest match and supported preferences; no target labels or protected attributes as inputs.
- Evaluate candidate generation separately from reranking. Compare lexical, semantic, learned and hybrid variants using identical frozen candidate pool/constraints, same k and tie-break. Use validation only for feature/hyperparameter/weight selection. Track MLflow or existing artifact system, model versions, config, hashes, inference compatibility and latency.
- Preserve deterministic explanations tied to real features; do not present normalized relevance scores as probabilities. Add safeguards for unknown skills, missing metadata, ambiguous role mapping and out-of-domain profiles. Select simplest robust variant; if learned ranker fails, explain and serve the verified baseline.
- Ablation: remove semantic/lexical/skill/learned signals one at a time, report contributions and error cases. Compare B3 to B1 honestly; no claim of superiority for a tie. No test set tuning or dataset regeneration to raise score.

C. HELD-OUT EVALUATION
- Once validation selects fixed candidates, evaluate the locked independent test once per preregistered variant. Metrics: Precision@5, Recall@10, NDCG@10, MRR (where applicable), catalog coverage, zero-result rate and hard-constraint violation rate. Report per-query distributions, macro average, relevant denominator vs unjudged items, JP/EN and cold-start breakdown; bootstrap query-level intervals if sample size justifies.
- Report weak-label/synthetic experiments separately from independently assessed relevance. Prior NDCG 1.000 is not evidence of universal accuracy. A lower independent score is useful honest evidence. Suggested aspirational targets P@5 ≥0.85 and NDCG@10 ≥0.85 on a meaningful independent set; do not fabricate or require perfection. Require zero observed constraint violations and evaluate uncertainty.
- Write reproducible training/evaluation CLI, fixed manifests, metrics JSON/CSV, model card, baseline comparison plot and error examples. Export only sanitized data/artifacts. Record actual model selected for serving and rollback compatibility.

Acceptance:
- Independent annotation provenance, rubric, actual judge counts/agreement and immutable group-aware split artifacts present; leakage/duplicate checks pass (or mark independent work incomplete).
- At least lexical and semantic baselines plus hybrid compared; XGBoost candidate trained/evaluated if data supports it, otherwise a documented blocker. Do not mislabel a weighted score as trained model.
- Held-out metrics actually computed, with denominators and separate language/weak/synthetic labels; feature ablation and reproducible evidence available.
- Serving artifact/version and explanations verified; no unsupported claims of improvement. Any failed aspiration is reported and analyzed, not concealed.
Report and stop.
```

# Phase 7 — NLP, LLM, RAG and review evaluation; measurable robustness

```text
Execute Phase 7 only. Evaluate actual implementations from Phases 4–6 with reproducible, independent, bilingual tests. A live provider smoke is not a benchmark; deterministic/mock evaluation must be isolated and labeled.

Create gold datasets and lock groups/splits before tuning:
- Resume extraction: suggested 50–100 diverse fictional/consented redacted documents in PDF/TXT/JP/EN, independently annotate entities and exact evidence spans, including paraphrases, missing fields and invalid documents.
- Skill-gap labels: independently judge matched/self-reported missing/not evidenced/unknown against source requirements; include multilingual synonyms and misleading overlap.
- Entry-sheet evaluation: suggested 40–80 fictional JP/EN application texts and target roles; independent rubric, human rating, factual consistency, evidence support, helpfulness, missing evidence, no achievement fabrication. Include adversarial instructions embedded in essays.
- Company review evaluation: permitted or clearly synthetic annotated texts with sentiment/theme labels, document source and counts; multilingual/class imbalance, negation and mixed sentiment, small sample suppression.
- RAG: suggested 100–200 questions with independently marked source/chunk relevance, correct evidence IDs, answerability and expected support; include JP, EN, code-switch, paraphrases, unanswerable/ambiguous questions, stale/withdrawn sources and malicious text. Keep test documents/labels and corpus scopes distinct; no test tuning. Actual sample counts may differ; explain limitations, no fabricated labels.

Compare and measure:
1. Resume rule/dictionary vs semantic or LLM structured extraction: entity precision/recall/F1, span exact/overlap accuracy, schema validity, unsupported claims; report error types and language splits.
2. Skill-gap deterministic baseline vs normalized semantic approach: macro F1, unknown/missing confusion, false evidence rate.
3. Review baseline TF-IDF/logistic regression vs suitable transformer or multilingual model: macro F1, accuracy if meaningful, class-wise metrics/confusion matrix; theme coherence/coverage human rubric; analyze class imbalance and synthetic labels.
4. RAG retrieval FTS vs vector vs RRF hybrid (optional reranker if justified): Recall@5/10, MRR, NDCG where graded labels; source and language stratification. Use same frozen questions. Compare with no-retrieval control offline if approved; not deployed.
5. RAG generation: answerability/abstention precision and recall; citation ID validity vs semantic citation correctness; groundedness/faithfulness, unsupported claim rate, answer usefulness. Human-check a representative subset; calibrate any RAGAS/DeepEval/LLM judge against human review; disclose scorer and agreement. Do not treat structural checks or LLM ratings as human ground truth.
6. Entry-sheet: rubric consistency and usefulness (human 1–5), source-span evidence validity, fabricated achievement count, supported suggestions, provider failure and consent handling.
7. Performance: measure embedding/retrieval latency, model inference/LLM end-to-end latency (p50/p95), token/cost per request, timeout/rate-limit failure under documented environment. Distinguish mock/live and warm/cold start, local/hosted. Use approved cost cap.

Aspirational targets (not pass claims): extraction entity F1≥0.90; gap macro F1≥0.85; sentiment macro F1≥0.85; RAG Recall@5≥0.90; citation correctness≥0.95; semantic faithfulness≥0.90; unanswerable abstention recall≥0.90; human usefulness≥4/5. Critical safety targets: zero observed unauthorized citations and fabricated accepted achievements in defined security tests; all critical cases pass. These do not guarantee real-world accuracy; a missed target requires analysis, not manipulation of labels.
- Create scripts/Make targets, frozen manifests, sanitized metrics JSON/CSV, plots, error breakdown, prompt/model/corpus versions, data/model cards and reproducible commands. Separate validation/test and synthetic/licensed human-label traces. Store actual measured confidence intervals where justified.
- Do not tune on test errors; if a later change is needed, define fresh independent held-out set and version. If live provider access/human judges unavailable, mark missing evidence exactly.

Acceptance:
- Actual held-out evidence for NLP, review, resume/essay and RAG with class/language breakdown and test counts; all claimed metrics independently traceable.
- Baseline comparisons and honest limitations, no fake real-world claims; manual human review or precise missing-annotation blocker.
- Critical injection, source access, withdrawal and unsupported achievement tests pass.
- Evaluation outputs machine-readable for Phase 8 dashboard; documented measured latency/cost and safe budgets.
Report and stop.
```

# Phase 8 — Professional analytics dashboard, methodology and bilingual UX polish

```text
Execute Phase 8 only. Improve how reviewers can understand the existing project and its evaluation. Keep one original design language and the existing FastAPI backend; do not rewrite or create a second data layer.

1. Audit current route map, frontend component patterns, loading/error/empty states, accessibility, responsive layouts and OpenAPI types. Fix broken links/copy and misleading UI (e.g. "real data" when unavailable).
2. Refine landing and demo entry: communicate student career decision support, JP/EN data scopes, live demo CTA and GitHub/methodology link. Put administrator login in appropriate protected navigation, not a requirement for guest demo. No fake metrics or visual clutter.
3. Create dedicated methodology/model-performance section (e.g. /methodology with evaluation subroutes or /methodology/evaluation; choose based on existing IA). Use actual versioned evaluation artifacts or validated API, never hardcoded invented results. Provide:
   - Recommendation benchmark table and accessible bars for lexical, semantic, learned and hybrid; split/data/label type, sample count, exact metric, confidence and tie/limitation.
   - Data quality overview: source/license, versions, actual record counts, duplicate/missing statistics, split checks, JP/EN and real/synthetic labels. Do not mix incompatible metrics or imply occupational ratings are jobs.
   - NLP/LLM/RAG dashboard: entity F1, sentiment class confusion, Recall@K, citation correctness, abstention, usefulness, groundedness and unsupported claim rates, with actual denominators.
   - Error analysis: redacted/synthetic example with evidence and reason; baseline failure and known limitations; distinction between mock inference and approved live provider.
   - Operational metrics: measured latency, token/cost where approved, provider mode/status, date/commit and reproducibility links. Missing results labeled "Not measured"; no placeholder numbers.
4. Improve job cards and recommendation detail: component breakdown, evidence links, matched/not-evidenced/self-reported missing states, role/region/language filters, data provenance. Use transparent relative scores rather than ATS or hiring odds.
5. Improve company compare and entry-sheet/copilot views: aligned filters, sample counts, original language and translated labels, evidence citations, feedback rubric, abstention, provider failure states. Accessibility and trust notices near decision point.
6. JP/EN UI localization for core journey, meaningful error/status translation and aria labels; preserve original evidence text. Make chart data tables available. Verify keyboard, focus contrast, reduced motion and mobile narrow layout; use browser screenshots at 390/768/1440px for documentation with synthetic data only.
7. Add clear route-to-API map and regression browser tests. Ensure all interactions work through real backend, chart metrics correspond to exact artifact version and loading state is truthful.

Acceptance:
- Recruiter can discover demo and evaluation dashboard without sign-in.
- Published metric tables/charts match verified artifacts exactly; synthetic vs independent, JP/EN, baseline vs candidate and live vs mock explicitly distinguished.
- Responsive and keyboard tests pass, no severe clipping/dead controls. Browser test verifies navigations, state changes, citations, empty/error and protected access.
- No fabrication or copied proprietary design; documentation and generated types current. Stop.
```

# Phase 9 — Full-stack security, performance, MLOps and release hardening

```text
Execute Phase 9 only. Run a genuine release-readiness audit, fix defects and test everything. Do not deploy publicly before Phase 10 approval.

SECURITY & PRIVACY
- Threat model guest, student, admin, API proxy, providers, corpus ingress and storage jobs. Verify backend authentication/authorization on each private endpoint and citation/result lookup; two-user isolation; CSRF/session expiry, cookie security, login throttling, default admin credential prohibition, hosted dev-auth rejection and secret rotation procedure.
- Validate upload MIME/signature, length/pages/timeouts, unsupported encrypted/empty/malicious files; sanitize rendering and reject harmful URLs; avoid personal text in logs, analytics, public embeddings or cache. Confirm consent, provider retention, export/delete and scheduled retention purge; verified object/derived data/cache removal, backup limitations.
- Injection tests: hostile docs, user prompt, forged source ID and wrong corpus; no external tool execution, arbitrary query, private data leakage or fake answer. Enforce quotas and provider budget; no secrets in frontend bundle, env examples, logs or Git history scan.
- Audit licenses and attributions for code, model artifacts, data and packages. If repository software license absent, ask user to choose/authorize, do not silently pick license. Record permissions for dataset redistribution.

PERFORMANCE & RELIABILITY
- Benchmark healthy local and approved preview/hosted endpoints with clearly documented hardware/runtime/region, load, cold/warm, sample count. Report p50/p95 of non-LLM endpoints, search, ranking, LLM latency and async job completion; distinguish provider/network delays. Set realistic service objectives (e.g. warm non-LLM p95≤500 ms as target, not guarantee); use safe limited load only under authorization.
- Check cache keys and invalidation by corpus/model/version/user scope, DB indexes/query plans, bounded pagination, batch embeddings and serialized artifacts. Preserve privacy; profile bottleneck, optimize only evidence-backed causes. Verify fallback/retry/leases under unavailable DB/cache/provider and worker restart; no duplicate writes.
- Add observability: request IDs, redacted logs, health/readiness, worker queue age, failure/retry, retrieval and provider token/cost, quota flags and actionable alerts. Public status minimal and accurate. Update operational runbook, budget controls, pause provider, backup/restore and roll back.
- Verify actual model/corpus version compatibility at startup and on promotion. Use approved versioned artifacts, model card and rollback metadata. Reproduce clean checkout training/eval/ingestion and smoke; avoid downloading mutable artifacts without pinned hash.

CI / QA
- Run backend lint, typecheck, architecture/import tests, unit and real Postgres/pgvector integration, migration from empty/upgrade, contract/API type drift, frontend lint/type/build and Playwright, secret/dependency scan, container/local Compose checks, NLP/ML split/integrity tests.
- Add high-value regression cases from Phases 1–8. Capture actual CI run links/status where accessible; do not claim hosted CI if not run. Separate deterministic mock provider suite from small authorized credentialed live suite.
- Validate Vercel backend package size, runtime/plan limits, cron/leases and storage integration in preview; test rollback procedure and backup restore in authorized disposable/staging environment. No destructive prod testing or excessive traffic.

Acceptance:
- All security-critical tests passing with evidence; no known critical/high unreconciled data/access leak or production dev auth.
- Full relevant test/build/architecture suite passing; unresolved environmental checks clearly blocked.
- Actual performance/operational measures and cost controls documented; migration/rollback and recovery runbook verified.
- License review complete or explicitly blocked for affected assets; no unlicensed publication.
- Release candidate commit/digests or deployment identifiers, metrics versions and clean configuration checklist ready for Phase 10. Stop.
```

# Phase 10 — Final Vercel release, live recruiter verification and 95+ evidence audit

```text
Execute Phase 10 only after all critical gates in prior phases pass.

This phase is not permission to publish, change production data or spend money. Ask user for explicit authorization for target Vercel projects/environment, migration and release scope, approved external provider budget and any billable resources. If not authorized, complete safe local review and preview evidence; mark public verification BLOCKED.

A. RELEASE
- Review release candidate commit, Vercel frontend/backend environment IDs, config, deployment logs, data/model/prompt versions, migration and tested rollback. Use the existing public project and backend; avoid unrelated platform changes. Confirm required service limits, DB connections, storage/cron, public demo data and privacy checks.
- Run controlled approved migration/seed/reindex where necessary after verified backup/compatibility; never reset production. Deploy tested frontend/backend revisions only via approved procedure. Check function health and job processing, artifact/catalog availability, provider mode and quota. If failure, follow rollback and record result rather than claim success.
- Verify exact public URL in a fresh anonymous browser (recruiter view; not local or cached signed-in account). Test home, guided demo, roles ranking and explanation, skill gap, Japan + O*NET data, entry-sheet feedback, source-backed copilot with actual provider, abstention, company compare and evaluation dashboard. No login required for fictional demo. Verify error states and mobile/tablet/desktop.
- With authorized test student identity, verify sign-in, evidence confirm, save, private chat/essay and logout/deletion. Verify admin boundary without exposing data. Test unauthorized endpoint and no private data leakage. No destructive prod tests on actual user accounts. Confirm HTTPS and cookie/security behavior.
- Record public URL, timestamp, actual deployment/commit IDs, build/migration checks, safe smoke results, provider call evidence, measured response latency sample and redacted screenshots. No secrets/account IDs/private user data in portfolio.

B. PORTFOLIO EVIDENCE
- Update README, SPECIFICATION and deployment docs to actual architecture/status, links, commands, real vs synthetic data, source permissions, model/evaluation artifacts and limitations. Remove stale "unverified" only when public site and core flows verified. Add current screenshots, demo script (2–3 minutes) and clean reproducibility instructions. Include actual baseline/candidate comparison, language breakdown, NLP/RAG/held-out metrics, actual tests and deployment. Do not label planned results measured.
- Prepare 2–3 concise ONE CAREER resume bullets using only verified model methods, real numbers, dataset qualifications and actual hosted link. Show career decision support, ranking and unstructured-text intelligence; no claimed employment outcome.
- Document selected model and why (including if simpler baseline wins), label independent vs weak judgments, measured error/abstention, real limitations and how to reproduce. Document known costs and safe pause/teardown with approval.

C. FINAL 95+ AUDIT
- Use the 100-point rubric at end of this file. Award points only for evidence actually inspected and verified; if absent, mark not verified/zero for that subcriterion. Record evidence path/command/URL. Do not simply assign 95+ because phases ran.
- ALL non-negotiable gates must pass: public live core demo, actual provider-backed evidence, independent held-out ranking/NLP validation and lawful Japan data, access/security/privacy and no fabricated results. A score above 95 cannot override a failed gate.
- Produce final audit table with awarded/max points, evidence, gaps, actual current status, any remediation. If <95 or gate fails, report exact missing requirements and continue only when user authorizes repairs; do not inflate score. Stop on final report.

Acceptance:
- Verified public front/backend end-to-end, no persistent core errors, guest flow usable and protected student workspace secure.
- Live provider and real/independent evaluation evidence, Japan relevance and actual metrics transparent.
- CI/test/deploy receipts, README, docs, model cards and reproducible commands consistent with exact released commit.
- Evidence-backed score ≥95/100 AND all critical gates pass, or honest PARTIAL/BLOCKED status with prioritized remediation. Stop.
```

---

## 4. Final evidence-based 95+/100 rubric

**This is a self-audit rubric for the project, not an official ONE CAREER score.** Each row is divisible into listed points. For a subcriterion grant full only when its evidence is verified, partial only with a written rationale and actual partial evidence, zero when not verified. Keep the previous editorial 78/100 review separate; this is a stricter, transparent release rubric.

| Category | Max | Evidence requirements and point allocation |
|---|---:|---|
| Role relevance and actual product | 15 | Career recommendation + explainable gap (5); entry sheet/review insights (5); coherent student decision workflow + comparison (5) |
| Hosted reliability and recruiter demo | 20 | Healthy public frontend/backend/DB/storage/jobs (8); end-to-end anonymous synthetic tour (6); fresh-browser smoke, data artifacts and rollback (6) |
| Recommendation research | 20 | Independent rubric and group-aware frozen held-out judgments (6); lexical/semantic/hybrid comparisons and learned ranker when data supports it, honest blocker/ablation (6); actual metrics, language/coverage/error analysis and artifact reproducibility (8) |
| LLM/NLP/RAG quality | 20 | Verified live provider for core features with truthful modes (6); extraction/essay/review and evidence-grounded citation/abstention evaluation (8); bilingual and adversarial/latency/cost/limitations analysis (6) |
| Japan relevance and provenance | 10 | Verified lawful Japan source, attribution and geographic distinctions (5); JP/EN search/entry-sheet/citations and bilingual demo/test (5) |
| Engineering, security and reproducibility | 10 | Backend owner/admin/consent/privacy and quota safety with critical tests (4); clean boundaries, migrations, CI/full-stack tests and reproducible local pipeline (4); operational runbook and rollback (2) |
| Reviewability and portfolio evidence | 5 | Actual evaluation dashboard and method docs (2); accessible responsive UI (1); accurate README, demo URL, model/data cards, portfolio bullets and evidence links (2) |
| **Total** | **100** | **Target ≥95 only with verified evidence and every critical gate passing.** |

### Non-negotiable gates (score alone is insufficient)

- [ ] Public Vercel site and backend actually work; guest journey can finish without administrator login.
- [ ] Actual live provider-backed resume/entry-sheet/cited copilot output demonstrated on synthetic approved data, with safe unavailable states.
- [ ] Independent held-out ranking and NLP/RAG evaluation with documented human review, separate weak/synthetic results, no evidence leakage or fabricated measurements.
- [ ] Lawfully reusable Japan relevance data and JP/EN workflow verified; if real-source rights remain blocked, state as an incomplete critical gate.
- [ ] Security-critical owner isolation, auth/CSRF, malicious input/citations, secrets, consent and deletion tests pass.
- [ ] Actual public smoke and release evidence match the deployed commit; no critical unresolved errors or misleading claims.

Suggested model metric targets are aspirational, not a condition to fake results. A scientifically valid independent benchmark that reports weaker scores and explains them is preferable to perfect overlap-derived synthetic metrics. If a target misses, document error analysis, next experiment and how the current approved model was selected. Performance targets must be assessed under documented conditions.

## 5. Phase dependencies and deliverables

| Phase | Deliverable | Gate |
|---:|---|---|
| 1 | Actual baseline and repair plan | Audit/root-cause evidence |
| 2 | Deployment and data repaired | API/storage/model/catalog smoke |
| 3 | Real anonymous guided demo + student workspace | E2E/auth/ownership |
| 4 | Live LLM and safe grounded workflows | Credentialed synthetic test plus failure handling |
| 5 | Japanese data provenance + bilingual flows | Licensed source and bilingual tests |
| 6 | Independent ranking benchmark | Locked labels/splits and baseline comparisons |
| 7 | NLP/RAG/LLM evaluation | Actual held-out and live/mocked labeled results |
| 8 | Recruiter experience + analytics | Charts sourced from evidence and browser test |
| 9 | Release hardening | CI/security/ops and rollback evidence |
| 10 | Final Vercel release and review | Public smoke, rubric and critical gates |

## 6. Recovery prompt (when blocked or changing coding agents)

```text
Resume CareerLens AI improvement Phase [number/name] only. Read the complete attached improvement pack and current README/specification, git status, past reports, ADRs, actual error logs and implementation. Do not restart or overwrite working code. List the exact unmet acceptance criteria and differentiate verified failures from missing credentials, annotation, approvals or environment. Implement the smallest safe repair and regression tests, run relevant checks, save the updated phase report with evidence, and stop. Do not progress to the next phase until I approve.
```

## 7. Final audit report template

```text
CareerLens AI — final release audit
Date / commit / frontend and backend release identifiers:
Public URL and verification date:
Actual local, preview and public status:
Data/model/prompt versions:
Rubric table: category | max | awarded | verified evidence | gap
Total score and critical-gate outcomes:
Real vs synthetic vs weak-label benchmarks:
Held-out ranking / NLP / RAG metrics and actual denominators:
Live provider checks and actual model/latency/cost:
JP/EN coverage and source licenses:
Actual test/CI/build/smoke results:
Known limitations, blockers, risk and remedial plan:
Reviewer demo flow and reproduction commands:
Verified portfolio bullets:
Decision: COMPLETE only if >=95 and all critical gates pass; otherwise PARTIAL/BLOCKED.
```

**Final directive:** Prioritize functioning core flows, reproducible applied ML/NLP work and demonstrable research rigor for ONE CAREER. Do not chase features or inflated scores. The result must be credible to an engineer who opens the public website and evaluates the actual repository.
