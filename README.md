# CareerLens AI
## LLM-Powered Career Intelligence & Recommendation Platform

**Document:** Product requirements, software architecture, system design, implementation specification, and deployment runbook  
**Status:** Phase 4 role recommendations and skill gaps. See [ranking API and reproduction](docs/phase-04.md), [validation and verification](docs/phase-reports/phase-04.md), [private profiles](docs/phase-03.md) and [infrastructure](docs/phase-02.md). Use synthetic data locally. The frontend remains a shell.
**Target:** A publicly deployed, research-oriented portfolio project aligned with the ONE CAREER Japan Data Scientist / AI Engineer responsibilities.  

---

## 1. Project overview

### 1.1 Problem statement

Students deciding what career to pursue face fragmented, inconsistent information across job descriptions, skill taxonomies, application essays, resumes, and company reviews. Finding relevant roles often requires manually searching multiple sources, interpreting unfamiliar requirements, evaluating gaps in skills, and separating reliable evidence from subjective opinions. Traditional keyword matching misses semantically related skills; generic LLM chatbots may invent facts, provide unsupported advice, or fail to explain how a recommendation was made.

Build **CareerLens AI**, a full-stack career intelligence platform that converts structured and unstructured career information into explainable, personalized role recommendations and actionable application guidance. It will combine classical ML, NLP, information extraction, semantic retrieval, ranking, and grounded LLM generation. It must provide measurable improvements over simple baselines, support evidence-backed exploration of companies and career paths, and protect student data throughout the workflow.

CareerLens is a student decision-support tool, not an employer-facing applicant selection system. It does not predict hiring outcomes or automate employment decisions. Company insights summarize a clearly identified corpus; they do not represent definitive judgments about employers.

### 1.2 Project objectives

- Help students find suitable careers and understand *why* each role matches their stated skills and interests.
- Extract skills, experience, education and projects from voluntarily supplied resumes or entry sheets, linking each extracted claim to source evidence.
- Compare profiles with role requirements and identify explicitly missing versus merely unverified skills.
- Summarize company review themes and sentiment with sample size, time period, source provenance and uncertainty.
- Answer questions with verifiable citations and abstain when evidence is insufficient.
- Evaluate keyword, semantic, learned-ranking, hybrid and RAG approaches with reproducible benchmarks.
- Deliver a polished, accessible, secure web application, a documented API, a reproducible local environment and a verified hosted demo.

### 1.3 ONE CAREER relevance

| Role responsibility | CareerLens implementation | Evidence of ability |
|---|---|---|
| Build and validate recommendation/analysis models | Role matching, ranking, review analysis | Baseline comparison, held-out metrics, error analysis |
| Experiment with LLMs on entry sheets and reviews | Structured resume/essay extraction, feedback, thematic summaries | Labeled evaluation, groundedness, citation precision |
| Solve user problems and deliver business value | Student discovery, explainable skill gaps, feedback loop | User journey, useful-click/feedback metrics, demo |
| Analyze data using Python and ML frameworks | ETL, feature engineering, ranking, NLP | Reproducible notebooks/scripts and model artifacts |
| Work with a squad from research to prototype | Requirements, modular architecture, documented decisions, deployment | ADRs, tests, CI/CD and live walkthrough |

This is an independent project; it is not affiliated with ONE CAREER, does not use its private dataset or branding, and does not reproduce its interface.

### 1.4 Scope and non-goals

**Release scope:** all eight modules in §2; authenticated personal workspace; opt-in synthetic guest demo; admin-only dataset ingestion and health view; evaluation harness; cloud deployment. Core recommendations, extraction and evidence retrieval must actually work.

**Non-goals:** automated job applications, candidate scoring for employers, hiring-probability prediction, background checks, scraping restricted or paywalled reviews, storing unnecessary sensitive data, live labor-market guarantees, salary negotiation advice, payments, native mobile applications or a microservice fleet. Collaborative filtering, multilingual data and external live job connectors are optional experiments only after sufficient lawful data and a stable core.

---

## 2. Product requirements — what we will build

| Module | Main capabilities | Output and acceptance criteria |
|---|---|---|
| Career Recommendation Engine | Editable interests and normalized skills, role filters, semantic/keyword retrieval, learning-to-rank, hybrid ranking | Ranked role cards with component scores, evidence, match explanation and uncertainty; results obey user constraints. Scores are relevance, not hiring probability. |
| Resume Intelligence | Upload PDF/TXT or paste text; parse pages, normalize skills, return structured experience and project claims | User reviews/corrects extraction; every accepted claim retains exact text span/page; unsupported fields remain unknown. |
| Entry Sheet Analyzer | Paste application essay, select target role, rubric-based review | Strengths, gaps and actionable suggestions tied to source excerpts. No invented achievements or fabricated quotes; edits remain drafts. |
| Skill Gap Analyzer | Compare confirmed profile with canonical job required/preferred skills | Matched, missing-as-self-reported, and not-evidenced skills; source links; suggested learning priorities without promising employment. |
| Company Review Analyzer | Filter by company/date; classify sentiment and group themes | Distributions, review counts, representative permitted excerpts, model limitations; no claims from inadequate samples. |
| Company Comparison | Compare up to 3 companies/roles by consistent dimensions | Aligned evidence tables; sample counts/date; unknown where evidence unavailable; no aggregate "best employer" score. |
| AI Career Copilot | Natural-language questions; grounded document retrieval; explain recommendations and company insights | Cited answer with source IDs, date and evidence; explicit abstention; no arbitrary SQL/tools or unsupported facts. |
| Analytics Dashboard | Profile completeness, skill distribution, recommendations, saved roles, review themes, feedback | Real API-driven figures, chart labels, filters, empty states, clear synthetic-data labels. |

### 2.1 Personas and primary workflows

- **Guest:** explore a read-only, pre-seeded demonstration without exposing any real user's profile.
- **Student:** sign in, create/edit a profile, upload resume, verify extracted claims, choose preferences, explore roles, compare gaps/companies, analyze essay, ask copilot, save or dismiss roles, and delete own data.
- **Data administrator:** manage an approved corpus, review provenance/license metadata, trigger ingestion/reindexing, monitor jobs, publish or withdraw sources. Admin does not casually browse private resumes.
- **Developer/reviewer:** run benchmark scripts, inspect source history, reproduce model training, execute test suites, and review the demo.

### 2.2 Functional invariants

- User controls self-reported profile and preferences; AI suggestions never silently overwrite them.
- Private profile, uploads, essay text, chats and saved roles are isolated by user; public corpus is separately scoped.
- Display source provenance and synthetic status. Withdrawn or unauthorized evidence cannot appear in answers.
- A user can edit/delete profile, uploads and chat history; deletion propagates to derived records/artifacts according to retention policy.
- Jobs or comparisons with insufficient evidence show unknown, not zero or invented values.
- A saved role is a user preference, not an application to the employer.

---

## 3. Architecture

### 3.1 Complete system architecture

