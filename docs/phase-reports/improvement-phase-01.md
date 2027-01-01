# Improvement Phase 1 — Repository and live deployment audit

**2027-01-01 UTC · COMPLETE for the audit · release blocked**

The anonymous demo fails before the first stage. The production API answers requests, but its database check fails and SQL-backed requests return 503. The occupational data fails separately because the two public file paths serve HTML. Student registration is absent. The evidence below identifies the failing boundaries. It does not establish the underlying PostgreSQL error or authorize repairs.

## Latest Phase 1 verification · 06:41–06:43 UTC on 2027-01-01

**COMPLETE for the audit. Release blocked.** `main` tracked `origin/main` at `b3086c8b6544a313a9481c5874ed55bf6a3581ee`. The pre-existing working change to this report was retained. This pass updated the report and `scripts/audit-public.cjs` only. The diagnostic now accepts `--compose`, captures MIME types and waits for a visible dataset result or failure. No change to runtime code, infrastructure, data or contracts. No ADR, commit, push or deployment. Earlier sections below retain the chronology of the initial outage, recovery and previous test runs.

The anonymous visitor opens Next.js, which requests public data through FastAPI for ranking and discovery and fetches O*NET files independently. Both production aliases stayed on the same READY deployments across the browser run. Web `dpl_7wQJmoPLxwvxaPz8dXxHhhVePTgb` matched HEAD and API `dpl_GteZNmKvDJivbJTQHYYcSpgkiVBA` matched `d4ba2d0`. The production names and runtime defaults matched the inventory below. `git diff d4ba2d0 HEAD -- backend/src/careerlens/adapters/outbound/database.py` showed only formatting. The composition change reordered an import. Neither explains a different connection policy. Both versions wire administrator login. The removed identity adapter was not wired into this deployment.

### Latest symptom table

Times are browser observations in UTC. IDs belong to the response named in each row. Static local responses supplied no ID.

| Surface | Local Compose | Public alias |
|---|---|---|
| Home readiness | 06:42:11.983 200 both true `04466b6e-d37e-42fb-80af-ccdfb091015a` | 06:41:39.203 503 database false, cache true `df85b2aa-aaa7-4efa-87a0-d12976dbc569` |
| Demo dashboard | 06:42:12.907 200 `62e29d6b-8dee-4e23-b9c7-f5e635d83882` | 06:41:41.482 503 `database_unavailable` `b5cd666f-21fa-4b6d-bee4-8f42eef3453e` |
| Demo recommendations | 06:42:12.996 200 six results `6f362a61-a43c-4840-a4d7-79a4fc2d81dc` | 06:41:42.366 503 `07184fa5-24e1-4df9-a1f5-28ff6c16794a`, repeated 06:42:28.769 `64fae1ab-e475-402c-a98f-7109d4e0fa35` with “Storage request failed” |
| Roles | 06:42:13.708 search rendered. List via gap page 06:42:19.209 200 `52f85876-b8aa-48c9-b0e8-b442816aa55d` | 06:41:44.507 503 `a58dffc1-d308-45cf-b06f-eaf39469bdfa`, repeated 06:42:31.244 `849eae23-ec8c-4705-88dc-a667275c02cb` with `database_unavailable` |
| Occupations | CSV 06:42:14.865 and JSON 06:42:14.870 both 200 with correct types. 910 occupations and 100,917 ratings rendered | CSV 06:41:46.567 `bom1::iad1::zkzcn-1798785705975-73d19e04a9ea` and JSON 06:41:46.572 `bom1::iad1::2b25c-1798785705975-aa13f418ea68` both 200 `text/html`. Same failure at 06:42:34.445–446. Both rounds displayed “real dataset is unavailable” |
| Methodology | 06:42:16.006 200, heading present | 06:41:46.989 200 `bom1::iad1::sf5lq-1798785706387-02cb43b5e2a1`, same heading |
| Health | Proxy 06:42:16.870 200 `c0eab4e6-1c97-46fe-a847-db1ecbfba2b0` | Direct live 06:42:09.316 200 `f6726034-85e4-49fc-a8d4-feb75c439e08`, ready 06:42:10.125 503 `d67b061d-f257-4411-8494-1cca0e0563dd`, proxy 06:42:35.155 503 `79cdc7f2-5b64-4b23-8de0-2657c7080143` |

Vercel `get_runtime_errors` returned no errors for either project over 15 minutes. `get_runtime_logs` for production over three minutes returned no web rows and matched API 503s for initial ranking (159.72 ms), roles (11.79 ms), direct readiness (45.59 ms) and repeat ranking (33.8 ms). The direct roles request at 06:42:11.117 returned 503 `211c4ca2-fc7c-4e83-b7fd-db33677617fb` in 14.49 ms inside FastAPI. No specific database exception or SQLSTATE surfaced. Persistent in this sample. The database operator should correlate these UTC times with connection and query logs using the read-only checks in the repair plan. Neither a proxy timeout nor a Blob read explains these particular responses.

`/api/v1/features` at 06:41:49.921 returned 200 `59784779-28d8-4414-a67a-d409f0866095` with uploads, private essays and chat disabled. Local 06:42:17.504 returned 200 `a1ee1478-e884-4797-9a63-964cf5f2f964` with the first two enabled and mock chat. `adapters/inbound/api/v1/student.py:175–191` explicitly disables uploads and private essays in production. Its login flag alone cannot establish student access. Database recovery alone will leave these restrictions intact.

### Commands and evidence gates for this pass

