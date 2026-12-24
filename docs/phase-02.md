# Phase 2: schema, identity, jobs and fixtures

## Data and ownership

`make migrate` runs Alembic in a one-shot container. Use PostgreSQL 16 with pgvector available and extension creation permission. Revisions are forward only. Back up existing databases and restore into a separate database if rollback is required. Do not discard volumes.

* [`001_core`](../backend/migrations/versions/001_core.py) creates users keyed by `(issuer, subject)`, one versioned profile per owner, uploads, claims, companies, roles, skills, aliases, role skills, reviews, insights, sources, quarantine, model versions, recommendations, saved roles, feedback, essays and feedback, chat sessions/messages and audit. Composite foreign keys prevent attaching another owner's upload to a claim, feedback to another owner's essay or messages to another owner's chat. Saved roles are unique per owner and role.
* [`002_runtime`](../backend/migrations/versions/002_runtime.py) adds sessions, login flows, jobs, public chunks and owner-linked citations. Each chunk references an exact source version and has half-open character offsets. Full text uses a stored English `tsvector` and GIN. HNSW uses cosine distance. The only reserved embedding contract is `sentence-transformers/all-MiniLM-L6-v2:cl-v1`, 384 dimensions. Both version and vector stay NULL until an approved artifact revision and preprocessing are pinned. Changing either contract requires a new migration and reindex. No model is loaded. Future retrieval must join active sources and recheck scope at citation time.
* SQLAlchemy Core repositories share a connection inside `Database()`; normal exit commits and exceptions roll back. Profile/claim and job queries filter by authenticated owner, including for administrators. Stored roles control admin access. No end-user database access or database row-level security is assumed.
* Local objects live on `private_objects` under owner UUID/object UUID; the application supplies the owner. Redis is optional, public-only, versioned and TTL-bound. Audit rows allow only predefined events, internal UUIDs and timestamps. No body, token or subject is copied into audit.
* `DeleteAccount` and `Deletions.request` reserve an owner-confirmed, idempotent deletion operation. A future handler must verify fresh confirmation, revoke sessions, purge owned objects and derived/private rows, and record a redacted completion only after verification. Backup expiry needs a separate policy. No deletion endpoint or handler runs in Phase 2.

## API

Prefix `/api/v1`; live schema at `/openapi.json` in development, generated types in `frontend/lib/api/schema.d.ts`. All protected routes use a server-managed opaque cookie. Mutations require exact `Origin: <APP_ORIGIN>` and `X-CSRF-Token` from `/me`. No browser bearer token. Errors use the existing request-ID envelope.

| Route | Contract |
|---|---|
| GET `/auth/login` | 303 to authorization endpoint with S256 PKCE, state and nonce. Disabled configuration returns 503. |
| GET `/auth/callback?code=…&state=…` | Atomically consume browser-bound five-minute flow, exchange code, validate discovery issuer, RS256 signature, audience, expiry, issued-at, subject, nonce and optional authorized party. Redirect to `/me`; invalid identity returns 401. |
| GET `/me` | Current internal `id`, `role`, `csrf`; 401 without active session. |
| POST `/auth/logout` | Revoke session, clear cookie, 204. Missing or mismatched CSRF/origin returns 403. |
| POST `/jobs/test` | `Idempotency-Key` and JSON `{"sequence":1}`. Returns 202 with owner-scoped job. Same key/body replays; changed canonical body returns 409. |
| GET `/jobs/{job_id}` | State, attempts and typed failure. Another owner's ID returns 404. |
| GET `/admin/corpus` | Admin source count only; students receive 403. |

`APP_ORIGIN` is the browser-facing API origin. Hosted configuration requires HTTPS, secure cookies and local identity disabled. Configure an approved HTTPS `OIDC_ISSUER`, `OIDC_CLIENT_ID` and optional server-only `OIDC_CLIENT_SECRET` when authorized. Sessions use a random token hashed in PostgreSQL, one-hour expiry, HttpOnly and SameSite=Lax; secure mode sets `Secure` and `__Host-`. Redact callback query strings in upstream proxy logs. Cognito provisioning is deferred.

The worker claims only `test` jobs via `FOR UPDATE SKIP LOCKED`. Queued → running → succeeded or failed. The worker commits a new fence and 30-second lease, heartbeats before the bounded SQL probe, then conditionally finishes with a live fence. Temporary errors requeue after 2 or 4 seconds. Expired leases are reclaimable; after three claims expiry is terminal. Permanent errors fail immediately. No model results or artifacts are produced.

## Reproducing checks

From `backend`, use `python -m uv run --locked pytest` with `DATABASE_URL` pointing to an **empty disposable PostgreSQL database ending in `_test`** and `REDIS_URL` pointing to disposable Redis. Tests insert records and claim jobs. Never share this database with a worker. The CI integration job supplies both. Without these services the integration checks skip. `python -m uv run --locked python -m careerlens.corpus` verifies frozen files byte for byte; `--write` creates only missing files.

After migrating and starting the normal Compose services, run this optional loopback-only probe from the repository root. It creates a synthetic local account and test job. Keep identity disabled on the main API.

```powershell
docker compose run -d --rm --name cl-test-login -p 127.0.0.1:18002:8000 -e APP_ORIGIN=http://127.0.0.1:18002 -e LOCAL_DEV_IDENTITY_ENABLED=true api
python scripts/smoke_job.py
docker stop cl-test-login
```

## Synthetic data and annotation

[`synthetic-v1`](../backend/data/synthetic-v1/manifest.json) uses seed 27041 and ten fictional family cohorts, one per synthetic year. Each family, both its companies, vocabulary, role templates, review groups, profiles, examples and questions stay together. Train: 2016–21 (702 IDs); validation: 2022–23 (234); test: 2024–25 (234). The generator checks distinct IDs, chronology by date, lineage, references, normalized text, role titles, skill sets and cross-partition token-set similarity (Jaccard ≥ 0.85 within kind). This intentionally tests unseen families and confounds time with family. The records are small and templated; no real-world representativeness is claimed.

`manifest.jsonl` records source URI, version, attribution, internal-only fixture license, synthetic flag, date, seed, group, lineage, split and SHA-256 of canonical JSON for the raw row and processed text. `manifest.json` locks file hashes. Preserve signed-off files; publish a new version for changes. Seed accepts exact allowlisted generated records, stores digest and reason for rejected inputs and preserves withdrawn status on replay. Only companies, roles, skills/aliases, reviews and guides enter the public database. Profiles, examples, questions and reserved labels remain offline. Serving rows span all partitions; training must explicitly select train IDs. Never fit preprocessing on the serving database.

**Independent annotation rubric.** Generated overlap grades, tone, spans and answer references are weak fixtures only. Freeze candidate IDs before review. Two reviewers independently see shuffled profile/role evidence without generated labels, scores or split names. Grade 0 for no relevant evidence or a documented hard conflict, 1 for partial evidence with important gaps, 2 for direct project evidence covering essential tasks. Mark insufficient information separately; missing evidence does not imply inability. Record exact supporting spans, missing requirements, confidence and rationale. For examples annotate literal half-open skill spans; for questions record a supporting source and excerpt or unanswerable; for reviews use positive, neutral, negative or mixed with textual justification. A third reviewer resolves disagreements and retains both original decisions. Version the adjudicated file separately, with anonymous reviewer IDs and rubric version. Reserve test judgments for final evaluation. No independent annotation, training or performance assessment has occurred.
