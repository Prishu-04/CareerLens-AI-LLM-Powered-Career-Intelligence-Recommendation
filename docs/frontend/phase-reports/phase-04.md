# Frontend Phase 4 — Role discovery and recommendations

**Status: VERIFIED WITH AUTH LIMITATION** — public role discovery, role details, backend ranking display, and authenticated save endpoints are implemented against the existing API contract. The full browser suite has one known failure from the environment's hard-coded admin credential test.

## Delivered

- Replaced the local static role directory with API-backed role search at `GET /roles`.
- Added supported query filters: title/query, family, skill, location, work mode, and experience. Added offset/limit pagination, clear filters, loading, empty, and retryable API error states.
- Displays API-provided source ID/version and synthetic status on role cards.
- Role detail uses `GET /roles/{role_id}` and displays description, source link, required/listed skills, and provenance.
- For an authenticated account, role detail also loads the API's profile skill gap and saved state. It keeps matched, not-evidenced, and self-reported-only values distinct.
- Recommendations use the backend `POST /recommendations` result as returned. The UI preserves backend order and raw relevance scores, and shows the score meaning, components, explanation, constraints, source, model version, and profile version.
- Added profile preference navigation and an explicit backend refresh action.
- Saved role records now show API-provided synthetic status, source version, and save date. Save/unsave uses the existing `PUT` and `DELETE /saved-roles/{role_id}` endpoints; saved activity and optional consented ratings remain on the backend contracts.
- Fixed list-route loading state so role discovery renders while its independent search request runs.

## Files changed

- `frontend/app/role-discovery.tsx` — role query, supported filters, pagination, provenance, and error states.
- `frontend/app/workspace.tsx` — role detail, API profile gap, raw backend recommendation rendering, refresh action, and saved role provenance.
- `frontend/tests/e2e/site.spec.ts` — role search/pagination, backend rank/raw-score/save contract, and role detail evidence coverage.
- `docs/frontend/phase-reports/phase-04.md` — this completion record.

## API contracts used

- `GET /roles?q=&family=&company=&skill=&location=&work_mode=&experience=&offset=&limit=`
- `GET /roles/{role_id}`
- `GET /roles/{role_id}/skill-gap` and `GET /dashboard` for authenticated detail context
- `POST /recommendations` with `{ "limit": 20 }`
- `PUT /saved-roles/{role_id}` and `DELETE /saved-roles/{role_id}`
- `POST /feedback` with the API's required consent and idempotency key

## Verification

| Check | Result |
|---|---|
| `npm run typecheck` | PASS |
| `npm run lint` | PASS with one existing warning in `workspace.tsx` for `window.location.assign()` in account sign-out. |
| `npm run build` | PASS; Next.js 16.5.3 production build completed. |
| Focused role search/detail/recommendation E2E | PASS — 3 contract tests. |
| Full `npm run e2e` | 17 passed, 1 failed. The remaining test submits hard-coded `admin`/`admin`; the configured API rejects it and keeps the browser on `/sign-in`. |

## Limitations

- The backend exposes administrator authentication only; there is no student/OIDC flow. Personalized role detail and recommendation behavior therefore requires the existing authenticated API session.
- The failing signed-in admin test needs a valid local administrator credential. No credential or successful login was fabricated.
- Hosted recommendations and saved-role persistence were verified through contract-shaped browser mocks, not a live student account, because student authentication is absent.
