# Phase 8 — Versioned API and student workspace

The canonical development contract is generated from FastAPI. `make api-types` exports [`openapi-v1.json`](openapi-v1.json) and regenerates [`schema.d.ts`](../frontend/lib/api/schema.d.ts). Check both for drift. The [web proxy](../frontend/app/api/v1/%5B...path%5D/route.ts) allows selected methods and paths. Direct API routes and browser routes differ. Use `GET /api/v1/features` before offering environment-dependent actions. Production disables interactive API documentation and the schema endpoint. `GET /api/health/ready` on web forwards to `GET /health/ready` on the private API.

## Local checks

From PowerShell at the repository root:

```powershell
# First configure the isolated test services linked below.
Set-Location backend
python -m uv run --locked pytest -q
python -m uv run --locked ruff check src tests scripts
python -m uv run --locked mypy src/careerlens
Set-Location ..
npm run lint --prefix frontend
npm run typecheck --prefix frontend
npm run build --prefix frontend
make api-types
```

Use the [isolated test recipe](phase-reports/phase-13.md#isolated-tests) to supply `DATABASE_URL` and `REDIS_URL` for pytest. Development Compose does not publish those ports. Never point the suite at a shared database.

## Authentication and request envelope

`GET /api/v1/auth/login` redirects to the configured OIDC authorization endpoint with state, nonce and S256 PKCE. `GET /api/v1/auth/callback?code=...&state=...` consumes a one-use flow cookie, validates the token and nonce, revokes any prior session and sets an HttpOnly session cookie. `GET /api/v1/me` returns `{id, role, csrf}`. `POST /api/v1/auth/logout` requires matching `Origin` and `X-CSRF-Token`, then revokes the session. Local identity is opt-in for loopback development and tests. The integration suite exercises the OIDC endpoints using a controlled issuer and signed fixture tokens.

Every mutating authenticated request requires the session cookie, exact configured `Origin`, and `X-CSRF-Token` copied from `/me`. Idempotent writes accept `Idempotency-Key`. Private entities are owner-scoped; an admin receives 404 for another student's private resource. Public company and role reads accept guests. No caller-supplied owner ID is an authorization input.

Errors have `{code,message,request_id,details}`. Validation is 422; absent or expired identity is 401; CSRF/role refusal is 403; absent or cross-owner private IDs are 404; stale versions and idempotency conflicts are 409; size limits are 413; request or provider budgets are 429/503. Responses set `X-Request-ID`; a valid caller-provided ID is propagated. Error messages and details do not contain SQL, provider bodies, private text or credentials.

Pagination is deterministic `offset` plus `limit`, default 0/20, max 50. Supported collections include role/company catalog, company review details, profile claims, essay lists, chat sessions/messages and admin audit/job lists. Invalid or excessive values return 422. Individual resource lookups and jobs are not paginated.

## Workspace semantics

- `GET /dashboard` derives profile readiness, confirmed/reported skills, saved/dismissed role counts, consented feedback count and current-version recommendations from persisted rows in one repeatable-read transaction. Result links reference `GET /recommendations/{id}` and become unavailable when profile version or source changes. `GET /demo/dashboard` gives catalog counts from approved active synthetic public records with `synthetic: true`.
- `PUT /saved-roles/{role_id}` is an idempotent upsert. Its default saves; `{"state":"dismissed","consent":true}` records an explicit dismissal and excludes that role from later rankings. `DELETE` is idempotent. Optional `recommendation_id` must be a current owned ranking result.
- `POST /feedback` requires `consent:true`, rating 1–5, optional comment up to 500 characters and an idempotency key. Stored ratings are version-linked. They do not enter model training automatically.
- `DELETE /me?confirm=delete-account` revokes access and deletes private DB rows in one transaction, writes one actor-free deletion audit row, and queues failed private-object removal. HTTP 200 means object purge finished; HTTP 202 includes a one-time receipt token. Poll `GET /deletions/{id}` with `X-Deletion-Token`. Normal upload retention defaults to seven days; essay/chat history defaults to 30 days. The worker sweeps expiry and object tombstones. Database backups expire under operator retention; API deletion cannot synchronously remove historical backup copies.
- `GET /features` gives typed feature states. Hosted uploads/essay writes are disabled by the existing production route policy. Synthetic import/reindex is blocked in production; approved admin withdrawal remains available. The public demo remains synthetic-only.
- `GET /admin/models` reports sanitized artifact/worker/provider availability, not model quality. `GET /admin/metrics` reports process counters, job states and usage counters. `GET /admin/jobs` omits job payloads and student content. `GET /admin/corpus` returns paginated public source metadata only.

## Approved alternatives and boundaries

The development API exposes `POST /uploads/{id}/extract` and `/profile/claims`; browser extraction currently returns 403. The client sends `consent:false` to protect the server's external-provider consent gate while dictionary mode requires `true`. The checkbox describes local processing only. Do not claim this workflow works until the interface separates local acknowledgment from provider consent and a browser regression test confirms evidence extraction and claim review.

The README describes `/recommendations`, `/skill-gap`, company catalog/insights, essays and copilot; all are implemented. `POST /companies/compare` is the documented body-based comparison; `GET /compare` remains a query-based compatible route. `GET /companies/{id}/insights` and `/insights?company_id=...` reuse the company insight response. `POST /messages?session_id=...` aliases the documented session-specific message route. `GET /demo/dashboard` is the explicit synthetic alternative to student activity metrics for guests.

Real resume upload and private essay routes remain disabled in production pending the privacy verification described in their phase reports. Their routes do not return fake success. OpenAI integrations require explicit consent, configured credentials and reserved per-user/global daily budget. Admin import/reindex is local synthetic-only; no arbitrary URL import or private corpus browsing is exposed.