- `git status --short --branch`, `git log -1 --format='%H %s'`, `docker compose ps -a --format '{{.Service}} {{.State}} {{.Health}}'` and read-only SQL using the command below confirmed five healthy services, `010_admin_auth`, vector 0.8.0, 300 roles, 300 embeddings and a recent worker heartbeat.
- `node --check scripts/audit-public.cjs` passed. `node scripts/audit-public.cjs --compose | Out-File -Encoding utf8 "$env:TEMP/opencode/cl-phase1-repeat.log"` recorded the observations above in Chromium 161.0.8219.4. The script reports failures as data. Its exit code does not certify hosted health.
- In `backend`, `& "$env:TEMP/opencode/cl-phase1-venv/Scripts/python.exe" -m pytest tests/unit tests/architecture -q --tb=no` passed 94 in 13.05 s. `npm run typecheck --prefix frontend` and `npm run lint --prefix frontend` passed. The in-memory OpenAPI and temporary TypeScript regeneration commands below matched 55 paths and the checked-in declarations. `git diff --check` passed with Windows line-ending warnings. The earlier exclusions for full build, E2E, integration, provider and load tests still apply.
- Historical performance evidence also includes four `backend/evaluation/phase10-benchmark-20261225T*.json` files. The `122818Z` artifact reports 20 readiness samples, median 28.37 ms and nearest-rank p95 122.85 ms. It excludes production conditions, cold process starts, authenticated async job latency and live LLM measurements. No benchmark was rerun or used to award points.

The five Phase 1 acceptance checks below remain satisfied. The hosted SQL diagnosis, release gates and approvals remain open. **Stop before Phase 2.**

## Earlier Phase 1 verification after local recovery

**Status — COMPLETE for Phase 1. Hosted release remains blocked.** This section supersedes the earlier local outage observations and the local column of the historical module matrix below. All times are UTC on 2027-01-01. The full 463-line improvement pack matched the Downloads copy. The checkout on `main` began this repeat audit at `b53cbf8806569f24df781d1d89ed30a43dd01e69` with only this existing report untracked. During the checks, `main` and `origin/main` advanced to `b3086c8b6544a313a9481c5874ed55bf6a3581ee` with only the report added. The web alias changed from `dpl_E5fv6wJiQJkFwcgAagZeBjx65CCJ` to `dpl_7wQJmoPLxwvxaPz8dXxHhhVePTgb` between metadata reads. Browser observations are for the public alias. The exact switch time is unknown. The API stayed at `dpl_GteZNmKvDJivbJTQHYYcSpgkiVBA` (`d4ba2d0`). No commit, push or deployment command was issued during this recheck. Only this report was edited. No ADR or product change was needed.

### Fresh anonymous browser comparison

Chromium 161.0.8219.4 used separate contexts for `http://localhost:3000`, `https://careerlens-web-weld.vercel.app` and `https://careerlens-api-phi.vercel.app`. The first two columns below refer to the web origins. Document GETs returned 200. Local HTML and static responses had no request ID. IDs below identify the data requests unless marked as documents. The earlier evidence table retains the initial samples.

| Surface | Local Compose observation | Hosted observation and request ID |
|---|---|---|
| Home | 06:36:43.718 readiness 200, both true, `d276af06-bf90-4bd6-886e-ebebff1be2e3` | 06:36:58.006 readiness 503, database false and cache true, `76fadc37-2af3-441d-a827-a2cf52ffe461`. API and catalog unavailable |
| Demo | 06:36:44.786 ranking 200, six results, null fallback, `cba3f4f6-1de7-410a-95f6-a3d773d4052e` | 06:37:01.360 dashboard 503 `4557ee5d-5641-4385-935c-cb491391f353`, 06:37:01.845 profile 200 `3a586f75-a2b9-40bd-8703-19e39e1c296c`, 06:37:01.846 ranking 503 `afa97827-a780-4c9e-a035-3ad7f0fb1106`. Storage request failed |
| Roles | Search rendered. Explicit 06:37:43.104 list GET returned 30 rows, 200 `0a6019c8-2b17-4c16-a962-9d1c23fa65e3` | 06:37:03.733 list 503 `database_unavailable`, `1de804fe-168a-4f99-9912-0bd1b7480042` |
| Occupations | 06:36:46.601 CSV and JSON had correct types, 910 occupations and 100,917 ratings rendered | 06:37:05.210 CSV `bom1::iad1::czhq6-1798785424607-625dde52b5e7` and 06:37:05.318 JSON `bom1::iad1::fbn89-1798785424607-c4a65d807c0b` both 200 HTML. Unavailable message confirmed by waiting for the actual page state |
| Methodology | 06:36:47.468 heading rendered | 06:37:06.113 heading rendered, document `bom1::iad1::zkzcn-1798785425483-691a5f46318d` |
| Public health | 06:36:48.366 proxy 200 `bd8a53c8-40fb-4615-b4ee-8d348c461f9b` | 06:37:08.077 proxy 503 `36462c9f-c825-4c22-a597-936cc0529086`. Direct API 06:37:22.080 live 200 `8ebe1903-6caf-4b3e-8214-5e8df7c27a88`, 06:37:22.848 ready 503 `0e070274-4a94-442d-b9e3-b1e9080cdb2c`, 06:37:23.572 roles 503 `7403efa1-fb4a-416f-b94b-d54cbec1a2cf` |
| Student access | 06:36:53.350 admin form only | 06:37:20.178 admin form only, document `bom1::iad1::k4dpk-1798785439555-dc291c52cff4` |

**Failure attribution.** Vercel production `get_runtime_logs` over eight minutes matched the home readiness, demo dashboard, ranking, roles, direct readiness and direct roles IDs above to 503s in 22.82, 174.8, 8.8, 7.75, 38.89 and 8.23 ms respectively inside FastAPI. `get_runtime_errors` alone returned no errors over 15 minutes. The repeat failures persisted after local recovery. There was no SQLSTATE or specific PostgreSQL exception in the inspected logs. The exact managed database fault requires approved database-side diagnostics. The healthy local system does not establish which hosted connection, permission or migration check failed. Project metadata and production variable names were rechecked without decryption and matched the inventory below.

### Updated eight-module verification