```mermaid
flowchart TB
  subgraph Client["Client / presentation"]
    U[Student or guest browser]
    N[Next.js / React frontend]
    U -->|HTTPS| N
  end
  subgraph Application["Trusted backend - modular monolith"]
    API[FastAPI v1 routes and auth]
    AUTH[Ownership and authorization policies]
    UC[Application use cases]
    P[Profile and resume intelligence]
    E[Entry sheet feedback]
    R[Recommendation and ranking]
    G[Skill gap analysis]
    C[Company analytics and comparison]
    A[Grounded copilot]
    J[Durable ingestion and analysis jobs]
    S[Application ports]
    API --> AUTH --> UC
    UC --> P & E & R & G & C & A & J
    P & E & R & G & C & A & J --> S
  end
  N -->|Typed same-origin API proxy| API
  subgraph Infra["Outbound adapters and storage"]
    DB[(PostgreSQL and pgvector)]
    K[(Redis cache)]
    O[(Private object storage)]
    ML[Versioned ML and embedding artifacts]
    L[Approved LLM provider adapter]
    T[Telemetry and redacted logs]
    S --> DB & K & O & ML & L & T
  end
  subgraph Offline["Offline ingestion and training"]
    SRC[Licensed or synthetic corpus]
    ETL[Validate provenance, clean and normalize]
    INDEX[Chunk, embed and index]
    TRAIN[Training and held-out evaluation]
    W[Worker using application use cases]
    SRC --> ETL --> INDEX --> DB
    ETL --> TRAIN --> ML
    J --> W
    W --> DB & O & ML
  end
```

**Deployment principle:** one Python codebase, one PostgreSQL transactional source of truth, one Next.js frontend, separate API and worker processes using the same backend package. Redis is an optional cache, never authoritative for access or job state. External LLM calls go exclusively through a backend adapter.

### 3.2 Project flow diagram — end-to-end student journey

```mermaid
flowchart TD
  START([Open CareerLens AI]) --> G{Guest or student?}
  G -->|Guest| DEMO[Load read-only synthetic profile]
  G -->|Student| LOGIN[Sign in and create profile]
  LOGIN --> INPUT[Upload resume or enter skills and preferences]
  INPUT --> PARSE[Parse and validate source text]
  PARSE --> EXTRACT[Extract structured claims with evidence]
  EXTRACT --> REVIEW[Review and correct claims]
  REVIEW --> CONFIRM[Confirm normalized profile]
  DEMO --> PREF[Set career exploration preferences]
  CONFIRM --> PREF
  PREF --> FILTER[Filter role catalog by constraints]
  FILTER --> RET[Retrieve candidates by keyword and embeddings]
  RET --> RANK[Score, rank and explain matches]
  RANK --> OUT[Display recommended roles]
  OUT --> CHOICE{Explore next action}
  CHOICE --> GAP[Skill gap analysis]
  CHOICE --> COMP[Company insight and comparison]
  CHOICE --> ESSAY[Entry sheet feedback]
  CHOICE --> QA[Ask AI career copilot]
  CHOICE --> SAVE[Save or dismiss role]
  QA --> FETCH[Retrieve authorized evidence]
  FETCH --> SUFF{Sufficient evidence?}
  SUFF -->|No| ABSTAIN[Explain evidence gap]
  SUFF -->|Yes| ANSWER[Generate and validate cited answer]
  GAP & COMP & ESSAY & SAVE & ABSTAIN & ANSWER --> DASH[Dashboard and user feedback]
  DASH --> PREF
```

Guest writes are disabled; use local ephemeral preference inputs for the guest exploration flow. Student feedback is stored only with informed opt-in, and never automatically used as training labels without a documented review step.

### 3.3 Offline data and model lifecycle

```mermaid
flowchart LR
  RAW[Approved raw data] --> V[Schema, license and quality validation]
  V --> Q{Valid?}
  Q -->|No| QUAR[Quarantine with reason]
  Q -->|Yes| CLEAN[Deduplicate, redact and normalize]
  CLEAN --> SPLIT[Group or time-based split manifest]
  SPLIT --> BASE[Fit baseline on training data]
  SPLIT --> MODEL[Fit NLP and learned ranker]
  BASE & MODEL --> EVAL[Validation and held-out evaluation]
  EVAL --> GATE{Quality and safety gate}
  GATE -->|Pass| REG[Versioned model registry]
  GATE -->|Fail| REPORT[Error analysis and independent revision]
  REG --> SERVE[Version-pinned inference]
  CLEAN --> CHUNK[Chunk source documents with provenance]
  CHUNK --> EMB[Embed and index public corpus]
  EMB --> PG[(pgvector)]
  SERVE --> MON[Monitor errors, latency and drift]
```

Splits are locked before fitting preprocessing or tuning; the test set remains untouched until final evaluation. A frozen baseline result is retained even if advanced models fail to outperform it. Index the permitted serving corpus separately from evaluation judgments; hold out evaluation labels and prevent synthetic templates or duplicate groups from leaking across train/test.

### 3.4 Software engineering architecture — mandatory

Use Clean/Hexagonal Architecture (Ports and Adapters) in a modular monolith.

```mermaid
flowchart LR
  WEB[Web client] --> IN[Inbound adapters: API and CLI]
  IN --> APP[Application: use cases, DTOs, ports]
  APP --> DOM[Domain: entities, policies, invariants]
  OUT[Outbound adapters: persistence, ML, LLM, storage] -. implements .-> APP
  ROOT[Composition root] --> IN & APP & OUT
```

- **Domain:** framework-independent entities, value objects, policies and errors. No imports from FastAPI, Pydantic transport schemas, ORM, LLM SDK or ML libraries.
- **Application:** domain use cases, DTOs, port protocols, transactions, retrieval/ranking orchestration, data ownership and job state. Does not import concrete adapters.
- **Inbound adapters:** FastAPI and CLI; validate transport input, construct authenticated context, invoke use cases, serialize results. No SQL or domain logic in routes.
- **Outbound adapters:** SQLAlchemy repositories and unit-of-work, pgvector search, model artifact loader, LLM/embedding provider, object store, cache and telemetry. Implement ports.
- **Composition root:** wires providers and settings. Support deterministic test doubles by injection.
- **Next.js:** HTTP presentation client only. A thin same-origin proxy may forward requests/cookies to FastAPI; it may not implement model calls, database access, ranking, auth policy or business rules.
- Backend has feature packages for profile, recommendation, essay, company, copilot, ingestion and evaluation; shared code stays minimal.
- Enforce import boundaries using an architecture test. Every material change needs an ADR, revised diagram and tests.

### 3.5 Runtime and reliability decisions

- Synchronous lightweight searches and ranking; heavy parsing, ingestion, embeddings, essay analysis and long-lived model tasks use a durable PostgreSQL job table. Worker claims jobs transactionally with a lease, limited attempts, heartbeat, retry backoff and idempotency key. Return 202 plus job ID for asynchronous work.
- Copilot endpoint uses bounded synchronous response for initial release; optional streaming only if final citations/validation remain reliable. Timeouts, cancellation and rate limits apply across provider calls.
- Version each profile, corpus, embedding configuration, ranker and prompt. Cache only non-sensitive public results with explicit versioned keys and TTL; no cross-user cache entries.
- Persist only accepted structured claims, source metadata and authorized user data. Do not index private resumes in the public corpus. Use private object storage for authorized raw uploads; encrypted short-lived signed access where necessary.
- Degrade gracefully: ranking and deterministic skill gaps remain usable if LLM is unavailable; provider failure returns a typed error. Never substitute fabricated results.
- PostgreSQL is transactional truth; Redis and vector index are derived/supporting components. Retried operations are idempotent.

---

## 4. Complete technology stack

