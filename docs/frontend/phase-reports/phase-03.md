# Frontend Phase 3 — Dashboard, profile, and Resume Intelligence

**Status: VERIFIED WITH AUTH LIMITATION** — the profile and resume flows pass contract-shaped browser checks. Student identity remains unavailable because the backend currently exposes administrator authentication only.

## Delivered and retained

- Kept the existing API-backed dashboard: profile readiness, saved/dismissed counts, voluntary feedback counts, recommendation entries, and saved-role entries are rendered from `GET /dashboard`; no client-generated metrics or activity were added.
- Kept profile preference edits on versioned `PUT /profile`, preserving the backend's reports object and supported preference fields. Added a browser `beforeunload` warning when preference edits are unsaved.
- Added client-side PDF/TXT extension and media checks, a 5 MB limit, and a required acknowledgement before sending. Backend validation remains authoritative.
- Kept uploads and extraction behind API feature/authorization responses. The UI reports disabled uploads when the backend says disabled; it does not claim a hosted upload succeeded.
- Added automatic ownership-aware job polling through `GET /jobs/{job_id}`, pause/resume/manual status controls, failed-job messaging, and extraction retry through a new real API request.
- Fetches review claims from the upload-scoped endpoint only after the job succeeds. Displays the returned source quote, page, character span, claim kind, decision, and extractor version.
- Added confirmed/rejected claim decisions using the versioned `PUT /profile/claims` contract and upload deletion through `DELETE /uploads/{uid}` after explicit user confirmation.
- Fixed a race where committing the successful job state aborted the in-flight claims fetch.

## Files changed

- `frontend/app/workspace.tsx` — profile upload validation, status/review lifecycle, and unsaved preference warning; existing dashboard/profile API rendering retained.
- `frontend/tests/e2e/site.spec.ts` — profile persistence, upload validation, and extraction-to-claim-review coverage.
- `docs/frontend/phase-reports/phase-03.md` — this completion record.

## Verification evidence

| Check | Result |
|---|---|
| `npm run typecheck` | PASS |
| `npm run lint` | PASS with one pre-existing warning at `workspace.tsx` about `window.location.assign()`; no lint errors. |
| `npm run build` | PASS; Next.js 16.5.3 production build completed. |
| Focused profile/resume/keyboard E2E | PASS — 4 Chromium tests. |
| `npm run e2e -- --grep-invert "signed-in admin can use the dashboard and private workspace"` | PASS — 14 tests. |
| Full `npm run e2e` | 14 passed, 1 failed. The remaining test submits the hard-coded password `admin`; the configured API rejects it and the browser remains on `/sign-in`. No credentials or auth behavior were fabricated to force a pass. |
| `git diff --check` | PASS; only Git line-ending normalization notices. |

## Acceptance checklist

- [x] Dashboard figures remain API-provided and show real empty states where the API returns no entries.
- [x] Profile writes use the actual versioned endpoint and retain self-reported fields.
- [x] PDF/TXT extension, media type, size, and local processing acknowledgement are checked before upload.
- [x] Extraction jobs are polled through the authorized job endpoint; errors and failed states are visible.
- [x] Claims display exact backend evidence spans and are not confirmed until a review action succeeds.
- [x] Upload deletion uses the existing endpoint and a confirmation step.
- [x] Typecheck, lint, build, targeted E2E, and the full E2E suite were run with results recorded.

## Backend limitations

- `/auth/login` currently creates an administrator session; no student/OIDC account flow exists. The page therefore remains an administrator-accessible private workspace and is not represented as a student-authenticated experience.
- Hosted uploads are disabled by the backend configuration observed in the API contract. Local UI contract tests mock the supported upload flow; hosted resume upload was not claimed as verified.
- The full signed-in administrator browser journey needs a valid locally configured administrator credential. The existing test's hard-coded `admin` value is rejected by the running API.