| Module | Local test and remaining gap | Hosted endpoint evidence |
|---|---|---|
| Ranking | Six cards in Compose and six results in the separate Next build. No new quality measurement | POST 503 above |
| Resume | Unit checks passed. Local features allow uploads. No private upload performed | 06:37:09.347 `/features` 200 `54a49ff8-ee2a-49f3-b564-8affdd6ad685` reports uploads, private essays and chat disabled |
| Gap | 06:36:50.831 demo gap 200 `6c29b00a-eb8e-4cd8-9daa-3efe2dd0721d`, matched skills visible | 06:37:13.364 prerequisite roles 503 `2fb620ed-3ae2-44be-bd6d-7bcb40e6d48b` |
| Entry sheet | 06:36:49.868 demo essays 200 `914258aa-9d27-4b9f-9d6b-17f057a90fbc`, five rubric keys but no analysis displayed | 06:37:11.021 demo essays 200 `b97cfa69-b37e-42bc-9101-0390eee6bf59`, same mismatch |
| Review | 06:37:43.052 first synthetic company's insights 200, count 20, `507614f9-b3fc-4e6a-90c3-d61048aa0409` | 06:37:16.670 company list 503 `69637ca1-7bda-44d2-8fac-21f412ecae19` |
| Comparison | 06:37:43.087 same-origin GET for two returned company IDs gave two results, 200 `fac9efa8-7c39-419b-ae72-6ad5546c844a`. API check only | 06:37:18.577 company list 503 `bf3fc9ba-ec58-409c-b997-82f67073639f` |
| Copilot | Mock only. 06:38:25.217 abstention 200 `325e237c-f782-4517-a48f-f8714ae41621` and 06:38:25.263 answered 200 `a8c55ac5-484c-41d7-aed6-2c18f368db78`, one citation. No semantic support judgment | Disabled per features. No hosted generation |
| Dashboard | 06:36:44.654 synthetic 200 `e8b8b52e-2ab5-4224-a6fb-7f63f043615b`, 06:37:43.114 guest `/me` 401 `64885836-7b4f-4a7d-a77a-31106093be8a`. Private flow untested | Synthetic 503 above. Prior `/me` 401 |

**Image parity matters.** Compose web rendered six cards but had zero buttons named `Next` on `/demo`. The API container's `composition.py`, `config.py` and `adapters/outbound/database.py` matched `d4ba2d0`, differing from HEAD after newline normalization. The readiness and access files matched HEAD. This is a partial source comparison, not a full image digest. The separately launched existing `.next` build on 32817 reached stages 1–6 with the local API, and displayed the restart control. Its first run finished before both chat responses were captured. A second run waited for the result and confirmed the mock responses and one citation above. That build's precise source commit is unverified. No claim of clean-build parity, live inference or complete guest workflow follows.

### Repeat verification record

- `git status --short --branch`, `git rev-parse HEAD`, `git show -1 --stat --format='%H %s'`, `docker compose ps -a --format '{{.Service}} {{.State}} {{.Health}}'` showed five healthy containers. Read-only `docker compose exec -T postgres sh -c 'psql -X -U $POSTGRES_USER -d $POSTGRES_DB'` confirmed `010_admin_auth`, vector 0.8.0, 300 roles, 300 embeddings of 384 dimensions and recent worker heartbeat. `docker compose exec -T api cat /app/src/careerlens/<file>` compared with `git show <revision>:backend/src/careerlens/<file>` in memory.
- From `backend`, `& "$env:TEMP/opencode/cl-phase1-venv/Scripts/python.exe" -m pytest tests/unit tests/architecture -q --tb=no` passed 94 in 14.98 s. The in-memory OpenAPI comparison below again matched all 55 paths. `npm run typecheck --prefix frontend` and `npm run lint --prefix frontend` passed. Counts are reruns, not additional cases.
- Browser recheck used inline Playwright via PowerShell here-strings piped to `node -` from the root, following the response collection in `scripts/audit-public.cjs` with Compose on 3000, fresh contexts, no API stubs and an explicit occupations text wait. For the supplemental guided test, `node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 32817` ran from `frontend` against local port 8000 and stopped afterward. Only local mock chat processed the two built-in synthetic questions. No external inference, service changes, release or Phase 2 work.
- The acceptance checklist below still applies. For the next authorized repair, establish checkout-to-container parity on isolated local data before attributing differences to hosting. Keep the healthy Compose volume intact. The hosted database and static publication checks remain the first release blockers.

## Original audit — revision and scope

- Initial `git status --short --branch` and `git rev-parse HEAD` showed `main` tracking `origin/main` at `85d0d1b89ec89ce21c43ed0114cf7c19a5fab755`. Only the supplied `CareerLens_AI_10_Phase_Improvement_Prompts.md` was untracked. The controlling instructions are lines 53–144 and 395–440 of that pack. Earlier build and frontend phases are historical.
- During observation both refs advanced to `b53cbf8806569f24df781d1d89ed30a43dd01e69`. `git diff --name-only 85d0d1b HEAD` showed just the prompt pack and `scripts/audit-public.cjs`. The Vercel frontend alias also moved. No commit, push, deployment, secret change, service provisioning, database write or paid inference command was issued by the auditor. Check any concurrent Git automation before edits to a deployment branch.
- Audit additions are the allowlisted anonymous Playwright diagnostic `scripts/audit-public.cjs` and this report. No changes to product code, API, data, models, migrations, lockfiles, architecture or hosted configuration. No new ADR. See the environment recovery note below.
- Inventory reviewed across `README.md`, `SPECIFICATION.md`, `LOCAL_RUN.md`, `VERCEL_DEPLOYMENT.md`, `docs/{architecture,deployment,security,evaluation}.md`, `docs/adr/`, cards, `docs/phase-reports/`, `docs/frontend/`, OpenAPI, test suites, Compose, Make, CI, Vercel configuration and source. `SPECIFICATION.md` and the staging runbook describe an older AWS target. `LOCAL_RUN.md` predates the modules. The Vercel guide's minute schedule and README's readiness revision 009 conflict with current evidence.

## Actual deployment and intended path

