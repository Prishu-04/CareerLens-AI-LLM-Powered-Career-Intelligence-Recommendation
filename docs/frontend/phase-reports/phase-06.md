# Frontend Phase 6 — Entry Sheet and grounded Copilot

**Status: VERIFIED WITH AUTH LIMITATION** — essay and Copilot views use backend persistence, analysis jobs, conversation history, and returned citations. No provider requests are sent directly from the browser.

## Delivered

- Entry Sheet target roles are selected from the API catalog. Private draft listing, create, read, and versioned update use the existing essay endpoints.
- Analysis is disabled until the draft is saved and unchanged, so the requested analysis version matches the text currently shown. Mode and consent are sent to the API unchanged.
- Analysis status uses the API job endpoint and reports queued/running/succeeded/failed states. Users can pause, resume, manually check, or retry status polling. Failed analysis can be submitted again after saving edits.
- Rubric feedback is grouped by backend rubric key and shows score, rationale, exact returned excerpt, suggestion, model/prompt versions, and analyzed draft version. A generated suggestion is labeled separately from its quoted evidence.
- Copilot history loads for the active session. Users can switch among returned sessions, create sessions, and delete a session after confirmation.
- Answers preserve backend `answered`, `abstained`, and `unavailable` states. Returned citation cards open an accessible details drawer with only API-provided title, synthetic status, date, version, document/chunk IDs, character range, and quote.
- Send errors preserve the question for retry. The browser only calls CareerLens endpoints; provider configuration and execution stay on the server.
- Essay capability status is handled safely when absent or malformed; the editor reports it unavailable instead of throwing or claiming private drafts are enabled.

## Files changed

- `frontend/app/workspace.tsx` — essay role loading, save/version safeguards, asynchronous job status, rubric evidence, active Copilot session management, and citation details.
- `frontend/tests/e2e/site.spec.ts` — essay persistence/analysis and Copilot history/abstention/citation tests; guest chat test uses a deterministic API response.
- `docs/frontend/phase-reports/phase-06.md` — this completion record.

## API contracts used

- `GET /features`, `GET /essays?limit=20`, `GET /roles?limit=50`
- `POST /essays`, `GET /essays/{essay_id}`, `PUT /essays/{essay_id}`
- `POST /essays/{essay_id}/analyze`, `GET /jobs/{job_id}`
- `GET /chat/sessions`, `POST /chat/sessions`, `GET /chat/sessions/{session_id}/messages`, `POST /chat/sessions/{session_id}/messages`, `DELETE /chat/sessions/{session_id}`
- Guest chat uses `POST /demo/chat` with `synthetic: true`.

## Verification

| Check | Result |
|---|---|
| Focused Phase 6 E2E | PASS — essay save/role selection/async rubric and Copilot history/abstention/citation details. |
| Full `npm run e2e` | 24 passed, 1 failed. The only failure is the existing admin journey submitting hard-coded `admin`/`admin`, rejected by the configured API. |
| `npm run typecheck` | PASS. |
| `npm run lint` | PASS with one existing warning for `window.location.assign()` in Settings sign-out. |
| `npm run build` | PASS; production build and TypeScript completed. |

## Limitations

- The backend has no student/OIDC identity; private essay and session behavior requires its current administrator session.
- The API does not expose a cancel-analysis or cancel-chat endpoint. The UI stops or retries status polling where appropriate and does not claim that an in-flight backend operation was cancelled.
- Citation cards have no source URL or source-type field in the API schema. The UI shows returned source metadata and quote without fabricating links or fields.
- Mocked browser contract checks do not verify a live external provider configuration or live student account.
