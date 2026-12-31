# CareerLens AI

CareerLens helps students explore fictional roles, review evidence from a résumé, compare skill requirements and investigate company reviews. It is an independent research prototype. Scores express relative relevance. They do not predict hiring outcomes. There is no affiliation with ONE CAREER.

**Local demo available · Vercel migration prepared; hosted release unverified.** No verified public URL. Follow the [Vercel deployment guide](VERCEL_DEPLOYMENT.md) for the two-project setup and remaining release checks. See the [audit and reviewer handoff](docs/phase-reports/phase-13.md), [demo walkthrough](docs/demo.md), [local deployment runbook](docs/deployment.md) and [original design goals](SPECIFICATION.md).

## Run locally

Use a clean checkout, Git, Docker Compose v2 with Linux containers, GNU Make (`mingw32-make` on this Windows host), Python **3.14.7**, `uv` **0.14.0** installed for that Python, Node **24.21.0** and npm. Allow access to package and image registries. Use fictional inputs only. Run from the repository root with ports 3000 and 8000 free.

```sh
python -m pip install uv==0.14.0
make setup
```

Copy `.env.example` to `.env` once (`Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` in a fresh POSIX checkout). Keep `.env` private. For the optional single-student demo on loopback set `LOCAL_DEV_IDENTITY_ENABLED=true`, `APP_ORIGIN=http://localhost:3000` and `SESSION_SECRET` to a fresh value from `python -c "import secrets; print(secrets.token_hex(32))"`. Leave provider credentials empty and `CHAT_PROVIDER=mock`. Default sign-in is disabled. Never expose development identity to a network.

```sh
docker compose up -d --wait postgres redis
docker compose build api
make migrate
make seed
make train
make ingest
make evaluate
make up
docker compose up -d --wait
make smoke
```

Start the database first. On an empty volume the web service waits for API readiness, which requires migration `009_workspace`. `train` fetches and verifies pinned MiniLM files if missing, regenerates the synthetic ranking artifact and indexes active roles. Run it before `ingest` on a fresh machine because both need the encoder. If downloads are restricted, supply the approved `model.onnx` and `tokenizer.json` under `backend/artifacts/minilm/` matching the [pinned hashes](backend/src/careerlens/adapters/outbound/minilm.py). `evaluate` replays frozen test scoring. Do not tune against its results.