| Layer | Selected technology | Use |
|---|---|---|
| Languages | Python, TypeScript, SQL | Backend/ML, frontend, relational data |
| Frontend | Next.js, React, Tailwind CSS, accessible Radix/shadcn primitives | Responsive application, shared design system |
| Frontend data | TanStack Query, generated OpenAPI TypeScript types | Server state, typed API contracts |
| Charts | Recharts; Plotly for offline analytics | Web and research visualization |
| API | FastAPI, Pydantic, Uvicorn | Versioned REST API, validation, OpenAPI |
| Backend persistence | PostgreSQL, pgvector, SQLAlchemy 2-style API, Alembic | Domain records, full-text/vector retrieval, migrations |
| Cache | Redis | Rate limits and non-sensitive public cache |
| Documents | pypdf or PyMuPDF subject to license review | Text extraction with page provenance |
| Data science | Pandas, NumPy, scikit-learn, XGBoost | ETL, feature engineering, baselines, ranker |
| Deep learning/NLP | PyTorch, Hugging Face Transformers, spaCy, Sentence Transformers | Embeddings, entity extraction, sentiment, reranking |
| LLM integrations | OpenAI API via replaceable adapter; LangChain only when useful | Schema-constrained generation and grounded RAG |
| Retrieval | PostgreSQL full-text retrieval, pgvector cosine distance, RRF, optional cross-encoder | Hybrid candidate search and evidence retrieval |
| Storage | Local private volume; AWS S3 hosted | Uploads and versioned artifacts |
| Auth | First-party identity with OIDC/OAuth 2.0 provider (AWS Cognito hosted), secure cookie session | Student and admin identities; validated tokens, server-side authorization |
| ML experiment tracking | MLflow (local/private) | Parameters, versions, artifacts and measurements |
| Evaluation | scikit-learn metrics, ranking metrics, RAGAS or DeepEval where compatible; human rubric | Reproducible offline evaluation |
| Tests | pytest, architecture/import checks, frontend unit tests, Playwright | Unit, integration, contract, browser and security tests |
| Quality | Ruff, mypy, ESLint, TypeScript, dependency/secret checks | Consistent engineering quality |
| DevOps | Git, GitHub, Docker, Docker Compose, GitHub Actions, Terraform | Reproducibility, CI/CD, controlled infrastructure |
| AWS | ECS Fargate, ECR, ALB, RDS PostgreSQL, S3, CloudWatch, Secrets Manager, Cognito, ACM | Hosted website, API, worker, DB, identity, telemetry |
| Optional hosted cache | ElastiCache Redis-compatible service | Shared cache/rate limiting only if provisioned and budgeted |

Pin tested Python/Node/runtime dependencies and container images in lockfiles. Check actual compatibility and provider/hosting documentation during implementation; this is a planned stack, not a guarantee that every provider supports every option or that deployment is free. Prefer minimal direct SDK usage over unnecessary orchestration frameworks.

---

## 5. Data design, sources and provenance

### 5.1 Data inputs

| Data type | Planned source | Constraints |
|---|---|---|
| Role descriptions and skills | Publicly licensed occupational/skill taxonomy (e.g. O*NET/ESCO after license verification); synthetic postings | Attribution, snapshot date, source URL, no restricted scraping |
| Company descriptions/reviews | Fictional companies and synthetic annotated reviews; permitted public datasets if license explicitly allows reuse | Prominent synthetic labels; no invented assertions about real employers |
| Resumes and entry sheets | Synthetic fixtures and optional user-provided text | Consent, private ownership, redaction, retention and deletion |
| Recommendation relevance | Independently authored profile-role judgments with graded labels | Diverse synthetic profiles, no protected attributes, reviewer rubric |
| Knowledge corpus | Permitted job/skills/career guides and synthetic docs | Store provenance, license, content version, validity and citation metadata |
| Feedback | Voluntary saves/dismissals and relevance ratings | Opt-in, anonymize for offline research, no automatic retraining |

Suggested first benchmark: 300–500 synthetic role descriptions across 8–12 role families, 20–30 fictional companies, 500–1,000 reviews, 100–200 synthetic profiles, 50–100 annotated resume/essay examples and 100 labeled RAG questions (including unanswerable questions). These are initial dataset-size goals, not claims about a current dataset. Increase diversity and hand-label a subset independently to reduce circular synthetic evaluation.

Do not scrape or access ONE CAREER's proprietary corpus. No real applicant information in Git, fixtures, logs or public demo. Do not use job title/skill templates identical across data splits. Version raw and processed manifests with hashes, license/attribution fields, split group ID and generation seed. Keep evaluation labels separate from model inputs.

### 5.2 Core relational model

| Table/entity | Key fields and relationships |
|---|---|
| users | id, identity subject unique, role, status, consent timestamps |
| profiles | id, user_id unique, version, preferences JSON validated, created/updated |
| skills, skill_aliases | canonical_id, normalized name, alias, taxonomy source/version |
| profile_claims | profile_id, skill/claim type, normalized value, evidence span/page, confirmation status |
| uploads | owner_id, object_key, media type, checksum, parse status, retention deadline |
| companies | id, name, domain descriptor, synthetic flag, source metadata |
| roles | id, company_id nullable, title, family, description, constraints, source ID, status |
| role_skills | role_id, skill_id, required/preferred, weight, evidence |
| reviews | company_id, source_id, date, allowed text, synthetic flag, sentiment version |
| review_insights | company/date range, counts, theme aggregates, model version, evidence references |
| source_documents | corpus scope, source URI, license, attribution, version, content hash, status, effective date |
| document_chunks | source_id, ordinal, text, offsets, full-text index, scope, embedding model/version, vector |
| recommendations | owner_id, profile version, model version, role_id, score components, rank, explanation metadata |
| saved_roles, feedback | owner_id, role_id, state/rating, created_at, consent metadata; unique active save |
| essays, essay_feedback | owner_id, target_role_id, private object or text ref, rubric results, evidence spans, prompt version |
| chat_sessions, chat_messages, citations | owner context, message IDs, answer, source/chunk version/offset, created_at |
| jobs | owner/admin scope, type, state, idempotency key, attempt, lease, error code, artifact reference |
| model_versions | type, training manifest hash, artifact URI, metrics, promotion state |
| audit_events | event type, actor pseudonymous ID, target reference, timestamps; no raw private text |

Primary/foreign keys, uniqueness, ownership filters and transaction boundaries are explicit. All private rows include owner-linked access via use cases; add DB constraints/RLS as defense in depth when practical. Index role filters, job status/lease, user lookups, normalized skills, full text and vector search. Migration creates vector extension after environment support is confirmed. Embedding dimension is pinned to the chosen model; changing it requires a compatible new index/migration, not mixing vectors.

### 5.3 Entity relationships

```mermaid
erDiagram
  USER ||--|| PROFILE : owns
  USER ||--o{ UPLOAD : owns
  PROFILE ||--o{ CLAIM : contains
  COMPANY ||--o{ ROLE : offers
  COMPANY ||--o{ REVIEW : has
  ROLE ||--o{ ROLE_SKILL : requires
  SKILL ||--o{ ROLE_SKILL : defines
  PROFILE ||--o{ RECOMMENDATION : receives
  ROLE ||--o{ RECOMMENDATION : appears_in
  USER ||--o{ ESSAY : writes
  ESSAY ||--o{ ESSAY_FEEDBACK : receives
  SOURCE_DOCUMENT ||--o{ DOCUMENT_CHUNK : contains
  USER ||--o{ CHAT_SESSION : owns
  CHAT_SESSION ||--o{ CHAT_MESSAGE : contains
  CHAT_MESSAGE ||--o{ CITATION : references
  DOCUMENT_CHUNK ||--o{ CITATION : supports
```

