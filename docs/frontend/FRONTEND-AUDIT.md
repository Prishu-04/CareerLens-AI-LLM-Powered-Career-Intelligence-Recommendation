# CareerLens AI frontend audit

**Audit date:** 2026-12-31  
**Scope:** Existing repository, actual FastAPI OpenAPI contract, and the Phase-by-Phase Frontend Development Prompts. This document describes the checked-in implementation at audit time; it does not claim that every page or workflow is production-ready.

## Repository and tooling

- The repository is an existing full-stack application, not a blank scaffold. It contains a Next.js 16.5.3 / React 19.3.1 TypeScript frontend, a FastAPI backend, PostgreSQL/pgvector, Redis, Docker Compose, migrations, tests, CI configuration, an O*NET 31.1 occupational catalog, and synthetic career data.
- Frontend package manager is npm; `frontend/package-lock.json` is present. Python dependencies are pinned in `backend/pyproject.toml` and `backend/uv.lock`. Runtime pins are in `.nvmrc` and `.python-version`.
- The current frontend is compact: `frontend/app/workspace.tsx` owns most route-specific UI and client orchestration; `site-header.tsx`, `tech-directory-view.tsx`, `occupations/page.tsx`, and `globals.css` provide shared pieces and public data browsing.
- API declarations in `frontend/lib/api/schema.d.ts` are generated from `docs/openapi-v1.json`; the client in `frontend/lib/api/client.ts` centralizes same-origin JSON/multipart requests, cookies, request IDs, CSRF and idempotency headers, API errors, and job polling.
- The Next.js version has repository-specific agent instructions in `frontend/AGENTS.md`. Before changing frontend code, read the matching installed guides under `frontend/node_modules/next/dist/docs/`.
- A previous local run (recorded in the current session history) passed frontend typecheck/build, backend Ruff/mypy, backend tests, and the admin login/dashboard/settings/logout browser smoke flow. The test run reported 97 passed and 33 skipped in the full backend suite; the dedicated passkey integration test passed against a temporary database. These are prior results, not a fresh run for this audit.

## Existing functionality and gaps

| Area | Existing evidence | Audit status / gap |
|---|---|---|
| Public home | `frontend/app/workspace.tsx` renders product explanation, live API readiness state, real O*NET preview data, and links to occupations, demo, sign-in and methodology. | Implemented. It presents a useful distinction between real O*NET records and generated synthetic examples. |
| Occupations and data science | `frontend/app/occupations/page.tsx`, `frontend/app/tech-directory-view.tsx`, `frontend/public/occupations-data/` and backend ranking/company modules provide source-backed browsing and existing analytical functionality. | Preserve. These are existing product/data-science capabilities and must not be replaced with mock UI or client-side ranking logic. |
| Design system and shell | Global CSS defines light semantic variables, responsive layouts, focus styling, tables, notices, and reusable card/button patterns. `site-header.tsx` includes responsive navigation. | Partial. There is no dark theme or theme switcher, no collapsible desktop sidebar, and little component decomposition. Several CSS colors are literal rather than semantic tokens. |
| Guided demo | `/demo`, `/demo/skill-gap`, `/demo/entry-sheet`, and `/demo/chat` call synthetic-only backend operations and display synthetic labels. | Partial. The current demo is a set of pages and examples, not the requested guided six-stage journey with progress, previous/next/skip/restart/exit, and completion summary. |
| Sign-in and account | `/sign-in` uses `POST /api/v1/auth/login`; the backend has durable admin credentials, lockout behavior, HTTP-only session cookies, logout, and passkey-gated password changes. | Implemented for the current single administrator contract. Student identity/OIDC is not exposed by the current API. Do not add an OIDC flow without a backend contract. |
| Dashboard/profile/resume | `/dashboard` reads `/dashboard` and `/profile`; `/profile` reads and edits profile preferences, uploads files, polls jobs, and reviews/decides extraction claims. | Implemented against current API, with UI improvements and coverage still needed. Upload size/type checks should be client-side for usability as well as backend-enforced. No dashboard history/activity endpoint beyond returned dashboard data exists. |
| Role discovery and recommendations | Backend exposes `GET /roles`, `GET /roles/{role_id}`, `POST /recommendations`, `GET /roles/{role_id}/skill-gap`, and save/unsave routes. Recommendation response carries rank, relevance, components, explanation, gap and model/profile versions. | Partial. Role list UI currently loads `frontend/public/tech-directory.json`, not the API role catalog. Recommendation and details use the backend. Client score rendering currently converts the score into a percent-like bar/text; review this against the exact backend score semantics before changing it. |
| Skill gap | Authenticated and demo requests use `/skill-gap` or `/demo/skill-gap`; response distinguishes matched, not-evidenced, self-reported-only and self-reported-missing. | Implemented. Current screen does not show all requirement-level required/preferred distinctions or per-requirement evidence links. |
| Company intelligence/comparison | Backend exposes company catalog/detail/insights and comparison; response includes review count, distribution, time bounds, themes, sample warning, provenance and synthetic flag. | Partial. Company discovery currently reads a bundled technology directory. Detail/compare screens call API but should consistently surface source scope, sample windows, and non-synthetic states without assuming every record is synthetic. |
| Entry Sheet | Backend exposes private essay CRUD/analyze and a synthetic example route. UI supports draft creation/update, analysis mode/consent, feedback and citations/evidence. | Implemented for current contract; verify error/timeout, stale-version and citation display behavior. A demo route is clearly marked synthetic. |
| Copilot | Backend exposes private chat sessions/messages, stateless synthetic demo chat, answer/abstention/unavailable status and validated citations. | Partial. The UI supports questions and renders citation cards but has limited history/session selection and no explicit retry/cancel control. Verify session reset and source inspection behavior. |
| Settings/privacy/methodology | Settings fetches `/features`; password change and sign-out use current admin API. Privacy and methodology are static pages. | Partial. There is no export API in the actual OpenAPI contract. Account erasure is available through `DELETE /me` and deletion receipts, but the UI needs confirmation/status handling. Static policy text must continue to match actual retention and provider settings. Consent preferences are not exposed as a general settings API. |
| Admin | Actual protected endpoints include metrics, corpus status/events/import/reindex/withdrawal, models, jobs, company refresh, and review withdrawal. Admin UI calls these routes. | Implemented in current single-admin model. Backend authorization is authoritative. Ensure consequential controls require explicit confirmation and show job result/status. |
| Tests and CI | Frontend has Playwright E2E tests and lint/typecheck/build scripts; backend has pytest, Ruff and mypy. `.github/workflows/` contains CI. | Present. Expand tests for missing guided demo, theme behavior, responsive widths, security and integration journeys. |

