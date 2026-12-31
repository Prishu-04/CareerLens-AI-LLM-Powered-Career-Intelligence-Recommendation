# Frontend Phase 1 — Design system and application shell

**Status: VERIFIED** — implementation and focused browser checks pass.

## Delivered

- Added the prompt's light and dark semantic color tokens, with the light palette as the default.
- Added a theme switcher that stores the selection in local storage and restores it after reload.
- Added a persistent workspace shell with a collapsible desktop sidebar. Existing responsive header navigation remains available on tablet and mobile.
- Kept the current framework, routing, API proxy, generated API types, typography, public O*NET browsing and backend-owned behavior.
- Added accessible labels, `aria-current` page state, visible collapse/expand state, and dark theme styles for shared surfaces and form controls.
- Fixed a route-loading race: a cancelled page request no longer clears the new route's loading state. Added stale-data guards for the public role and company directory routes.

## Files changed

- `frontend/app/app-shell.tsx` — workspace shell, sidebar and theme state.
- `frontend/app/layout.tsx` — app shell integration and light theme default.
- `frontend/app/site-header.tsx` — theme control in the global header.
- `frontend/app/globals.css` — semantic tokens, dark theme, shell and responsive styles.
- `frontend/app/workspace.tsx` — route cancellation/loading guards.
- `frontend/tests/e2e/site.spec.ts` — theme persistence, sidebar collapse, and 390/768/1440 layout checks.

## Verification evidence

| Check | Result |
|---|---|
| `npm run typecheck` | PASS |
| `npm run lint` | PASS with one existing warning in `workspace.tsx` about `window.location.assign()`; no lint errors. |
| `npm run build` | PASS; Next.js 16.5.3 production build completed. |
| `npm run e2e -- -g "theme choice persists|desktop workspace sidebar|workspace layout remains usable"` | PASS — 3 Chromium tests, including theme persistence across route/reload, sidebar collapse across client navigation, and overflow/sidebar checks at 1440/768/390px. |
| `git diff --check` | PASS; only Git line-ending normalization notices. |

## Acceptance checklist

- [x] Light and dark themes render across the shared shell and common surfaces.
- [x] Theme selection persists across route changes and page reloads.
- [x] Desktop sidebar collapses and stays mounted across client navigation.
- [x] Mobile navigation remains available; sidebar hides below desktop breakpoint.
- [x] Keyboard labels, active-route indication and visible focus conventions are retained.
- [x] Role/company routes no longer render directory components before their data is available after a route change.
- [x] Existing public occupational/catalog routes and API architecture remain in place.
- [x] Typecheck, lint, production build and focused browser tests were run with results recorded.

## Known limitation

The sidebar exposes the current workspace sections, but student-only routes still require a student identity contract from the backend. Current authentication remains administrator-only. The lint warning noted above predates this phase and is unrelated to the theme/shell changes.