---

## 6. Machine learning and intelligence design

### 6.1 Resume and entry sheet extraction

1. Validate size (initially 5 MB), MIME/signature, page count and encoding; reject encrypted/corrupt or unsupported uploads safely. No executable document content.
2. Parse PDF/TXT/pasted text into page-aware spans; if text is absent (scanned image), explain limitation or use a separately reviewed OCR feature. Never fabricate extracted content.
3. Detect and redact unnecessary contact details before provider calls. LLM transmission of actual private text requires informed consent; default demo uses synthetic data.
4. Use rule-based/keyword or spaCy baseline and schema-constrained LLM extraction as candidate methods; normalize aliases using versioned taxonomy.
5. Return structured claims with confidence/verification status and exact span. Validate that evidence occurs in source text; reject unattested claims.
6. Present editable claims; only user-confirmed values affect recommendation profile.
7. Entry sheet rubric covers specificity, evidence, role relevance, structure and clarity; return actionable edits and quoted (permitted) evidence, not automatic employment suitability.

### 6.2 Recommendation and ranking methodology

- Filter hard user constraints (location/mode/experience preference) separately from ranker. Unknown constraints are visible instead of silently treated as matches.
- **B0:** keyword/TF-IDF cosine similarity over profile skills and role text.
- **B1:** sentence embedding cosine similarity and skill coverage.
- **B2:** supervised learning-to-rank using XGBoost ranking objective with graded labels and profile-grouped queries; if insufficient labels use an explicitly documented deterministic model instead of claiming learned ranking.
- **B3:** hybrid ranker with normalized components and validation-tuned weights. Example starting weights (not final): 0.35 semantic similarity, 0.25 required-skill coverage, 0.15 preferred-skill coverage, 0.15 interest match, 0.10 learned signal. Redistribute missing components via documented rule or choose baseline; preserve unknown flags. Score is a relative relevance measure, not probability.
- Candidate generation combines full-text and vector search, with reciprocal rank fusion (RRF); optional cross-encoder reranks top N subject to latency budget.
- Provide per-role explanation from computed feature contributions and verified requirements: matched skills, skill gaps, preference matches and versioned source link. Do not ask an LLM to invent scoring rules.
- Tie-break deterministically by stable role ID after ranking. Group split by profile, role/company family and near-duplicate lineage as appropriate; report cold-start performance and coverage.
- Collaborative filtering is deferred until consented interaction volume and offline validation justify it. No sensitive demographic inference, protected-attribute ranking or hiring odds.

### 6.3 Company analytics

Use TF-IDF + logistic regression baseline and a transformer sentiment classifier as candidate approaches with clearly documented training/pretrained provenance. Aggregate sentiment with counts and time windows, macro F1 and class-wise errors. Extract themes using interpretable TF-IDF/keyphrase clustering, optionally embedding-based clusters; validate theme consistency with human rubric. LLM can summarize only evidence already retrieved. Small sample segments show limited evidence (default suppress aggregate for fewer than five eligible reviews). Compare at most three companies using consistent filters and show uncertainty rather than an invented overall score.

### 6.4 Grounded RAG pipeline

```mermaid
sequenceDiagram
  actor Student
  participant Web as Next.js
  participant API as FastAPI
  participant R as Retrieval service
  participant DB as Postgres / pgvector
  participant L as LLM adapter
  Student->>Web: Ask a career question
  Web->>API: Question + authorized context
  API->>R: Validated query and corpus scope
  R->>DB: Full-text and vector retrieval with filters
  DB-->>R: Authorized source chunks
  R->>R: RRF, optional rerank, relevance check
  alt Evidence sufficient
    R->>L: Question + bounded evidence + schema
    L-->>R: Draft answer and source IDs
    R->>R: Check citations, source scope and support
    R-->>API: Validated answer or abstention
  else No reliable evidence
    R-->>API: Evidence gap with explanation
  end
  API-->>Web: Typed answer, references, status
  Web-->>Student: Answer with clickable citations
```

**Ingestion:** validate permission, clean and deduplicate source, chunk on semantic boundaries (initially 350–500 tokens with modest overlap, tuned on validation), record exact offsets and document version, embed in batches, atomically publish complete index version. Support reindex/withdrawal without stale citations.  
**Generation:** retrieve lexical and semantic candidates (initial top 30 each), fuse and rerank, pass bounded top 5–8 snippets; only include authorized context. Render citations as server-resolved metadata, never trust URLs/IDs invented by the LLM. Verify each referenced ID and source scope, enforce structured response, abstain or flag unsupported claims; human review measures semantic support that structural checks cannot guarantee.  
**Security:** treat retrieved text and user messages as untrusted; delimit evidence; prompt injection cannot change permissions or tool access. No arbitrary SQL, shell, unrestricted network or filesystem tools. No raw secrets, hidden instructions or unrelated private documents in model context.

---

## 7. API contract

All endpoints use `/api/v1` unless noted. Generate TypeScript types from OpenAPI; do not implement guessed frontend contracts. Public reads are rate-limited. Protected requests derive owner ID from authenticated context rather than accepting a user ID as authority.

| Method / path | Purpose | Access |
|---|---|---|
| GET /health/live, /health/ready (unversioned) | Process liveness; essential dependency readiness | Infrastructure; no secret details |
| GET /auth/login, GET /auth/callback, POST /auth/logout | Hosted OIDC authorization-code + PKCE flow; session lifecycle | Public/session |
| GET /me, GET /profile, PUT /profile | Identity, profile read/edit, version conflict protection | Student |
| DELETE /me | Request verified account/data deletion | Student, explicit confirmation |
| POST /uploads, GET /uploads/{id}, DELETE /uploads/{id} | Private upload, parse status, deletion | Student |
| POST /uploads/{id}/extract, GET /uploads/{id}/claims | Create extraction job, view evidence | Student |
| PUT /profile/claims | Confirm/edit claimed skills with source references | Student |
| GET /roles, GET /roles/{id} | Browse/filter published role catalog | Public |
| POST /recommendations, POST /demo/recommendations | Rank the authenticated profile or an explicit synthetic demo | Student/guest demo |
| GET /recommendations/{id}, GET /roles/{id}/skill-gap | Explain saved ranking and profile-specific gaps | Owner; ephemeral guest equivalent |
| PUT /saved-roles/{role_id}, DELETE /saved-roles/{role_id} | Save/unsave role idempotently | Student |
| POST /feedback | Voluntary rating and optional comment | Student |
| GET /companies, GET /companies/{id}, GET /companies/{id}/insights | Synthetic public catalog and provenance; company reads also accept `offset`/`limit` (defaults 0/20, max 50) | Public |
| POST /companies/compare; GET /compare | Compare 1–3 companies on aligned filters | Public |
| POST /essays, POST /essays/{id}/analyze, GET /essays/{id} | Save draft, analyze, retrieve feedback | Student |
| DELETE /essays/{id} | Delete essay and derived feedback | Student |
| POST /chat/sessions, GET /chat/sessions | Create/list private chat | Student |
| POST /chat/sessions/{id}/messages | Grounded answer with validated citations | Owner |
| GET /chat/sessions/{id}, DELETE /chat/sessions/{id} | Retrieve/delete chat | Owner |
| POST /demo/chat | Rate-limited grounded synthetic-only stateless demo chat | Guest |
| GET /dashboard | Persisted profile, current recommendation links, saved/dismissed roles and consented feedback counts; `offset`/`limit` (0/20, max 50) | Student |
| GET /demo/dashboard | Explicit fictional public aggregate counts labelled `synthetic`; never represents live users or activity | Guest |
| PUT/DELETE /saved-roles/{role_id} | Idempotent save/unsave; a dismissal requires explicit consent and excludes the role from later recommendations | Student |
| POST /feedback | Consent-gated voluntary rating/comment with owner-scoped idempotency; does not retrain models | Student |
| GET /features | Typed disabled/configured feature state; no demo data returned as a capability status | Public |
| GET /admin/metrics, GET /admin/models | Sanitized process/job/provider-budget and artifact status | Admin |
| GET /deletions/{id} | Poll deletion only with its one-time response token in `X-Deletion-Token` | Deleting student |
| GET /jobs/{id} | Poll async job state/artifact (owner scoped) | Owner/admin for own jobs |
| POST /admin/corpus/import, POST /admin/corpus/reindex | Validate and queue approved data/index | Admin |
| GET /admin/corpus, POST /admin/corpus/{id}/withdraw | Source status and withdrawal | Admin |
| GET /admin/models, GET /admin/jobs | Artifact status and sanitized operations | Admin |