## Architecture and security boundaries

- Next.js is a presentation client. It calls the same-origin `/api/v1/*` proxy in `frontend/app/api/v1/[...path]/route.ts`; the proxy forwards the HTTP-only session cookie and allowlists methods/routes. The browser API helper sets request IDs and CSRF/idempotency headers where supplied.
- FastAPI owns authentication, authorization, validation, persistence, job state, ranking, extraction, company analysis, and LLM orchestration. The frontend must not calculate rankings, call an LLM provider, or trust route hiding as authorization.
- Session context is loaded from `GET /api/v1/me`; mutations use the returned CSRF token. The current flow is an admin password session, not OIDC. No access token is stored in localStorage by the current API client.
- Secrets belong in server environment configuration. Never add `ADMIN_PASSKEY`, `OPENAI_API_KEY`, database credentials, or session secrets to tracked source or browser code. The OpenAI credential previously exposed in chat must be revoked by its owner before reuse.
- The frontend uses bundled O*NET and tech-directory files for public browse views; these are not authenticated API data. Keep their provenance and limits visible.

## Actual API surface

The following paths were read from the running local API's `/openapi.json` during this audit. All versioned paths are under `/api/v1`.

| API paths | Relevant contract / frontend use |
|---|---|
| `GET /health/live`, `GET /health/ready` | Liveness and readiness; readiness reports database/cache checks. |
| `POST /auth/login`, `POST /auth/password`, `POST /auth/logout`, `GET /me`, `DELETE /me`, `GET /features` | Admin login/session, passkey-protected password update, logout, session/CSRF identity, account erasure, runtime feature availability. No OIDC callback endpoints. |
| `GET/PUT/DELETE /profile`, `PUT /profile/claims` | Profile preferences, versioned profile update, clear, and claim decisions. |
| `POST /uploads`, `GET/DELETE /uploads/{uid}`, `GET /uploads/{uid}/claims`, `POST /uploads/{uid}/extract`, `GET /jobs/{job_id}` | Private upload, owner-scoped status/claims/extraction and job polling. |
| `GET /roles`, `GET /roles/{role_id}`, `GET /roles/{role_id}/skill-gap`, `POST /recommendations`, `GET /recommendations/{key}`, `PUT/DELETE /saved-roles/{role_id}`, `POST /feedback`, `GET /dashboard`, `GET /skill-gap` | Catalog, role detail, backend ranking/gap, saved ranking, save state, voluntary feedback and dashboard. |
| `GET /companies`, `GET /companies/{company_id}`, `GET /companies/{company_id}/insights`, `POST /companies/compare`, `GET /compare`, `GET /insights` | Public company data, evidence-backed review insight and comparisons. |
| `GET/POST /essays`, `GET/PUT/DELETE /essays/{essay_id}`, `POST /essays/{essay_id}/analyze`, `POST /analyze` | Essay drafts and analysis. The exact request/response types are in generated OpenAPI declarations. |
| `GET/POST /chat/sessions`, `GET/DELETE /chat/sessions/{session_id}`, `GET/POST /chat/sessions/{session_id}/messages`, `POST /messages`, `POST /demo/chat` | Private sessions and grounded turns, plus synthetic-only demo chat. |
| `GET /demo/dashboard`, `GET /demo/profile`, `GET /demo/essays`, `POST /demo/recommendations`, `GET /demo/skill-gap` | Synthetic, guest-safe demo data and operations. |
| `GET /admin/corpus`, `GET /admin/corpus/events`, `POST /admin/corpus/import`, `POST /admin/corpus/reindex`, `POST /admin/corpus/{source_id}/withdraw`, `GET /admin/jobs`, `GET /admin/metrics`, `GET /admin/models`, `POST /admin/companies/{company_id}/refresh`, `POST /admin/reviews/{review_id}/withdraw` | Protected administrative operations. |

