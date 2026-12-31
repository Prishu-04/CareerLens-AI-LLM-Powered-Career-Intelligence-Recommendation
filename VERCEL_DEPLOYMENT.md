# Vercel deployment guide

This guide deploys the existing Next.js frontend and FastAPI backend as separate Vercel projects. PostgreSQL, Redis, and private file storage remain managed services. It does not create cloud resources or run migrations for you.

## Readiness

The repository now has Vercel project configuration and serverless adapters. A hosted release is **not verified yet**. The following production requirements need account setup and a deployment check:

- Vercel Pro or Enterprise for the worker’s once-per-minute schedule. Vercel Hobby permits one run per day, which is too slow for the existing asynchronous résumé and essay jobs.
- The backend and frontend projects need Vercel’s 20 MiB request body beta enabled and 4 GB function memory. The current 5 MB résumé upload plus multipart framing exceeds the default 4.5 MB limit. Vercel documents these settings under [Function limits](https://vercel.com/docs/functions/limitations).
- The Vercel backend build downloads the hash-pinned MiniLM ONNX and tokenizer files from their fixed Hugging Face revision, verifies both SHA-256 values, and includes them plus `ranking/ranker.json` in the Python Function package. The standard Python Function bundle limit is 500 MB uncompressed; confirm the built package stays below it.
- The full package, upload flow, cron execution, external providers, OAuth redirects, and deletion/retention behavior still need a deployed smoke check with real project credentials.

## Services and cost checks

Use a separate Vercel project for each folder. Create services in your own accounts and review current limits and pricing before provisioning:

| Service | Required capability | Official information |
|---|---|---|
| Vercel | Python 3.14 Functions, scheduled functions, private Blob | [Python runtime](https://vercel.com/docs/functions/runtimes/python), [Cron pricing and limits](https://vercel.com/docs/cron-jobs/usage-and-pricing), [Blob pricing and limits](https://vercel.com/docs/vercel-blob/limits-and-pricing) |
| Neon | PostgreSQL with `pgvector`; pooled hostname for serverless connections | [Connection pooling](https://neon.tech/docs/connect/connection-pooling), [pgvector](https://neon.tech/docs/extensions/pgvector) |
| Upstash | Redis TLS/TCP endpoint usable by `redis-py` | [Redis pricing](https://upstash.com/pricing/redis), [Redis connection details](https://upstash.com/docs/redis/howto/connectwithredispysdk) |
| Supabase Auth | Existing OIDC OAuth Server and confidential client | [OAuth Server](https://supabase.com/docs/guides/auth/oauth-server) |
| OpenAI | Optional, consent-gated chat and essay analysis | [API pricing](https://openai.com/api/pricing/) |

The `vercel-blob` Python SDK is pinned in `backend/pyproject.toml` and `backend/uv.lock`. The Blob store’s usage is billed by Vercel; adding the SDK does not create a store. Connect a **private** Blob store to the backend project so Vercel can provide its scoped credentials. Do not use public Blob access for résumés or essays.

## 1. Prepare Neon and Upstash

1. Create a Neon PostgreSQL 16 project and copy its pooled connection string. Use the hostname containing `-pooler`; preserve URL escaping in the password. The migrations create `vector` and CareerLens tables.
2. Create an Upstash Redis database with TLS enabled. Copy the Redis protocol URL (`rediss://...`) for `REDIS_URL`; this project uses `redis-py`, not the Upstash REST URL.
3. Keep both credentials private. Do not use production personal data during the initial deployment.

## 2. Create the backend Vercel project

1. Import the repository and set the project root directory to `backend/`.
2. Use the Python runtime selected by `backend/pyproject.toml` (`>=3.14,<3.15`). Leave the install/build command at Vercel’s automatic Python detection.
3. Connect a private Vercel Blob store to this project.
4. Add the backend values from [`docs/vercel.env.example`](docs/vercel.env.example) to the backend project. Set `APP_ORIGIN` to the final frontend HTTPS origin. Use a freshly generated random `SESSION_SECRET` and `CRON_SECRET`, each at least 32 characters. Vercel injects `VERCEL=1`; do not override it.
5. Start with `CHAT_PROVIDER=disabled`, zero LLM budgets, and blank provider keys. Enable a provider only after reviewing its data handling, consent, and current pricing.
6. Set the project’s function region close to Neon. Enable the 20 MiB request-body beta and 4 GB function memory as required above.
7. Deploy once to create a preview, then record its URL. Do not point the frontend at a preview backend that uses production data.

The backend configuration is in [`backend/vercel.json`](backend/vercel.json), with `careerlens.vercel_app:app` selected in `backend/pyproject.toml`. Its build command downloads only the pinned model revision and verifies the existing hashes before packaging. The FastAPI function handles `/api/v1/*`, readiness, and the private worker tick directly. The cron endpoint checks `CRON_SECRET` with a constant-time comparison. The tick uses the existing database job leases and processes pending extraction and essay work, then runs retention cleanup.

## 3. Create the frontend Vercel project

1. Import the same repository as a second project and set its root directory to `frontend/`.
2. Let Vercel detect Next.js. Add `CAREERLENS_API_INTERNAL_URL` with the backend project’s HTTPS origin, plus `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from the template.
3. Set up the Vercel upload body beta and function memory for this project too. The frontend API proxy receives the multipart résumé before forwarding it.
4. Deploy and assign the final frontend domain. Then update backend `APP_ORIGIN` to this exact origin and redeploy the backend.

The browser only talks to the frontend’s same-origin proxy. Keep the backend URL in the non-public `CAREERLENS_API_INTERNAL_URL` variable; do not prefix it with `NEXT_PUBLIC_`.

## 4. Configure hosted sign-in

Use the existing Supabase project and a separate confidential OAuth client for this deployment. Set its exact callback URI to:

```text
https://YOUR-FRONTEND-DOMAIN/api/v1/auth/callback
```

Set the Supabase Site URL to the frontend origin and allow the hosted consent callback at `/oauth/consent**`. Set backend `OIDC_ISSUER`, `OIDC_CLIENT_ID`, and `OIDC_CLIENT_SECRET`; set frontend `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`. Keep the OAuth client secret only in the backend project. Provider-specific Google, Microsoft, and GitHub credentials remain configured in Supabase.

## 5. Initialize the database and model data

Run migrations from a trusted workstation with the Neon URL assigned only to the current shell. In PowerShell:

```powershell
$env:DATABASE_URL = "YOUR_NEON_POOLED_CONNECTION_STRING"
Set-Location backend
python -m uv run --locked alembic upgrade head
```

Seed the synthetic catalog if this is a new database:

```powershell
python -m uv run --locked python -m careerlens.seed
```

Generate/retrieve the approved hash-pinned ranking files using the existing training workflow. The Vercel build independently fetches and verifies its runtime copy. Then index the roles into Neon:

```powershell
python -m uv run --locked python -m careerlens.train --fetch
python -m uv run --locked python -m careerlens.index_roles
```

Run ingestion only if the corpus needs to be published or rebuilt. Do not run schema migrations from the Vercel build command: preview deployments and parallel builds must not mutate a production database.

## 6. Verify before launch

1. Confirm `https://YOUR-BACKEND-DOMAIN/health/ready` reports database and cache readiness.
2. Confirm `https://YOUR-FRONTEND-DOMAIN/api/v1/health/ready` reaches the same backend.
3. Check Vercel Cron logs for `/internal/worker-tick`; an unauthorized manual request should return 401, while the scheduled request should return a JSON worker result.
4. Exercise guest routes, sign-in, role recommendations, résumé upload and deletion, essay job flow, chat with providers disabled, and account deletion with synthetic data.
5. Confirm Blob objects are private, owner-scoped, and deleted by retention/account deletion. Confirm no résumé or essay is written to a local path.
6. Review Vercel function package size, duration, memory use, Neon connection counts, Upstash usage, Blob usage, and current plan billing.

Do not describe the release as hosted or production-ready until these checks pass. The existing local tests do not verify Vercel credentials, managed services, scheduled execution, or deployed request-size settings.

## Architecture and limits

```mermaid
flowchart LR
  Browser --> Frontend[Next.js on Vercel]
  Frontend -->|Restricted same-origin proxy| API[FastAPI Python Function]
  API --> Neon[(Neon PostgreSQL + pgvector)]
  API --> Upstash[(Upstash Redis)]
  API --> Blob[(Private Vercel Blob)]
  Cron[Vercel Cron, each minute] -->|CRON_SECRET| API
  API --> Model[Hash-pinned MiniLM and ranker]
  API -. optional consent-gated calls .-> OpenAI
```

The API uses a one-connection SQLAlchemy pool per warm Vercel instance to limit connection pressure. Neon’s pooled endpoint is still required. Job state remains in PostgreSQL; Vercel Cron replaces the long-running polling process. Each tick is bounded by Vercel Function duration. If the queue or model/provider workload regularly exceeds the available function duration, a separate managed worker platform will be needed to preserve throughput.

The existing Docker Compose and Terraform staging setup remains for local and historical staging work. Do not run Terraform for this Vercel deployment.