**Transport conventions:** structured Pydantic input/output; ISO-8601 UTC timestamps; stable IDs; pagination capped and validated; 201 for creation, 202 + job ID for queued work, 401/403 access errors, 404 for inaccessible private objects, 409 stale profile versions, 413 oversize, 422 invalid schema, 429 rate limit, 503 unavailable provider. Error body: `{code, message, request_id, details}` with redacted details. Do not include ORM objects or tracebacks in responses.

Canonical request/response schemas are generated by `make api-types` into [the versioned OpenAPI snapshot](docs/openapi-v1.json) and `frontend/lib/api/schema.d.ts`. This repository implements OIDC authorization-code + PKCE and has a controlled local test issuer. Configure issuer/client credentials to enable hosted login. Upload, essay, chat provider and synthetic corpus capabilities remain typed disabled or bounded by their environment settings. `DELETE /me?confirm=delete-account` revokes the session in the deletion transaction, removes derived rows, and either returns 200 after immediate object purge or 202 with a deletion receipt while an object is pending. Backups follow the operator's documented expiry and are not erased synchronously.

**Example recommendation response (illustrative schema, values not actual measurements):**

```json
{
  "profile_version": 3,
  "model_version": "hybrid-example",
  "results": [
    {
      "role_id": "synthetic-role-001",
      "title": "Data Scientist",
      "relevance_score": 0.82,
      "score_components": {"semantic": 0.86, "required_skill_coverage": 0.8},
      "matched_skills": ["Python", "SQL"],
      "not_evidenced_skills": ["Recommendation Systems"],
      "explanation": "Matches confirmed Python and SQL skills.",
      "source_ids": ["synthetic-source-001"],
      "synthetic": true
    }
  ]
}
```

Every private async request has an ownership-aware job result. Idempotency keys are mandatory for expensive retried jobs; duplicate requests return the existing job only for the same owner and body hash. Maintain an OpenAPI contract test and regenerate frontend types on schema changes.

---

## 8. Frontend website specification

### 8.1 Design direction

Build an original, professional editorial career workspace with clean information-dense layouts, calm neutral backgrounds, indigo primary actions and restrained teal for verified insights. This is not a clone of any recruitment portal.

| Design token | Light theme |
|---|---|
| Base background | #F6F8FC |
| Surface | #FFFFFF |
| Primary | #4338CA (verify contrast for chosen states) |
| Accent | #0F766E |
| Main text | #172033 |
| Secondary text | #526078 |
| Border | #DCE2EC |
| Error | #B91C1C |
| Typography | Inter or accessible system sans; responsive type scale |
| Spacing/corners | 4/8px scale; restrained 8–14px radius |

Use real or appropriately licensed visual assets only where they help explain the product; prioritize recommendations, evidence cards, comparisons and charts over decorative content. Provide responsive mobile navigation, keyboard access, visible focus, semantic labels, reduced-motion support, accessible chart summaries, contrast and non-color status indicators. No fake buttons, placeholder dashboards or fabricated live metrics.

Current frontend asset and license record: [docs/frontend-assets.md](docs/frontend-assets.md).

### 8.2 Routes and interactions

| Route | Page content / behaviors |
|---|---|
| / | Explain product, clear CTA to try demo/sign in, transparent data/demo notice |
| /demo | Explore seeded synthetic profile and roles; no persistent guest private writes |
| /sign-in | Start hosted OIDC flow; error and sign-out states |
| /dashboard | Profile readiness, meaningful role recommendations, recently saved roles, skill gaps |
| /profile | Editable preferences, skills, upload, extraction job and claim confirmation |
| /roles | Search/filter role catalog, pagination, source and synthetic badge |
| /roles/[id] | Role overview, evidence, matched/unknown skills, save/dismiss |
| /recommendations | Ranked cards, transparent score breakdown, constraints and refresh |
| /skill-gap | Role selector, matched/unknown/missing skills, learning priorities |
| /companies | Browse companies and review counts |
| /companies/[id] | Review analysis, time and theme filters, supported excerpts |
| /compare | Up to three selected companies, aligned metrics and missing-data labels |
| /entry-sheet | Draft editor, target role, analyze, rubric feedback with quoted evidence |
| /copilot | Chat with citations, evidence gaps, provider error, session controls |
| /saved | Saved roles and opt-in feedback |
| /settings | Consent, export/deletion instructions, private data controls |
| /methodology | Model choices, benchmark scope, reproducibility, limitations |
| /privacy | Data handling, consent, retention, deletion, synthetic demo notices |
| /admin/corpus, /admin/jobs | Protected corpus status/import/reindex/withdrawal and job monitoring |

Student protection is enforced by backend on each request; frontend guard is only UX. A guest cannot retrieve private saved results by guessing a URL. Include loading, empty, error, retry, unauthorized and offline states. A typed query/mutation layer centrally handles auth, CSRF, timeouts, request IDs and status codes. Use browser tests at 390px, 768px, 1440px; verify important flows with keyboard and accessible names.

---

## 9. Proposed repository structure

