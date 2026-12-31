# CareerLens AI frontend implementation plan

**Basis:** `SPECIFICATION.md`, the user-provided `CAREERLENS_AI_PHASE_BY_PHASE_PROMPTS (1).md`, the current source tree, generated OpenAPI types, and the running local API's OpenAPI document. Backend/API changes are out of scope unless separately required and authorized. Existing data science and source-backed public occupational browsing must remain intact.

## Phase sequence and acceptance gates

Each phase is followed by a verification pass against its listed criteria before the next phase begins. Existing work is retained and improved where needed; it is not recreated merely to match the prompt's suggested order.

| Prompt phase | Scope and dependencies | Existing state | Acceptance criteria / verification evidence |
|---|---|---|---|
| 0 | Repository audit, API inventory, decisions and this plan. | Completed in this audit. | All three `docs/frontend/` deliverables exist; API facts match OpenAPI; no runtime code changed. |
| 1 | Design tokens, light/dark theme, application shell, responsive/accessible shared components. Depends on the actual Next.js 16 installed docs. | Partial: light CSS system, header and shared primitives exist; no dark theme or full sidebar. | Theme switches and persists across routes; mobile/desktop navigation and visible keyboard focus work; existing routes and occupation/data-science screens remain usable; lint/typecheck/build plus targeted browser checks. |
| 2 | Public landing and deterministic six-stage synthetic demo. | Landing exists; several synthetic demo endpoints/pages exist; guided journey controls are missing. | Six stages and previous/next/skip/restart/exit/progress/final summary work; synthetic labels are clear; no synthetic private writes; all CTAs resolve. |
| 3 | Dashboard/profile/resume experience. | API-backed dashboard, preferences, uploads, extraction jobs and claim decisions exist. | Field validation, file type/size UX validation, ownership-aware async result handling, evidence excerpts and error/retry states; no fabricated user values; route/browser checks and relevant backend contract tests where needed. |
| 4 | Role search/details/recommendations/saved roles. | Recommendation/detail/save API flows exist; role discovery currently uses a separate bundled directory. | Role list IDs map to actual API details; filters/pagination follow the API; ranking order/explanations unchanged; relevance never presented as hiring probability; save/unsave and empty/error/auth states verified. |
| 5 | Skill gap, company intelligence and comparison. | Skill-gap and insights/comparison calls exist; catalog UI uses bundled directory. | All data is API-backed for analysis screens, source/sample/time context stays visible, unknown is not zero, low-sample warning remains, comparison caps at three, accessible text equivalent exists. |
| 6 | Entry Sheet Analyzer and grounded Copilot. | Essay CRUD/analyze and chat API integrations exist; citation cards and abstention states exist. | Actual rubric/source excerpts and validated citations render; history/reset behavior follows API; provider/unavailable/abstention states are honest; no browser LLM call or private provider key. |
| 7 | Authentication, settings, privacy, methodology and admin. | Admin password/session and protected admin operations exist; static privacy/methodology; settings supports password/session. | Preserve the actual admin auth contract. Do not invent OIDC/student login, export, consent, or other routes. Existing deletion receipt is represented only after server confirmation. Admin actions are confirmed, API-authorized and show queued/result status. Static claims match implementation. |
| 8 | Integration, responsive, accessibility, reliability, test and documentation pass. | Existing E2E and docs exist; coverage is incomplete. | Validate journeys supported by current API, 390/768/1440 widths, keyboard/focus/contrast/reduced motion, errors and private-data boundaries; run lint/typecheck/unit/integration/build/E2E available locally; document skips and hosted blockers. Do not deploy or provision resources. |

## Feature-to-contract map

