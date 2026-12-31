# Frontend Phase 2 — Public landing and guided demo

**Status: VERIFIED** — the public landing and six-stage demo pass focused browser checks.

## Delivered

- Reworked the home page to explain CareerLens as an evidence-first student exploration tool and link to the guided demo, real O*NET catalog, and the existing administrator sign-in.
- Kept the O*NET 31.1 occupational catalog and its provenance as a distinct public data source.
- Replaced the former demo summary with a guided six-stage journey: synthetic profile, resume intelligence, recommendations, skill gap, company intelligence, and grounded Copilot.
- Added stage progress, previous/next/skip, restart, exit, and a completion summary with real destinations.
- Used the existing synthetic demo profile, ranking, skill-gap, company-insight, and stateless Copilot endpoints. The Copilot stage displays backend answer/abstention status and validated citations.
- Clearly marked illustrative resume text as synthetic. The guest demo does not upload or extract a resume and does not create guest records.
- Kept unavailable education explicit as unknown because the demo profile response does not provide it. Reported and confirmed skills remain distinct.
- Kept relative relevance separate from hiring outcomes and showed company sample/time/source context and low-sample limits.

## Files changed

- `frontend/app/guided-demo.tsx` — guided journey and endpoint-backed stages.
- `frontend/app/workspace.tsx` — landing page and demo integration.
- `frontend/app/globals.css` — responsive demo presentation and controls.
- `frontend/tests/e2e/site.spec.ts` — landing CTA and six-stage interaction coverage.
- `docs/frontend/phase-reports/phase-02.md` — this completion record.

## Verification evidence

| Check | Result |
|---|---|
| `npm run typecheck` | PASS |
| `npm run lint` | PASS with one existing `window.location.assign()` warning in `workspace.tsx`; no lint errors. |
| `npm run build` | PASS; Next.js 16.5.3 production build completed. The build rewrote generated `next-env.d.ts` references; those build-only edits were restored. |
| `npm run e2e -- -g "guided demo moves through six synthetic stages"` | PASS — 1 Chromium test; navigation, skip/back, API-backed role/gap/company/Copilot states, finish, restart and exit. |
| `npm run e2e -- -g "public landing preserves O\\*NET data"` | PASS — 1 Chromium test; landing content, O*NET/demo destinations, and public role/company/Copilot/privacy routes. |
| `git diff --check` | PASS; Git may print line-ending normalization notices for touched files. |

## Acceptance checklist

- [x] Landing page explains the student decision-support purpose without hiring predictions or unsupported performance claims.
- [x] Demo, O*NET and sign-in calls to action resolve to real routes.
- [x] Existing real O*NET data remains visible and separate from synthetic examples.
- [x] All six stages are navigable, revisitable, skippable and restartable; completion and exit paths work.
- [x] Synthetic records and the illustrative resume excerpt are labelled; no guest upload or private write occurs.
- [x] Recommendation order, relevance, skill-gap distinctions, company source context, and Copilot citations/abstention come from actual responses.
- [x] Missing education remains unknown because the guest profile contract does not return it.
- [x] Typecheck, lint, build, and focused browser checks were run with actual results recorded.

## Known limitations

- The API does not provide a guest resume upload/extraction endpoint. Stage 2 therefore demonstrates a clearly labelled illustrative excerpt and review boundary, not a successful extraction.
- Student sign-in/account creation is not supported by the current backend contract; the sign-in CTA accurately identifies the existing administrator flow.
- The Copilot sample is deterministic only while the backend's synthetic corpus and endpoint configuration remain unchanged. The UI renders returned status and citations without substituting an answer.