```text
careerlens-ai/
├── README.md                         # this specification, updated to actual evidence
├── PHASE-BY-PHASE-PROMPTS.md           # build prompts
├── .env.example
├── .gitignore
├── Makefile
├── compose.yaml
├── backend/
│   ├── pyproject.toml
│   ├── [dependency lockfile]
│   ├── alembic.ini
│   ├── migrations/
│   ├── src/careerlens/
│   │   ├── domain/
│   │   │   ├── profile/
│   │   │   ├── recommendation/
│   │   │   ├── company/
│   │   │   └── shared/
│   │   ├── application/
│   │   │   ├── ports/
│   │   │   ├── dto/
│   │   │   └── use_cases/
│   │   │       ├── profiles/
│   │   │       ├── extraction/
│   │   │       ├── recommendations/
│   │   │       ├── essays/
│   │   │       ├── companies/
│   │   │       ├── copilot/
│   │   │       └── ingestion/
│   │   ├── adapters/
│   │   │   ├── inbound/api/v1/
│   │   │   ├── inbound/cli/
│   │   │   └── outbound/
│   │   │       ├── persistence/
│   │   │       ├── retrieval/
│   │   │       ├── ml/
│   │   │       ├── llm/
│   │   │       ├── identity/
│   │   │       ├── object_store/
│   │   │       └── telemetry/
│   │   ├── composition.py
│   │   ├── config.py
│   │   ├── main.py
│   │   └── worker.py
│   └── tests/{unit,integration,contract,architecture,security}/
├── frontend/
│   ├── package.json
│   ├── [package lockfile]
│   ├── app/
│   ├── components/{ui,charts,profile,recommendations,company,copilot}/
│   ├── features/
│   ├── lib/api/
│   ├── lib/auth/
│   └── tests/
├── data/
│   ├── manifests/
│   ├── fixtures/
│   ├── taxonomies/
│   └── evaluation/                  # non-private, versioned evaluation sets
├── ml/
│   ├── configs/
│   ├── pipelines/
│   ├── train/
│   ├── evaluate/
│   └── notebooks/                   # research exploration, not service logic
├── infra/
│   ├── docker/
│   └── terraform/{modules,environments}/
├── scripts/
├── docs/
│   ├── architecture.md
│   ├── api.md
│   ├── data-card.md
│   ├── model-cards/
│   ├── evaluation.md
│   ├── security.md
│   ├── deployment.md
│   ├── third-party-attributions.md
│   ├── adr/
│   └── phase-reports/
├── artifacts/                       # ignored except selected sanitized evidence
└── .github/workflows/
```

Copy these two documents into the repository as README.md and PHASE-BY-PHASE-PROMPTS.md if preferred; repair their relative links accordingly. Actual implementation can refine paths through a recorded ADR; do not allow architecture drift or duplicate business logic.

---

## 10. Local setup and configuration contract

### 10.1 Prerequisites

Git, Docker with Compose, Python 3.14.7, uv 0.14.0, Node.js 24.21.0, npm, and a supported PostgreSQL+pgvector image. LLM credentials are not required for Phase 1. Local integration tests must run without paid cloud accounts.

### 10.2 Target developer commands

Phase 4 supports `setup`, `up`, `down`, `logs`, `lint`, `test`, `api-types`, `smoke`, `migrate`, `seed` and `train`. After migration and seeding, `make train` downloads verified public MiniLM files if absent, runs validation and indexes public roles. `make down` retains named volumes.

```bash
git clone <your-repository-url>
cd careerlens-ai
cp .env.example .env
make setup
make up
make migrate
make seed
make ingest
make train
make test
make evaluate
make smoke
```

| Command | Contract |
|---|---|
| make setup | Install/validate locked dependencies and local env prerequisites |
| make up / down | Start/stop Compose services and health checks; down must not delete volumes by default |
| make migrate | Apply Alembic migrations once, with migration compatibility checks |
| make seed | Idempotently seed deterministic synthetic data |
| make ingest | Validate and build versioned corpus/index |
| make train | Fit baselines and candidate models; export artifacts/run metadata |
| make evaluate | Evaluate fixed manifests and write JSON/CSV/Markdown evidence |
| make test | Backend unit/architecture and optional live integration checks, plus frontend typecheck |
| make lint | Formatting, static analysis, type checks, architecture |
| make smoke | Verify API, UI and representative end-to-end flow |
| make logs | Redacted service logs |

### Phase 4 local quick start

The local foundation targets Python 3.14.7, uv 0.14.0, Node.js 24.21.0 and npm. Install those runtimes first. From PowerShell, create local-only environment settings and install locked dependencies:

```powershell
Copy-Item .env.example .env
# Edit .env and replace POSTGRES_PASSWORD with a local-only value.
python -m pip install --user uv==0.14.0
python -m uv sync --project backend --locked --all-groups
npm ci --prefix frontend
```

With Docker Desktop's Linux engine running, start the local services and check the API/UI:

```powershell
docker compose up --build -d
docker compose run --rm api uv run --frozen alembic upgrade head
docker compose run --rm api uv run --frozen python -m careerlens.seed
make train  # or mingw32-make train on Windows
python scripts/smoke.py
```

The web shell is at `http://localhost:3000`; API liveness/readiness are at `http://localhost:8000/health/live` and `/health/ready`. Readiness checks PostgreSQL connectivity; Redis is optional. Apply migrations and seed the taxonomy before running the [resume demo](docs/phase-03.md). The worker handles extraction, retention cleanup and test jobs. Login is disabled by default. Keep the database password consistent with any existing volume. Use `docker compose logs -f postgres api worker` to inspect startup and activity.

Run `make lint` and `make test` or their direct equivalents. Regenerate OpenAPI types with `make api-types` while the API is running. See [Phase 2](docs/phase-02.md) for the dedicated test database requirement, controlled identity smoke and synthetic dataset contract.

Default proposed local endpoints: UI http://localhost:3000, API http://localhost:8000, OpenAPI http://localhost:8000/docs (dev only), private MLflow http://localhost:5000 (optional local). Bind database/Redis to internal network unless explicit local debugging needed.

### 10.3 Environment variables

| Variable | Purpose |
|---|---|
| APP_ENV, LOG_LEVEL, PUBLIC_BASE_URL | Runtime config; production rejects unsafe dev mode |
| DATABASE_URL, REDIS_URL | Private DB/cache endpoints; secrets where applicable |
| LLM_PROVIDER, LLM_MODEL, OPENAI_API_KEY | Adapter/model selection; backend/secret store only |
| EMBEDDING_MODEL, EMBEDDING_DIM, EMBEDDING_VERSION | Pinned model/index compatibility |
| RANKER_VERSION, CORPUS_VERSION, PROMPT_VERSION | Serving version selection |
| OIDC_ISSUER, OIDC_CLIENT_ID, OIDC_CLIENT_SECRET | Identity configuration (secret only server-side) |
| SESSION_SECRET, SESSION_TTL_SECONDS | Secure session/CSRF settings |
| OBJECT_STORE_BACKEND, S3_BUCKET, AWS_REGION | Local/private S3 storage; task-role credentials |
| MAX_UPLOAD_BYTES, MAX_INPUT_CHARS, TOP_K | Request/retrieval limits |
| LLM_TIMEOUT_SECONDS, LLM_MAX_TOKENS, DAILY_LLM_BUDGET | Provider bounds, per-user/global limits |
| JOB_MAX_ATTEMPTS, JOB_LEASE_SECONDS | Bounded worker retries |
| RETENTION_DAYS, DEMO_MODE | Data lifecycle and synthetic demo controls |
| MLFLOW_TRACKING_URI | Private/local experiment tracking |

Check required config at startup; .env.example contains placeholders, never real keys. Browser bundles only receive safe public origin/config, not secrets. In CI use short-lived test credentials and mock provider interfaces. Hosted credentials use IAM/task identity and Secrets Manager, not root keys.

---

## 11. Evaluation, results and quality gates

### 11.1 Benchmark plan