| Frontend feature | Actual API contract | Status / constraint |
|---|---|---|
| Public home and real occupational data | Static versioned O*NET files and `GET /health/ready` | Existing. Keep provenance and data version visible. |
| Synthetic guided demo | `GET /demo/dashboard`, `GET /demo/profile`, `POST /demo/recommendations`, `GET /demo/skill-gap`, `GET /demo/essays`, `POST /demo/chat` | Supported. Keep records clearly synthetic and guest-safe. |
| Admin sign-in/session/password | `POST /auth/login`, `GET /me`, `POST /auth/password`, `POST /auth/logout` | Supported for administrator. No OIDC initiation/callback contract exists. |
| Student dashboard/profile | `GET /dashboard`, `GET/PUT/DELETE /profile`, `GET /features` | Routes exist; actual identity flow is admin-only today, so student use is blocked by auth contract. Do not imply admin session is a student session. |
| Resume upload and review | `POST /uploads`, `GET /uploads/{uid}`, `DELETE /uploads/{uid}`, `POST /uploads/{uid}/extract`, `GET /uploads/{uid}/claims`, `PUT /profile/claims`, `GET /jobs/{job_id}` | Supported by schemas and backend routes. UI must follow job state and exact evidence. |
| Role directory/detail | `GET /roles`, `GET /roles/{role_id}` | Supported by backend. Current list screen uses a separate static directory; reconcile catalog IDs before wiring links. |
| Recommendations and gap | `POST /recommendations`, `GET /recommendations/{key}`, `GET /roles/{role_id}/skill-gap`, `GET /skill-gap` | Supported. Backend rank, score, components and uncertainty are authoritative. |
| Save/feedback | `PUT/DELETE /saved-roles/{role_id}`, `POST /feedback`, `GET /dashboard` | Supported. Consent is required for voluntary feedback; save is not an application. |
| Company browse/detail/insight/compare | `GET /companies`, `GET /companies/{company_id}`, `GET /companies/{company_id}/insights`, `POST /companies/compare`, `GET /compare`, `GET /insights` | Supported. Do not infer unsupported real-employer conclusions from synthetic/small data. |
| Entry Sheet | `GET/POST /essays`, `GET/PUT/DELETE /essays/{essay_id}`, `POST /essays/{essay_id}/analyze`, `POST /analyze` | Supported. Preserve drafts/versioning and backend evidence. |
| Copilot | `GET/POST /chat/sessions`, `GET/DELETE /chat/sessions/{session_id}`, `GET/POST /chat/sessions/{session_id}/messages`, `POST /messages`, `POST /demo/chat` | Supported. Citations and abstention are returned by the backend; browser must not fabricate them. |
| Settings/export/deletion | `GET /features`, `POST /auth/password`, `POST /auth/logout`, `DELETE /me`, `GET /deletions/{job_id}` | Password/session and deletion exist. No export or general consent-preference endpoint; mark unavailable and do not fake success. |
| Admin corpus/jobs | `/admin/corpus`, `/admin/corpus/events`, `/admin/corpus/import`, `/admin/corpus/reindex`, `/admin/corpus/{source_id}/withdraw`, `/admin/jobs`, `/admin/metrics`, `/admin/models`, `/admin/companies/{company_id}/refresh`, `/admin/reviews/{review_id}/withdraw` | Protected API routes exist. Every operation must remain backend-authorized and require confirmation where consequential. |

## Verification approach

For each phase, record the changed files, commands actually executed, exact pass/fail/skip outcomes, and unresolved API or hosting blockers. Run focused checks after a phase and run the complete available suite in Phase 8. Browser verification uses the local app and deterministic synthetic backend data; no production deployment or billable resources are in scope. Do not change or weaken tests to manufacture a pass.

## Dependencies and explicit blockers

- The actual backend exposes a single admin password identity. Student/OIDC experience requires a future backend identity contract and is not implementable in the frontend alone.
- Role catalog UI and backend catalog currently have separate data sources. Confirm IDs and provenance before joining list cards to API detail routes.
- Data export and general consent-preference settings are absent from OpenAPI.
- Production API readiness previously returned 503 (`database: false`). Hosted readiness remains unverified and is outside this implementation sequence.
- Production Vercel deployment changes, cloud resource creation, and secret rotation are not included. User owns Vercel account/project configuration.
