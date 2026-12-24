# Phase 2 verification — 2026-12-24

**Local acceptance: passed.** Prerequisite: [Phase 1 acceptance](phase-01.md). Scope: [schema, API, data and annotation contracts](../phase-02.md). No Phase 3 work.

## Evidence

| Check | Observed result |
|---|---|
| Empty database and upgrade | Disposable PostgreSQL 16/pgvector 0.8.0: `alembic upgrade 001_core`, insert synthetic user, `alembic upgrade head`; user retained at `002_runtime`. The integration fixture repeated the staged upgrade on a fresh database and reran head. Main Compose database started without tables and reached `002_runtime (head)`. |
| SQL and ownership | PostgreSQL English full-text match and cosine distance passed. A wrong dimension and incompatible version were rejected. Composite ownership FK rejected a mismatched claim. Owner, second user, guest and admin access checks passed. No SQLite. |
| Synthetic data | `python -m careerlens.corpus` verified frozen bytes and split checks. Negative controls covered duplicate IDs, changed time group, copied text, lineage and invalid license. Invalid documents produced quarantine rows. Compose `python -m careerlens.seed` inserted **920** sources, then **0**, then **0** after rebuild. Database counts: 300 roles, 20 companies, 500 reviews, 50 skills, 920 chunks and zero private profiles. Offline fixtures include 100 synthetic profiles, 50 examples and 100 questions. |
| Identity | Controlled HTTP transport with ephemeral RSA keys exercised discovery, S256, token exchange and JWKS. Wrong signature, issuer, audience, nonce, expiry, state, browser, callback replay, incorrect origin and missing CSRF rejected. Verified role source, cookie logout/revocation and explicit local opt-in. |
| Durable jobs | Tested rollback, concurrent claim exclusion, heartbeat, expired lease recovery, stale fence rejection, retry backoff, three-attempt failure, body conflict, replay and owner-scoped reads. `python scripts/smoke_job.py` against a temporary loopback API and normal Compose worker: two submissions produced one successful job in one attempt. SQL after logout: zero sessions; one each of login, enqueue and logout audit events. |
| Storage | Local object owner isolation, deletion and Redis version separation passed. Non-root API container wrote, read and removed a synthetic object on the private volume. |
| Backend | From `backend`: `python -m uv run --locked pytest -q --tb=short` with disposable PostgreSQL and Redis: **17 passed, 0 skipped**. One Starlette warning about future TestClient HTTPX support. `ruff check src tests`, `mypy src/careerlens` (35 files) and locked sync consistency passed. |
| Frontend and Docker | Generated `frontend/lib/api/schema.d.ts` from the live API. npm lint, typecheck and production build passed. `docker compose --env-file .env.example up -d --build`, `python scripts/smoke.py` and the web readiness proxy passed. Database and cache reported true. CI workflow YAML parsed. |

## Boundaries and residuals

The main stack remains running with one synthetic test account and its completed probe. Temporary identity, database and cache containers were stopped. The normal login endpoint returned 503 as configured without an issuer or local identity. Make was unavailable; the corresponding Compose commands ran directly. Hosted CI and Cognito were not run. No external corpus, real student data, hosted provider credentials, training, test performance assessment or deployment. The vector contract reserves a version; no model weights were downloaded. Synthetic labels are weak fixtures, independent human annotation is pending. Deletion is a contract only; only test jobs execute.