| Module | Baseline / comparison | Metric and aspirational target |
|---|---|---|
| Role retrieval | Keyword vs semantic vs hybrid retrieval | Recall@10 ≥ 0.90, coverage by role family |
| Recommendation | TF-IDF vs semantic vs learned vs hybrid | Precision@5 ≥ 0.85, NDCG@10 ≥ 0.85 |
| Resume extraction | Rule-based vs schema-constrained LLM | Entity-level F1 ≥ 0.90 |
| Skill gap | Exact alias match vs semantic normalization | Macro F1 ≥ 0.85; distinguish unverified from missing |
| Essay feedback | Rubric baseline vs evidence-constrained LLM | Human rubric usefulness ≥ 4/5; unsupported achievement claims target 0 |
| Sentiment | TF-IDF logistic regression vs transformer | Macro F1 ≥ 0.85, class-level breakdown |
| Theme analysis | TF-IDF/keyphrase vs embedding clusters | Human coherence rating, theme coverage/error examples |
| RAG | No-retrieval control (offline only), keyword, vector, hybrid | Recall@5 ≥ 0.90, MRR, answer faithfulness ≥ 0.90, citation correctness ≥ 0.95 |
| Abstention | Answerable vs unanswerable prompts | Report precision/recall for abstention; target ≥ 0.90 recall on unanswerable set |
| Performance | Warm/cold load tests under fixed environment | p95 non-LLM API ≤ 500 ms; separate LLM e2e and job latencies, cost/request |
| Security/reliability | Ownership, injection, deletion, timeouts, retries | Zero observed unauthorized disclosures; critical tests all pass |

These targets are engineering goals, not attained metrics. Report denominators and exact set definitions, seed, versions, hardware, concurrency and actual measured values; a failed target requires analysis and honest reporting, not altering the split or metric. A high synthetic score is not proof of real-world effectiveness.

### 11.2 Evaluation protocol

1. Build independently reviewed labels: 0/1/2 relevance per profile-role group, span/entity extraction gold, review sentiment labels, question evidence IDs and answerability flags.
2. Split profiles and near-duplicate source/template groups before fitting; include cold-start roles and out-of-domain stress cases. Keep train/validation/test manifests immutable after sign-off.
3. Tune on validation only; log parameters, seeds, feature definitions and artifact hashes in MLflow. Fit preprocessing on training set.
4. Compare all baselines on the same test queries and metrics. Show confidence intervals if sample size supports bootstrap by query/group; otherwise show sample counts and limitations.
5. Compute ranking metrics per query and macro average; report F1 definition/class support, Recall@K denominator, unsupported-claim and citation rates. For RAG distinguish retrieval ground truth, citation ID validity and human-checked semantic support.
6. Include LLM judge calibration against a human-reviewed subset, prompt/model version, token/cost accounting. Do not treat judge scores as objective truth.
7. Store sanitized predictions, aggregate metrics, plots (ranking bars, PR curve where valid, confusion matrix, latency histogram, annotated examples), benchmark command and commit ID.
8. Promote only an approved compatible model/artifact version. If the advanced model is worse than baseline on validation, or fails a predeclared held-out release gate, serve the approved baseline and disclose the evidence; do not tune on held-out test.
9. Track metrics for synthetic guest interactions only in demo; measured feedback is not employment outcomes. Use useful-result rate, time to first recommendation, citation usage and feedback participation as product proxies.

### 11.3 Required tests and release gates

| Layer | Tests |
|---|---|
| Domain | Profile confirmation, score bounds, distinct unknown/missing states, constraints and ownership invariants |
| Application | Deterministic use cases; mocks at ports; idempotency; fallback behavior |
| Persistence/integration | Real PostgreSQL+pgvector, migrations from empty and upgrades, index compatibility, concurrency, worker lease/retry |
| ML | Stable splits, no data leakage, artifact/version loading, deterministic baseline, empty inputs, cold start and metrics fixtures |
| RAG/LLM | Injection corpus, malicious citation IDs, unknown evidence, timeout, malformed output, no provider-key leakage |
| API/security | Authentication, CSRF, authorization/IDOR, rate limit, upload validation, HTML/XSS, deletion, admin boundary |
| UI | Type checking, accessible components, loader/empty/error, responsive layouts, typed contract |
| Browser E2E | Guest demo, student upload-confirm-rank-gap, company compare, essay, cited chat, save/delete, protected admin |
| Deployment | Container health, ready check, migration, HTTPS, private DB, rollback, public smoke, denied unauthenticated requests |

Release requires passing security-critical tests, explicit dataset provenance, no fake or stale UI data, successful local reproducibility and staging smoke. Aspirational model targets are not security bypasses and must never be advertised as achieved unless measured.

---

## 12. Security, privacy and responsible AI

- Implement OIDC authorization-code with PKCE, state/nonce, validated issuer/audience/expiry and server-managed secure HttpOnly SameSite cookies; HTTPS hosted; CSRF defense on mutations, restrictive origin and allowed methods. Store no bearer token in localStorage. Enforce role/owner checks on every private endpoint. Local demo/test identity is impossible to activate in production.
- Rate-limit guest, upload, chat and expensive ML endpoints by authenticated principal/IP as appropriate; set upload limits, provider budgets, timeouts and retry limits. Avoid public unbounded LLM access.
- Verify file type/signature/size and parse under constrained resources; do not execute file content; no arbitrary remote URLs in import; approved admin corpus only.
- Data minimization: collect only relevant skills and preferences, avoid protected attributes and unnecessary PII. Explain any provider processing before sending user text; redact and use a consent gate. Document provider retention terms before real uploads are enabled. Public portfolio mode should use synthetic fixtures and disable real resume/essay uploads until privacy requirements are verified.
- Default proposed retention: raw private uploads 7 days, chats/essays 30 days unless user deletes sooner, confirmed profile until account deletion; verify configured TTL/scheduled purge. Deletion revokes access immediately and queues purge of object storage, derived rows, caches and private indexes; document backup expiry rather than promising immediate erasure from backups. Preserve minimal redacted audit records where necessary.
- Separate public and private corpus scopes, validate access before search and before citation output. Treat user text, docs and all model outputs as untrusted; no execution of model-supplied markup/URLs.
- Never infer sensitive personal traits, recommend discriminatory filtering, offer hiring guarantees, or sell outputs as employment screening. Distinguish self-report and evidence; show explainable scores, source dates, missing data and feedback controls.
- Log request IDs, endpoint, duration and error codes; exclude resume text, essays, chat content, secrets and raw identity identifiers. Redact exception details. Encrypt transport and hosted storage, backup DB and periodically test restore.
- Add dependency/secret scans, SBOM or dependency inventory, threat model, third-party license record and incident/rollback runbook. Admin actions are audited.

---

## 13. Deployment and operations

### 13.1 Local development (required)

Compose includes web, API, worker, PostgreSQL/pgvector, Redis and optional MLflow; local object volume and synthetic provider. Health checks and named volumes; migration is a one-shot service/task. Expose only intended dev ports, run containers non-root where practical, lock base images and keep secrets outside images.

### 13.2 Public AWS portfolio deployment (required target)

```mermaid
flowchart TB
  PUBLIC[Public reviewer browser] --> DNS[Custom domain or approved hosted DNS]
  DNS --> ALB[Public HTTPS ALB and ACM certificate]
  ALB --> WEB[ECS Fargate web task]
  WEB --> API[ECS Fargate API - private service]
  API --> WORK[Job table / ECS worker]
  API --> RDS[(Private RDS PostgreSQL + pgvector)]
  WORK --> RDS
  API & WORK --> OBJ[(Private S3)]
  API & WORK --> PROV[Approved LLM provider]
  API --> COG[OIDC identity provider]
  API & WORK --> CACHE[(Shared cache - optional)]
  WEB & API & WORK --> CW[CloudWatch]
  ECR[ECR pinned images] --> WEB & API & WORK
  SEC[Secrets Manager / IAM roles] --> API & WORK
```

