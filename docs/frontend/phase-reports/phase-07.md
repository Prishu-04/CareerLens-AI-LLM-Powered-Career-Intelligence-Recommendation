# Frontend Phase 7 — Account, privacy, methodology, and administration

**Status: VERIFIED WITH BACKEND SCOPE LIMITS** — account and administrator actions use the existing password session and protected API. The UI does not imply unsupported OIDC, export, or saved-consent behavior.

## Delivered

- Sign-in remains on the backend’s administrator password contract. Successful login uses an allowlisted local `returnTo`; external, protocol-relative, and unknown paths fall back to `/admin`.
- Sign-out calls the CSRF-protected logout endpoint and navigates with the installed Next.js client router.
- Settings links to supported profile preference editing, displays backend capability values, explains that consent is per operation, and identifies the missing export and saved-consent APIs.
- Account deletion explains its scope and consequences, requires both a checkbox and a confirmation dialog, and displays the backend receipt and one-time token without navigating away before it can be saved.
- Corpus import, reindex, and source withdrawal require explicit browser confirmation before sending the protected API request.
- Existing admin dashboard and job monitor show API-returned data. The current jobs API returns ID, kind, state, attempts, and failure; timestamps are not available to display.
- Public privacy and methodology pages continue to describe synthetic examples, backend authorization, retention behavior, provider consent, evidence limitations, and non-hiring-prediction scope.

## Files changed

- `frontend/app/workspace.tsx` — safe sign-in return handling, client-side sign-out, supported settings controls and limits, deletion confirmation/receipt handling, and admin operation confirmations.
- `frontend/tests/e2e/site.spec.ts` — sign-in return-path and admin confirmation tests.
- `docs/frontend/phase-reports/phase-07.md` — this completion record.

## Verification

| Check | Result |
|---|---|
| Focused Phase 7 E2E | PASS — safe and rejected return paths, no session token in local storage, corpus mutation blocked on dismissed confirmation and sent after acceptance. |
| `npm run typecheck` | PASS. |
| `npm run lint` | PASS with one existing warning for `window.location.assign()` in Settings sign-out. |
| Full E2E | Pending final Phase 8 integration run. |
| Production build | Pending final Phase 8 integration run. |

## Backend limits

- Authentication is administrator username/password only. There is no student/OIDC provider, callback route, or student identity contract.
- There is no API for data export or persistent provider-consent preferences. Individual upload, essay, feedback, and chat actions carry consent where the backend contract supports it.
- Admin route visibility is only a usability choice. FastAPI remains responsible for authorization on every protected operation.
- Job monitoring cannot show creation/update timestamps because the exposed admin job response does not return them.