Open [the guest demo](http://localhost:3000/demo) or [local API documentation](http://127.0.0.1:8000/docs). To connect Supabase authorization, follow the [local Supabase Auth setup](docs/supabase-auth.md). Use `make logs` to troubleshoot, `make benchmark` for local HTTP measurements and `make down` to stop the stack while preserving volumes. `python scripts/phase11_smoke.py` runs a separate production-mode exercise on port 13111 and removes its disposable stack.

```sh
make lint
make test
make api-types
npm run build --prefix frontend
```

`make test` runs pytest and frontend type checking. Integration coverage requires a separate disposable `_test` database and Redis, with no worker attached. See [test and browser instructions](docs/phase-reports/phase-13.md). Review generated contract changes before accepting them.

## Where to look

| Web routes | What to inspect | Evidence |
|---|---|---|
| `/`, `/demo`, `/demo/skill-gap`, `/demo/entry-sheet` | Synthetic profile, transient ranking, sample gap and writing feedback | [Browser tests](frontend/tests/e2e/site.spec.ts) |
| `/sign-in`, `/profile` | Session, preferences, PDF/TXT evidence review and confirmation. Pasted text is an API capability. | [Résumé tests](backend/tests/integration/test_resume.py) |
| `/roles`, `/roles/{id}`, `/recommendations`, `/skill-gap` | Filters, ranking components and unknown versus reported gaps | [Ranking tests](backend/tests/integration/test_ranking.py) |
| `/companies`, `/companies/{id}`, `/compare` | Counts, dates, suppressed samples and comparison of up to three companies | [Analytics tests](backend/tests/integration/test_company_analytics.py) |
| `/entry-sheet` | Private draft and asynchronous rubric feedback in development | [Essay tests](backend/tests/integration/test_essay.py) |
| `/copilot` | Synthetic guest or signed-in chat, citations and abstention | [Copilot tests](backend/tests/integration/test_copilot.py) |
| `/dashboard`, `/saved`, `/settings` | Persisted counts, opt-in feedback and deletion | [Workspace tests](backend/tests/integration/test_api_v1.py) |
| `/admin/corpus`, `/admin/jobs` | Server-authorized corpus operations and job status | [API contract](docs/phase-08.md) |
| `/methodology`, `/privacy` | Limitations, consent and retention disclosures | [UI implementation](frontend/app/workspace.tsx) |

## Runtime

The hosted target uses separate Vercel projects for `frontend/` and `backend/`, Neon PostgreSQL with pgvector, Upstash Redis, and private Vercel Blob. Vercel Cron invokes the existing leased job handlers. See the [hosted architecture and setup](VERCEL_DEPLOYMENT.md).

```mermaid
flowchart LR
  Browser --> Web[Next.js 16.5 / React 19 / TypeScript]
  Web -->|Same-origin proxy| API[FastAPI v1]
  API --> DB[(PostgreSQL 16 + pgvector)]
  Worker[Python worker] -->|Leased jobs| DB
  API --> Redis[(Redis)]
  API --> Files[Local private volume]
  Worker --> Files
  API --> Rank[MiniLM ONNX and lexical ranking]
  API -. optional .-> Provider[Approved provider]
  Worker -. optional .-> Provider
```

API and worker share one Python package. SQLAlchemy and Alembic manage storage and schema. PostgreSQL owns sessions, durable jobs and search data. Redis supports caching and readiness. The browser uses a restricted proxy to [FastAPI](docs/openapi-v1.json). See [architecture](docs/architecture.md) and [security](docs/security.md).

Local chat defaults to a deterministic extractive mock. OpenAI chat and essay adapters and a configurable structured extraction endpoint require separate configuration. The staging design disables provider calls, uploads, private essay analysis and synthetic imports through the API. Live-provider performance, human review and hosted authentication remain unverified.

## Measured ranking results

Each split has 20 profiles across two families and 30 judged roles per profile. Coverage is the fraction of the 60 distinct roles returned in any top ten. Validation selected hybrid weights. Test families were Embedded and Streaming. Values rounded to three decimals.

| Split | Method | Precision@5 | Recall@10 | NDCG@10 | Coverage@10 |
|---|---|---:|---:|---:|---:|
| Validation | B0 TF-IDF | .970 | .801 | .915 | .967 |
| Validation | B1 semantic + skills | 1.000 | .984 | 1.000 | 1.000 |
| Validation | B3 hybrid | 1.000 | .984 | 1.000 | 1.000 |
| Held-out test | B0 TF-IDF | .940 | .857 | .930 | .867 |
| Held-out test | B1 semantic + skills | .960 | 1.000 | 1.000 | .950 |
| Held-out test | B3 hybrid | .960 | 1.000 | 1.000 | .933 |

**Synthetic evidence only.** Skill overlap generates the labels and contributes to ranking. B3 ties B1 on test NDCG and covers one fewer role. B2 learning-to-rank remains deferred pending independent judgments. No human usefulness or real-world accuracy claim follows from these scores.

[Validation artifact](backend/ranking/ranker.json) · [Held-out JSON](backend/evaluation/phase10-0836e264582e.json) · [Profile CSV](backend/evaluation/phase10-0836e264582e.csv) · [Intervals, timings and unmeasured targets](docs/evaluation.md) · [Model card](docs/model-card-ranking-v1.md)

## Data and permissions

`synthetic-v1` contains 1,170 generated records across ten families. It includes 300 roles, 20 companies, 500 reviews, 50 skills, 50 guides, 100 profiles, 100 questions and 50 examples. Train, validation and test contain 702, 234 and 234 records. Fixtures carry `LicenseRef-CareerLens-Synthetic-Internal`. No repository-wide software license was found. Confirm rights before redistribution. See the [synthetic data card](docs/data-card-synthetic-v1.md) and [attribution inventory](docs/frontend-assets.md).

CareerLens also has an independent real-data track: `make occupations` verifies and builds 100,917 O*NET 31.1 importance ratings across 910 U.S. occupations. Visit `/occupations` after generation and restart the web service. This is occupational survey/analyst data with weak related-occupation links, not a vacancy corpus, user outcomes or employer reviews. See the [full audit, licensed source hashes and measured results](docs/phase-reports/security-final-review.md#real-dataset).