Transport schemas and status codes are defined by FastAPI/OpenAPI, not inferred from the illustrative examples in `SPECIFICATION.md`. In particular, the actual API has no general data-export endpoint and does not advertise student OIDC routes.

## Risks, blockers and unknowns

1. **Student account mismatch:** frontend prompts describe student identity/OIDC, but actual API login is administrator username/password only. Student-only pages cannot be assumed to have an authenticatable student principal. Backend auth must change before claiming student account support.
2. **Role catalog mismatch:** `/roles` UI uses a bundled directory, while role detail and recommendations use API roles. IDs and provenance may not line up; the UI needs a deliberate, verified catalog source.
3. **Theme gap:** no dark theme or persisted theme preference exists.
4. **Demo gap:** no guided stage controller/progress actions yet.
5. **Settings capability gap:** no export or general consent-preference endpoint. Erasure exists; UI should reflect asynchronous deletion receipts rather than promise immediate deletion.
6. **Hosted readiness:** prior live deployment check returned API readiness 503 with `database: false`; hosted flow remains unverified until backend database configuration and current deployments are fixed. The existing deployment plan has Vercel Hobby limitations. Do not deploy or change hosted settings as part of frontend work without authorization.
7. **Data-science preservation:** static public O*NET data and backend ranking/analysis workflows are existing functionality. Replacing them with fabricated UI data or simplifying them away would regress the project.
8. **Privacy wording:** verify actual runtime retention/provider configuration before making guarantees; docs in the repo may describe configured defaults but are not proof that hosted storage and purge jobs are operational.

## Commands and probes

| Command/probe | Result |
|---|---|
| `git status --short --branch` | `main...origin/main` at audit start; no pre-existing uncommitted changes were reported. |
| `Get-ChildItem -Force`, `Get-ChildItem docs -Recurse -File` | Confirmed full-stack repo and existing architecture, phase reports, data cards, evaluations, ADRs, and OpenAPI artifact. |
| `Get-Content frontend/package.json`, `Get-Content backend/pyproject.toml` | Confirmed npm/Next scripts and pinned Python package configuration. |
| `Invoke-RestMethod http://localhost:8000/openapi.json` | Succeeded; listed actual route paths recorded above. |
| File reads of `SPECIFICATION.md`, `frontend/app/workspace.tsx`, `frontend/app/site-header.tsx`, `frontend/lib/api/client.ts`, `frontend/lib/api/schema.d.ts`, `frontend/AGENTS.md`, and prior phase reports | Succeeded; actual implementation, generated types and local Next.js instructions inspected. |
| Prior-session `npm run typecheck`, `npm run lint`, Docker web build, backend pytest and Playwright smoke checks | Historical evidence summarized above; not rerun as part of this audit. |

## Phase 0 acceptance checklist

- [x] Read `SPECIFICATION.md` completely and inspect the actual repository and prompt pack.
- [x] Record existing versus missing frontend functionality.
- [x] Record current frontend/backend architecture and auth/security boundary.
- [x] Inventory actual OpenAPI paths and relevant contract families.
- [x] Record reusable components, tests/tooling, real command results, risks, blockers and unknowns.
- [x] Map all frontend phases/features to real API support or explicit blockers in the implementation plan.
- [x] Record material architectural/design decisions and unresolved issues in the ADR.
- [x] Keep this phase limited to planning documents; no runtime code or dependency changes.
- [ ] Hosted deployment is not ready/verified; this is recorded as a blocker and is outside this frontend phase sequence.
