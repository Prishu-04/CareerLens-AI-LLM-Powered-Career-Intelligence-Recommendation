# Frontend Phase 5 — Skill gap and company intelligence

**Status: VERIFIED WITH AUTH LIMITATION** — skill comparison, company discovery and review evidence, and multi-company comparison use the existing API contracts. Contract-focused browser tests pass; the full suite retains the previously documented local administrator credential failure.

## Delivered

- Reworked `/skill-gap` to preserve backend-returned confirmed matches, not-yet-evidenced skills, self-reported-only skills, and explicitly self-reported-missing skills as separate states.
- Added backend requirement rows for the selected role, including required versus preferred/listed priority, evidence state, source ID, and source-record link. The comparison summary is text and table based, with no decorative score or employment guarantee.
- Hardened the role selector against an empty or malformed role catalog response.
- Replaced the local file-backed company directory with API-backed search and offset pagination at `/companies`; cards show backend review counts and synthetic provenance, with empty, loading, and retryable error states.
- Kept company review analysis on the backend. Detail views show sample count, observed range, distribution, protocol, source scope, themes when returned, and review excerpts with date, license, attribution, source URI, and source version.
- Added supported date and source filters for company details, with client-side date range validation before the API request.
- Expanded `/compare` to keep aligned source/date filters while adding or removing companies. It allows three records, shows each company's sample count, observed date range and source scope, and renders missing distribution values as “Unknown”. Low-sample theme suppression stays visible. No combined employer score is calculated.
- Added contract-shaped browser coverage for role gap states, company search/pagination, API retry, low-sample insights, filter requests, and comparisons with unavailable dimensions.

## Files changed

- `frontend/app/company-discovery.tsx` — API-backed company search, provenance, pagination, and retry states.
- `frontend/app/workspace.tsx` — skill-gap requirement evidence, company route loading, review filters and provenance, and aligned comparison dimensions.
- `frontend/tests/e2e/site.spec.ts` — Phase 5 API contract and state coverage.
- `docs/frontend/phase-reports/phase-05.md` — this completion record.

## API contracts used

- `GET /roles?limit=50` and `GET /skill-gap?role_id=...`
- `GET /companies?q=&offset=&limit=`
- `GET /companies/{company_id}/insights?source=&start=&end=&offset=&limit=`
- `GET /companies?limit=50` and `GET /compare?company_ids=...&source=&start=&end=`

## Verification

| Check | Result |
|---|---|
| Focused Phase 4/5 E2E | PASS — 8 tests covering role filters, ranking preservation, role details, company search and retry, gap separation, low-sample review details, and comparison. |
| Full `npm run e2e` | 22 passed, 1 failed. The only failure is the existing signed-in admin test using rejected hard-coded `admin`/`admin` credentials. |
| `npm run build` | PASS; production build and its TypeScript pass completed. |
| `npm run lint` | PASS with one existing warning in `workspace.tsx` about internal navigation via `window.location.assign()`. |
| `npm run typecheck` | One parallel run raced against `next build` while `.next/types` was being regenerated. The build's own TypeScript pass succeeded; rerun standalone before final verification. |

## Limitations

- The company API currently returns only public synthetic company and review records. The UI labels that scope and does not imply real employer coverage.
- Skill comparison, personalized recommendation data, and saved-role mutations require the backend's administrator session under the current contract. Student/OIDC identity is not implemented by the backend.
- Theme filtering is not exposed by the company API, so only the supported date and source filters are offered.