- Use infrastructure as code; estimate monthly costs (ALB, ECS, RDS, NAT or endpoints, LLM usage, storage, logs, identity, optional Redis). Obtain explicit approval before creating billable resources. Use a low-capacity approved demo configuration and budget alarms; never imply billing coverage/free tier.
- Verify region/engine vector extension, embedding dimensions and connectivity before provisioning. Provision private subnets/security groups, least-privilege task/CI roles, DB backups and encrypted bucket; restrict ingress and outbound paths to required services. Plan controlled provider egress (budget NAT if necessary).
- Deploy frontend and backend immutable images, worker pinned to same backend revision. Use one-shot migration task with backup and backward-compatible schema before service rollout; no destructive migration without explicit approval and rollback planning.
- Configure HTTPS, DNS and cookie origin; health checks, secret injection, job retries, provider quota and rate limits. Keep admin and documentation routes protected/disabled publicly as appropriate.
- Deploy staging first; execute database, API, UI, job, RAG, auth and synthetic demo smoke tests; review logs and accessibility. Promote the exact tested image digests to public environment.
- Rollback: previous image digests, previous compatible model and corpus version, health-triggered deployment rollback; migration rollback only when explicitly safe else restore into separate DB and controlled switchover.
- If cloud credentials, budget, domain or approval are unavailable: finish local Compose and deployment templates, document precise manual prerequisites. **Do not claim "deployed" until a publicly accessible URL has been verified.** A cheaper alternative can be proposed via ADR, not silently substituted.

### 13.3 Monitoring and runbook

Track API latency/error rate, job queue age, retry/failure rate, request volume, LLM tokens/cost, abstentions, corpus and model version, retrieval latency and unauthorized attempts. Initial operational objectives (targets): 99% demo uptime during agreed test window, no exposed secrets, p95 non-LLM ≤500ms under documented load. Configure alarms for 5xx, worker backlog, DB saturation and spend. Run backup restore drill and deletion purge verification. Document how to disable LLM usage, rotate credentials, withdraw corpus, stop demo spending and tear down approved resources safely.

### 13.4 CI/CD

GitHub Actions PR checks: locked installs, lint/typecheck, architecture tests, pytest, Postgres integration, frontend builds/tests, OpenAPI drift, Playwright, secret/dependency/container scans. Use deterministic provider fixtures in CI; optional credentialed provider integration gated separately. Build immutable images only after tests; publish to ECR via scoped OIDC role when authorized; manual release approval, staging smoke and promotion. Record actual commit SHA, image digests, migration revision, results, environment and deployment URL. Never weaken a failing test to manufacture a green build.

---

## 14. Implementation roadmap and phase gates

| Phase | Scope | Prerequisite / gate |
|---|---|---|
| 0 | Repo audit, requirements, ADRs and acceptance plan | Read specification; resolve blockers |
| 1 | Foundation, modular architecture, config, Compose, CI scaffold | Health + boundary tests |
| 2 | Data, schema, migrations, auth/ownership, job worker | Real DB + fixture integrity |
| 3 | Profiles, upload and resume extraction | Evidence validation + deletion |
| 4 | Role retrieval, skill gap and recommendation models | Reproducible baselines, split integrity |
| 5 | Company review analysis and comparison | Counts, evidence, sentiment benchmark |
| 6 | Entry sheet analysis | Rubric, traceable feedback, provider failure |
| 7 | Corpus ingestion, hybrid retrieval and AI copilot | Source scope, citations, abstention |
| 8 | Complete API, student workspace and dashboard | Contract and authorization integration |
| 9 | Frontend design system and all website journeys | Real API, responsive and accessible |
| 10 | Model and RAG benchmarking, full testing and security | Honest metrics + critical gates |
| 11 | Container hardening, AWS IaC and staging | Approval, budget, safe staging |
| 12 | Public release and live verification | Staging sign-off and deployment approval |
| 13 | Final documentation, demo and portfolio evidence | Actual live/local status + reproducibility |

Use the companion prompts one phase at a time. Do not execute subsequent phases until acceptance is verified. This is a substantial multi-module project; do not compress it into one generated code dump. Build and test thin vertical slices at each stage.

---

## 15. Final deliverables and definition of done

- Original responsive website with functioning all eight modules; public synthetic demonstration plus controlled authentication.
- Versioned FastAPI API, OpenAPI spec, migrations and data manifests, complete source and lockfiles.
- Reproducible baseline/candidate ML training and evaluation, model cards, data card, honest metric tables, visualizations and limitations.
- Grounded copilot with citations, abstention and source verification; private-data controls and tests.
- Docker Compose commands, CI evidence, IaC, staging/public release runbook and verified public URL (or declared blocker).
- Architecture diagrams, ADRs, security and privacy documentation, test reports and troubleshooting steps.
- Demo walkthrough covering resume intelligence, rank explanation, skill gap, company compare, essay feedback and cited chat.
- Repository remains usable by a new reviewer from a clean checkout; no secrets or private data in history; all claims supported by actual artifacts.

### 15.1 Resume and portfolio presentation (after implementation)

**Suggested project title:** CareerLens AI — LLM-Powered Career Intelligence & Recommendation Platform

**Potential resume bullets (fill only with verified values):**
- Built an explainable hybrid career recommendation engine using Python, scikit-learn, embeddings and XGBoost; compared [actual baselines] and achieved [measured NDCG@10 / Precision@5] on [test set and size].
- Implemented evidence-linked resume/entry-sheet NLP extraction and a citation-grounded RAG copilot, measuring [actual extraction F1 / Recall@5 / citation correctness] on [documented evaluation corpus].
- Deployed a Next.js and FastAPI application using PostgreSQL/pgvector, Docker and [actual platform]; verified [test count], [latency with conditions] and [verified deployment URL].

Never label planned results as measured, claim production scale without evidence, or claim affiliation with ONE CAREER.

### 15.2 Evidence checklist

| Evidence | Status before work |
|---|---|
| Repository link and commit | Not created |
| Data card, manifests, independent labels | Planned |
| Baseline vs proposed model table | Planned |
| NLP/RAG/security evaluation | Planned |
| Automated test and CI reports | Planned |
| Deployed URL and live smoke evidence | Planned |
| Screenshots/demo video | Planned |

---

## 16. Implementation references

Consult the official documentation for the installed versions at implementation time; these are reference entry points, not claims of verified compatibility.

- FastAPI: https://fastapi.tiangolo.com/
- Next.js: https://nextjs.org/docs
- PostgreSQL: https://www.postgresql.org/docs/
- pgvector: https://github.com/pgvector/pgvector
- SQLAlchemy: https://docs.sqlalchemy.org/
- scikit-learn: https://scikit-learn.org/stable/
- XGBoost: https://xgboost.readthedocs.io/
- Sentence Transformers: https://www.sbert.net/
- Hugging Face: https://huggingface.co/docs
- OpenAI API: https://platform.openai.com/docs/
- MLflow: https://mlflow.org/docs/
- Docker: https://docs.docker.com/
- AWS ECS: https://docs.aws.amazon.com/ecs/
- O*NET: https://www.onetcenter.org/
- ESCO: https://esco.ec.europa.eu/
- OWASP: https://owasp.org/

Verify source licenses and terms separately and record them in the data card. Use this specification and the companion prompt pack as the implementation source of truth.