| Production alias | Project facts | Deployment evidence |
|---|---|---|
| [Web](https://careerlens-web-weld.vercel.app/) | `careerlens-web`, root `frontend`, Next 16.5.3, Node 24.x, `iad1`, automatic install and `npm run build` → `next build`, standalone output locally | READY `dpl_3c3vXhrM7sMc2KE1RRoZtBYrKh7a` at 85d0d1b initially. Later READY `dpl_E5fv6wJiQJkFwcgAagZeBjx65CCJ` at b53cbf8. Exact alias switch time unobserved. |
| [API](https://careerlens-api-phi.vercel.app/health/live) | `careerlens-api`, root `backend`, FastAPI, Python 3.14, `bom1` deployment, automatic Python install, `backend/vercel.json` verifies/fetches MiniLM via `verify(ROOT, fetch=True)` | READY `dpl_GteZNmKvDJivbJTQHYYcSpgkiVBA` at `d4ba2d018a9a802b5b75e78e268153a0614cf34f` throughout. `git diff --stat d4ba2d0 HEAD -- backend` shows 14 files including auth/config, dependencies and tests. Both revisions wire AdminPasswordAuth. No causal link established to the outage. |

```mermaid
flowchart TD
  B[Anonymous browser] --> W[Next.js web]
  W -->|restricted same-origin proxy| A[FastAPI index.py → vercel_app → composition]
  A -->|readiness false and SQL 503| D[(PostgreSQL)]
  A -->|PING passed| R[(Redis)]
  A -. private operations unverified .-> S[Blob adapter]
  A -. runtime unverified .-> M[MiniLM and ranker]
  C[Daily cron] -->|Bearer required| A
  W -->|both URLs return HTML| H[Catch-all page]
  subgraph Desired verified paths
    D2[Approved pooled TLS database] --> V[010 + vector + active seed + published indexes]
    O[Licensed pinned O*NET build] --> P[Web static JSON and CSV]
    J[Approved bounded schedule] --> Q[Leased work + retention + heartbeat]
  end
  D -. verify .-> D2
  W -. serve files .-> P
  C -. reconcile plan .-> J
```

### Access and configuration inventory

Vercel connector and scoped CLI read access worked. No checkout `.vercel/project.json` link in root, web or API. No matching Vercel/DB/Redis/Blob/provider credentials exported in the initial process. Local `.env` and `careerlens.env` contain legacy identity names, including OIDC and Supabase. Neither file is tracked. Presence does not verify credentials. No environment values were printed, pulled or decrypted.

- Production names returned by `filter_project_envs` with decryption off were `CAREERLENS_API_INTERNAL_URL` on web and `APP_ENV`, `APP_ORIGIN`, `DATABASE_URL`, `REDIS_URL`, `SESSION_SECRET`, `CRON_SECRET`, `COOKIE_SECURE`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ADMIN_PASSKEY`, `CHAT_PROVIDER`, `DAILY_LLM_BUDGET`, `USER_DAILY_LLM_BUDGET`, `BLOB_READ_WRITE_TOKEN` on API. No visible large-body flag, model/key pairs or provider approvals. See `docs/vercel.env.example`, `backend/src/careerlens/config.py` and `.env.example`. No inference about secret validity from names. Previously reported exposed provider key requires owner revocation and rotation through the provider console before reuse.
- `frontend/app/api/v1/[...path]/route.ts` validates paths and methods, limits uploads to 6 MiB and other bodies to 1 MiB, forwards selected headers including origin, cookies, CSRF, request ID and idempotency key, uses no-store, manual redirects and 15 s timeout. Readiness maps to `/health/ready`. The separate `/api/health/ready` handler has 2 s timeout. Transport exceptions give `api_unavailable`. Public demo, roles, company and feature routes are distinct from cookie-protected workspace and admin routes. FastAPI checks actor, origin and CSRF on protected writes. `/internal/worker-tick` is outside the proxy and schema. Production docs/OpenAPI are disabled by `main.py`. No direct private endpoint probing or login attempted.
- `backend/index.py` → `src/careerlens/vercel_app.py` → `composition.build_app` validates settings and constructs the adapters. PostgreSQL owns sessions, private rows and jobs. `adapters/outbound/database.py` selects SQLAlchemy/psycopg, pre-ping, one connection per Vercel instance, zero overflow, 5 s pool wait, 300 s recycle. `readiness.py` separately connects with asyncpg, 1 s connect/query limits, and checks Alembic `010_admin_auth`, `provider_usage` and extension `vector`. `backend/migrations/versions/001_core.py` through `010_admin_auth.py` cover core/runtime, resume, ranking, companies, essays, Copilot, workspace and admin auth. Readiness does not check seed, vectors, model files, worker or Blob.
- Neon pooled PostgreSQL with TLS, Upstash TLS Redis protocol and private Vercel Blob are the intended services. Actual provider identities, endpoint, pooler, TLS parameters, role grants, schema version, limits and store privacy remain unverified. General production validation differs from the stricter historical staging checks. `storage.py` uses `redis-py`, public cache keys and private UUID-scoped Blob paths. `check_readiness.py` gates on database only. A successful Redis ping establishes connectivity only.

## Anonymous browser evidence

Times are 2027-01-01 UTC at browser response observation. IDs are API request IDs or Vercel edge IDs for documents/files. No cookies, response bodies, credentials or personal data saved. Browser Chromium 161.0.8219.4, Node 24.21.0. Each round used a fresh context. All document GETs below returned 200. The table records the requests that determine usability.

| UTC | Target | HTTP and redacted observation | ID |
|---|---|---|---|
| 06:18:01.549 | Web `/` | 200, API and catalog unavailable | `bom1::7fjwc-1798784281090-4b645f3f8018` |
| 06:18:12.076 | Web `/api/v1/health/ready` | 503 `not_ready`, database false, cache true | `3a1cf8e7-87ec-4ef8-9018-b5bf26b12f41` |
| 06:18:13.079 | `/demo` | 200, “Storage request failed” | `bom1::iad1::qqbl5-1798784292347-955c7738a374` |
| 06:18:13.960 | `/api/v1/demo/dashboard` | 503 `database_unavailable` | `de07ab0c-aa4d-4983-a68e-a58853dcd838` |
| 06:18:14.347 | `/api/v1/demo/profile?synthetic=true` | 200 | `830fe10c-db2b-4033-ac4b-9c43829c53c7` |
| 06:18:14.360 | POST `/api/v1/demo/recommendations` | 503 `database_unavailable` | `5bad9668-aefc-4734-ae97-0c310d605ad5` |
| 06:18:16.565 | `/roles` → `/api/v1/roles` | 503 `database_unavailable` | `ddbf0a16-53a2-4d85-b6af-7f4f65bb71bb` |
| 06:18:17.978 | `/occupations` | 200, 20 s network-idle wait timed out at 06:18:38.122 | `bom1::mcjzq-1798784297073-7aae42a53bea` |
| 06:18:48.648 | `/methodology` | 200, “How CareerLens works” rendered | `bom1::iad1::zlwvm-1798784327958-4b0bb0940e89` |
| 06:18:51.903 | `/api/v1/features` | 200, uploads, private essays and chat disabled | `b644efae-c24d-49dc-be49-b0dbfcdc4214` |
| 06:18:53.598 | `/demo/entry-sheet` → `/api/v1/demo/essays` | 200, fictional draft | `c1b85565-8e8e-422c-b2fd-55b7cfa6414a` |
| 06:18:55.777 | `/demo/skill-gap` → roles | 503 `database_unavailable` | `24344d9b-05b3-42ab-9637-e62801c9bfa1` |
| 06:18:58.383 | `/companies` → companies | 503 `database_unavailable` | `4af58c76-8a5f-4959-aba4-74f5054c79e2` |
| 06:19:00.474 | `/compare` → companies | 503 `database_unavailable` | `211922a7-5367-4396-ac08-087c04b1eb04` |
| 06:19:02.848 | `/copilot` → `/me` | 401 `authentication_required` | `77898595-40ca-482b-9238-dff0fa075fa2` |
| 06:19:05.012 | `/profile` → `/me` | 401, no private records | `f578535e-a1ba-4577-9091-971f9939b24b` |
| 06:19:07.608 | `/dashboard` → `/me` | 401, sign-in prompt | `0a0cbeba-83a5-4d3b-bbde-4ce8749fcaac` |
| 06:19:09.218 | `/sign-in` | 200, administrator only | `bom1::iad1::zlwvm-1798784348559-655481f83241` |
| 06:19:11.447 | API direct `/health/live` | 200 `alive` | `716f9d5a-69a4-40b2-8719-5ac006382c8c` |
| 06:19:12.488 | API direct `/health/ready` | 503, database false, cache true | `40f51a88-45ee-48a7-aaae-2bf35fd6716f` |
| 06:19:13.486 | API direct `/api/v1/roles?limit=1` | 503 `database_unavailable` | `65c1c2c5-762b-42ac-b817-cc5b1dc2f5c8` |
| 06:19:48.463 | Repeat home readiness | 503, same checks | `aff7af84-b35d-4847-b846-78091860701c` |
| 06:19:50.807 | Repeat demo ranking | 503 `database_unavailable` | `d1d8e9ab-856e-4a0c-b434-891ead324765` |
| 06:19:50.815 | Repeat demo dashboard | 503 `database_unavailable` | `5531ab68-6149-466e-8069-a8ad46a75783` |
| 06:19:53.153 | Repeat roles | 503 `database_unavailable` | `08bfa043-9a49-46dc-bcfb-e657a412c58f` |
| 06:19:54.326 | Repeat occupations | 200, network-idle timeout at 06:20:14.505 | `bom1::s9sbj-1798784393775-dbeb0536c540` |
| 06:20:46.998 | `/occupations-data/catalog.json` | 200 `text/html`, CareerLens HTML | `bom1::iad1::czhq6-1798784446294-c4690fddd34c` |
| 06:20:47.503 | `/occupations-data/ratings.csv` | 200 `text/html`, CareerLens HTML, dataset unavailable | `bom1::iad1::rxz8c-1798784446655-18d71d09ab97` |
| 06:22:59.765 | Repeat demo essays | 200 rubric object, “No analysis yet” and zero blockquotes | `bom1::iad1::g7vkp-1798784578813-693732caf5c5` |
| 06:23:00.329 | Repeat web readiness | 503, database false, cache true | `7031c4b6-75a2-418b-a9c6-f73da878ab6c` |
| 06:23:00.917 | Repeat roles | 503 `database_unavailable` | `4cf082fb-5d2d-4314-bdc9-5ed0dfdd22b8` |
| 06:23:01.220 | Repeat catalog | 200 HTML | `bom1::iad1::rxz8c-1798784580569-3f84d2086aba` |

### Causal assessment

1. **Persistent during the sample.** Vercel API production logs correlate the initial readiness, dashboard and role IDs with HTTP 503 and application durations 58.67, 172.75 and 10.52 ms. Direct readiness and roles took 38.00 and 9.36 ms inside FastAPI. The proxy reached the API. These responses did not exhaust its 15 s timeout. `main.py` maps SQLAlchemy errors to `database_unavailable` with the storage message. `student.py` and `catalog.py` query PostgreSQL directly. Neither reads Blob. The demo's parallel load in `workspace.tsx` fails even though the fictional profile works.
2. **Exact database cause unresolved.** The readiness adapter catches exceptions and returns false. Application logs contain response status and duration without SQLSTATE. No approved Neon console, database diagnostics or decrypted connection settings were used. Invalid connection options, credentials, TLS, wrong database, permissions and missing schema remain alternatives. An empty seed alone would not explain failed readiness. No evidence establishes failed Blob credentials, missing model or Vercel-wide outage.
3. **Static publication gap confirmed.** `backend/scripts/occupations.py` writes `backend/artifacts/occupations/public/`. `.gitignore` excludes artifacts. `compose.yaml:112` mounts this directory read-only at `/app/public/occupations-data`. Neither Next's build nor `frontend/vercel.json` publishes it. The local unmounted build and hosted paths return HTML consistent with `frontend/app/[...slug]/page.tsx`. `occupations/page.tsx` tries JSON parsing before CSV parsing. HTTP 200 alone is misleading. The browser wait timeout is separate from the successful HTML responses.
4. **Separate contract gaps.** `essays.py` returns one `assess()` feedback object. `workspace.tsx` uses `list(saved.feedback)`, discarding non-arrays. `access.py` supports administrator password login/change/logout and cookie sessions. The tracked Supabase patch, legacy identity names and earlier OIDC designs do not supply active student self-service. No protected data access was tested with real accounts.

## Local comparison and tests

`node scripts/audit-public.cjs | Tee-Object -FilePath "$env:TEMP/opencode/careerlens-jan01.txt"` used the existing production build on loopback 32817 with API port 8000 initially closed. At 06:19:14.482 readiness gave proxy 503 `api_unavailable` (`8f177637-b186-419d-8e74-4ba26bfce6db`). Demo dashboard at 06:19:15.605 and roles at 06:19:16.752 also returned proxy 503. Home, demo, roles, methodology and occupations documents were 200. Local occupations also timed out waiting for network idle. The script records responses, not assertions. Follow-up Playwright `page.evaluate` used same-origin `fetch` and inspected status, content type, JSON keys and presence of the HTML doctype. No API mocks.

A second local browser check used `node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 32817` from `frontend` pointed to a temporary loopback Uvicorn process (`python -m uvicorn careerlens.vercel_app:app --host 127.0.0.1 --port 32818` from `backend`, isolated environment, development defaults). At 06:22:15.445–15.606 the five documents returned 200 and both data paths returned HTML. At 06:22:16.712 readiness returned 503 with both checks false (`05f48f37-9fd0-4479-98d9-e9624247feed`). Demo profile and essays returned 200. Dashboard at 06:22:18.997, roles at 06:22:21.065 and companies at 06:22:23.226 returned SQL 503 (`c1228b47-82ce-4928-9799-fbd34933320b`, `9dc89ccf-274b-4b7d-92fa-01beeb325832`, `a5bbb025-e6c0-47e4-a9ee-7d42086ab4c6`). `/me` returned 401. Both diagnostic servers were stopped. This negative control does not identify the remote SQL exception.

**Docker recheck.** Initially the Linux engine pipe was absent. After the user's update, `docker info --format '{{.ServerVersion}} {{.OSType}}'` returned 29.9.3 Linux. `docker compose ps -a --format '{{.Service}} {{.State}} {{.Health}} {{.Ports}}'`, `docker ps`, scoped `docker inspect` and filtered `docker compose logs --tail 60 worker` / `docker compose logs --tail 30 postgres` showed PostgreSQL and Redis exited 0 around 2026-12-31 19:32:18 UTC, API/web exited and worker restarting with psycopg/SQLAlchemy host-resolution errors. No running local database, no local schema or vector verification. No container state changed. Isolate the restarting worker before starting existing data services to avoid automatic processing and retention cleanup.

| Command or check | Actual outcome |
|---|---|
| `npm run typecheck --prefix frontend` and `npm run lint --prefix frontend` | Both passed |
| From `backend`, `python -m uv run --offline --locked --no-sync python -m pytest tests/unit tests/architecture -q --tb=no` | Failed before tests. Windows uv attempted to replace the ignored Linux environment and stopped at `lib64` with access denied. Recovery below. |
| From `backend`, `$env:UV_PROJECT_ENVIRONMENT = "$env:TEMP/opencode/cl-phase1-venv"` then `python -m uv run --offline --locked python -m pytest tests/unit tests/architecture -q --tb=no` | 94 passed in 25.49 s, CPython 3.14.7, including dependency boundaries. No database integration. |
| In-memory `build_app(Settings(_env_file=None)).openapi()` compared with `json.loads(Path('../docs/openapi-v1.json').read_bytes())` using isolated Python | Equal, 55 development paths. Production registration differs. |
| `frontend/node_modules/.bin/openapi-typescript.cmd docs/openapi-v1.json -o "$env:TEMP/opencode/cl-phase1-types.d.ts"` | 7.10.1 regenerated declarations equal to `frontend/lib/api/schema.d.ts` after newline normalization |
| Vercel `list_teams`, `list_projects`, `get_project`, `get_deployment`, `filter_project_envs`, `list_deployment_events`, `get_runtime_errors`, `get_runtime_logs` | Read-only metadata and builds. Error summary initially empty. Production logs over 15/30 minutes showed handled 503s. One-hour query exceeded Hobby retention. Web deployment file tree returned 404. Scoped `vercel api /v9/projects/<project>?teamId=<scope> --method GET` and `/v13/deployments/<deployment>?teamId=<scope>` confirmed roots, regions and cron via filtered output. |

**Environment recovery.** The first uv invocation left `backend/.venv` partially removed. The remaining Linux config specified CPython 3.14.11 and uv 0.14.0. Rebuilt from `backend/uv.lock` under Ubuntu 24.04 using `uv venv --relocatable --python 3.14.11` and `uv sync --offline --frozen --python 3.14.11` in a separate cache after fetching the interpreter and pinned uv. The temporary WSL directory expired and the first unprivileged copy lacked write access. Recreated in the WSL user cache and used `wsl -d Ubuntu-24.04 -u root -- cp -a --update=none --no-preserve=ownership /home/kiit/.cache/cl-rebuild-0101/. backend/.venv/` to fill missing entries only. `cd backend` then `.venv/bin/python -B -m pytest tests/architecture tests/unit/test_health.py -q --tb=no` passed 13 checks in 28.96 s, overlapping the 94 above. This is a working WSL reconstruction, not a byte-identical restoration of the former container environment. Keep Windows uv pointed to a separate environment. Compose images use their own `/app/.venv`.

Not run in this audit: fresh `npm run build --prefix frontend`, full `npm run e2e --prefix frontend`, `make test`, `make smoke`, `uv run --locked pytest tests/integration`, migrations, seed, training, ingestion, evaluation, load, provider, private Blob and cron execution. Existing build used to preserve the baseline. Integration needs an isolated disposable PostgreSQL/pgvector and Redis. The prior 27-test browser report includes mocked auth and occupational records, so it cannot prove hosted success. CI commands are in `.github/workflows/ci.yml` and `Makefile`. No request to regenerate locked benchmarks or mutate services.

## Eight-module baseline

Paths below use `frontend/app/workspace.tsx`, `guided-demo.tsx`, the discovery views and `backend/src/careerlens/{adapters/inbound/api/v1,adapters/outbound,application/use_cases,domain}`. Unit evidence refers to `backend/tests/unit/test_*.py` from this run. No successful full database-backed local journey is claimed.

| Module and code | Local evidence | Hosted frontend | Actual hosted API and missing proof |
|---|---|---|---|
| Ranking — `ranking.py`, `recommendations.py`, `ranker.py`, `rank.py` | Ranking unit suite passed, roles SQL 503 | Demo and role search error | Ranking POST and roles 503. Catalog, ranked results, model and index unverified |
| Resume — `resume.py`, `workspace.py`, `extraction_job.py` | Resume unit suite passed, no upload | Profile shell only | `/me` 401, uploads disabled. No owner, object or extraction proof |
| Skill gaps — `domain/ranking.py`, ranking routes | Ranking logic tested, no DB gap | Demo role selector blocked | Roles 503 before gap request. No hosted gap evidence |
| Entry sheet — `essays.py`, `essay.py`, `essay_llm.py` | Essay tests passed, demo 200 | Fictional text, feedback missing | Rubric object 200, private essays disabled. Async analysis untested |
| Company review — `companies.py`, `company_analysis.py` | Analysis unit tests passed, companies SQL 503 | Discovery error | Companies 503. Insights and low-sample suppression unverified live |
| Comparison — `companies.py` and `CompareView` | No successful alignment test this run | Selection blocked | Companies 503 before comparison. Up to three IDs supported in code |
| Copilot — `copilot.py`, `retrieval.py`, `chat_llm.py` | Copilot unit tests passed | Guest shell | `/me` 401 expected, chat disabled. No answer, provider or citation smoke |
| Dashboard — `student.py`, `DashboardView` | Demo dashboard SQL 503 | Sign-in prompt | Private `/me` 401, synthetic dashboard 503. No authenticated state verified |

## Runtime, limits and costs

The connected team reports Hobby, Fluid Compute, standard memory, 300 s project default. API deployment reports `bom1` while the project default is `iad1`. Web is `iad1`. Confirm function execution locality against the database before changing regions. The first web readiness response followed the home document by about 10.5 s versus about 1 s on repeat. Runtime logs include package installation. This is compatible with startup overhead but is not a measured cold-start duration. API build logged **470.03 MB before dependency optimization**. Final uncompressed function sizes, peak memory and cold-start attribution were unavailable in the deployment output. Build cache sizes are not function sizes.

- [Function limits](https://vercel.com/docs/functions/limitations) and [Python](https://vercel.com/docs/functions/runtimes/python) checked Jan 1. Standard Python bundle 500 MB uncompressed, other standard functions 250 MB. Hobby 2 GB/1 vCPU, max 300 s. Default 4.5 MB body limit cannot cover 5 MB plus multipart overhead. The 20 MiB beta requires 4 GB on eligible plans. Keep uploads disabled pending approval and design review.
- [Cron limits](https://vercel.com/docs/cron-jobs/usage-and-pricing) allow Hobby once daily within the UTC hour. Both deployment metadata and `backend/vercel.json` show `0 0 * * *` for `/internal/worker-tick`. `composition.py` checks the bearer, attempts one extraction and one essay, sweeps and records heartbeat. No evidence of actual firing. It does not run every local `worker.py` handler. `queue.py` uses skip-locked claims, 30 s fenced leases, heartbeat, three attempts, exponential delay for temporary/timeouts and terminal failure. Daily cadence dominates retry delay and conflicts with the two-minute recent-heartbeat indicator. A function duration ceiling does not guarantee lease renewal or completed cleanup.
- [Function usage](https://vercel.com/docs/functions/usage-and-pricing) meters active CPU, memory and invocations. [Blob](https://vercel.com/docs/vercel-blob/usage-and-pricing) meters storage, operations and transfer with Hobby suspension risk. Neon compute/storage/connections, Upstash commands and provider tokens require separate owner checks. No actual invoice, remaining quotas, provider allowance or upgrade cost verified. No plan change proposed without a cost decision.

## Data, models and evidence gates

`backend/data/synthetic-v1/manifest.json` records seed 27041 and 1,170 fictional records across ten families, including 300 roles, 20 companies, 500 reviews and 100 profiles. `docs/data-card-synthetic-v1.md` describes internal synthetic licensing. `backend/ranking/ranker.json` is the validation artifact. `adapters/outbound/minilm.py` pins revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` for 384-dimensional MiniLM. Local SHA-256 of `backend/artifacts/minilm/model.onnx` (90,405,214 bytes) and `tokenizer.json` (466,247 bytes) matched both pins. The API build includes these, ranker and source. Runtime vector coverage and fallback mode are unverified.

Prior reported held-out results from `backend/evaluation/phase10-0836e264582e.json` and companion CSV, inspected without retraining or rescoring. Embedded and Streaming, 20 profiles × 30 roles = 600 judgments, 60 distinct roles.

| System | P@5 | R@10 | NDCG@10 | Coverage@10 |
|---|---:|---:|---:|---:|
| B0 TF-IDF | .940 | .857 | .930 | .867 |
| B1 semantic + skills | .960 | 1.000 | 1.000 | .950 |
| B3 hybrid | .960 | 1.000 | 1.000 | .933 |

Overlap drives labels and features. B3 ties B1 on NDCG and covers one fewer role. B2 deferred pending independent judgments. `docs/evaluation.md`, `docs/model-card-ranking-v1.md` and `docs/phase-reports/phase-07-validation.json` distinguish template-based synthetic evaluation from human review. Dictionary/structured extraction, baseline/mock/OpenAI essay review, TF-IDF/logistic sentiment and lexical/vector reciprocal-rank fusion with mock/OpenAI/disabled chat are implemented to differing degrees. Earlier 100/100 synthetic sentiment validation, 10/10 guide lookup and 25/25 essay spans are fixture checks. No independent bilingual benchmark, calibrated semantic support review or live provider demonstration established.

`docs/data-card-onet-31-1.md` and `backend/scripts/occupations.py` document [USDOL/ETA O*NET 31.1](https://www.onetcenter.org/database.html), CC BY 4.0, six pinned inputs, importance scale and suppression filtering. Local Python JSON count was 910 occupations. CSV reader counted 100,917 ratings excluding header. SHA-256 matched `backend/evaluation/occupations-31-1.json`. No source refresh. Related occupations are weak labels. These are US occupational ratings, never Japanese job openings or hiring outcomes.

| Pack §4 category | Max | Evidence gate at baseline |
|---|---:|---|
| Product | 15 | Partial implementation and unit evidence, incomplete workflow |
| Hosted reliability | 20 | Fails public core demo and artifact access |
| Recommendation research | 20 | Historical weak labels only, independent gate unmet |
| LLM/NLP/RAG | 20 | Fixture tests only, live and human evaluation gates unmet |
| Japan and provenance | 10 | US provenance documented, licensed Japan and JP/EN gates unverified |
| Engineering/security | 10 | Architecture and contract checks pass, real isolation, deployment, recovery and privacy gates unverified |
| Reviewability | 5 | Methodology accessible, current complete evaluation dashboard and release evidence missing |

No release score assigned. The pack's 78/100 editorial review and 95+ aspiration are separate. None of the six mandatory release gates has complete evidence. No software license selection or affiliation claim.

## Prioritized Phase 2 plan, pending instruction

1. **P0 database.** Confirm intended API revision and environment. Obtain owner-approved read-only Neon diagnostics for the request window or run via an approved operator. Check branch, compute status, pooled endpoint, TLS, driver-compatible URL options, role grants and redacted SQLSTATE. Start with `SELECT 1`, `SELECT version_num FROM alembic_version`, `SELECT extversion FROM pg_extension WHERE extname='vector'` and `SELECT to_regclass('provider_usage')`. Check active synthetic counts and vector versions only after connectivity succeeds. Do not paste secrets in chat. Do not change proxy settings without contrary evidence.
2. **P0 data.** Validate the existing pinned O*NET outputs and attribution in a clean, approved build pipeline. Stage public JSON/CSV outside function bundles. Require correct content type, parseability, counts, checksum, search and download. Check both missing-file behavior and catch-all handling.
3. **P0 safe recovery.** Reproduce on isolated local or approved preview data with worker stopped. Before any authorized schema change require backup, restore verification, compatible rollback pair and one controlled migration task. Seed/index only after confirming missing data and idempotency. No reset, automatic production migration, blind reseed or deployment. Recheck both readiness paths, demo metrics/rank, roles, comparisons and source-backed results in fresh browsers.
4. **P1 operations.** Inspect final package and region, plan limits, private Blob permissions, Redis TLS and authenticated cron history. Verify lease expiry, replay, bounded work and cleanup on approved fixtures. Decide cadence and upload design within approved budget. No paid upgrade or alternative worker without approval. Carry the essay shape mismatch and student identity gap to the guided workflow phase. Obtain separate provider authorization before inference.

## Acceptance and stop

| Phase 1 acceptance | Result | Evidence in this report |
|---|---|---|
| Revision, environment, topology and all modules | PASS | Revision, deployment and eight-module tables |
| Reproduce or retire prior public symptoms | PASS, failures reproduced | Timestamped browser table and repeat observations |
| Root cause or precise access blocker | PASS for audit, exact SQL cause blocked | Causal assessment, correlated API logs and missing DB diagnostics |
| Safe repair plan | PASS | Prioritized plan, no production or paid action |
| Preserve baselines and distinguish research gaps | PASS | Artifact checks, historical scores and gate table |

**Next phase is Phase 2 — Repair Vercel deployment, database/storage and real data availability. Stopped pending explicit instruction.**

## Follow-up requested separately — local PostgreSQL recovery, 2027-01-01

The earlier stopped-container observations describe the audit window. Docker logs showed a fast shutdown and exit 0. PostgreSQL had no automatic restart policy. The restarting worker could not resolve the stopped database service. The existing Compose containers and volume were reused without resetting, migrating or reseeding. No production changes.

From the repository root, the recovery commands were run in this order, with read-only SQL checks before resuming the worker.

```powershell
docker compose stop worker
docker compose start --wait postgres redis
docker compose exec -T redis redis-cli ping
docker compose start api
docker compose start --wait web
docker compose exec -T api alembic heads
docker compose start --wait worker
docker compose exec -T api alembic current
docker compose ps --format '{{.Service}} {{.State}} {{.Health}}'
```

PostgreSQL 16.10, pgvector 0.8.0, current and head `010_admin_auth`. SQL counted 300 roles, 300 non-null embeddings of 384 dimensions, 20 companies and 500 reviews. No queued/running jobs, pending object deletions or expired uploads, essays or chats before worker restart. Redis returned PONG. All five services healthy and worker heartbeat recent. Anonymous Chromium against the existing Compose web image received six recommendations with no fallback, 30 role cards, 910 occupations and 100,917 ratings. This verifies that local image and volume, without establishing image parity with Git HEAD.

At 06:34:54 UTC `http://localhost:3000/api/v1/health/ready` returned 200, both checks true (`c2e0ea81-0a2f-4fb7-adf0-337c0fac4f52`). At 06:35:04 UTC the public web readiness path still returned 503, database false and cache true (`d9df1114-21ab-46e6-822f-b2805db79f53`). Docker Desktop does not provide the hosted database. For subsequent local restarts with these containers intact, use `docker compose start --wait` after opening Docker Desktop.
