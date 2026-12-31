# Frontend architecture decisions

## ADR-FE-001 — Keep Next.js as a presentation client

**Status:** Accepted  
**Context:** The existing frontend is Next.js 16.5.3 and the backend is a FastAPI modular monolith. The existing API client/proxy already forwards same-origin requests and session cookies.  
**Decision:** Keep Next.js, React, TypeScript, npm, the current app routing, and the same-origin API proxy. Keep ranking, persistence, authorization, extraction, company analytics, jobs, and LLM calls in FastAPI.  
**Alternatives considered:** Replace the frontend framework or duplicate business logic in browser code. Both would add migration risk and violate the actual API boundary.  
**Consequences:** Read installed Next.js 16 docs before code changes. Build visual features over the existing shell and generated OpenAPI types. Preserve `occupations/page.tsx`, O*NET assets, backend analytical routes, and the existing data-science functionality.

## ADR-FE-002 — Use the actual admin session contract

**Status:** Accepted for the current implementation; student identity remains unresolved  
**Context:** The prompt pack describes OIDC/student sign-in, but current OpenAPI has `POST /auth/login`, `POST /auth/password`, `POST /auth/logout`, and `GET /me`; the implemented session is a single administrator account with HTTP-only cookies and a server-side passkey for password changes. No OIDC callback or student identity routes exist.  
**Decision:** Keep the current admin password flow and use it only for the admin experience. Do not fabricate student/OIDC authentication in the frontend or grant student pages authority based on client state.  
**Alternatives considered:** Add a frontend-only OIDC flow, reuse the admin principal as a student, or restore a removed provider integration. These choices have no matching backend contract and would misrepresent authorization.  
**Consequences:** Student-specific journeys remain blocked until a backend-supported student identity contract is provided. The UI must continue to handle 401/403 responses and never treat route hiding as security.

## ADR-FE-003 — Add semantic light and dark themes without replacing existing styles

**Status:** Accepted  
**Context:** Existing CSS has a usable light palette, focus styles and responsive patterns; the supplied frontend prompt requires light/dark themes and semantic tokens.  
**Decision:** Refine existing CSS variables into semantic tokens and add a dark theme plus an accessible persistent theme control. Keep the existing color palette where contrast permits and adjust tokens only with a documented usability/contrast reason.  
**Alternatives considered:** Adopt a new component library or rewrite all styling. No concrete gap justifies a dependency or broad rewrite.  
**Consequences:** Shared UI should consume semantic variables; do not introduce decorative controls or dependencies that do not serve implemented interactions.

## ADR-FE-004 — Reconcile public directory and backend role/company catalogs explicitly

**Status:** Accepted  
**Context:** Public role and company browse views use a bundled directory while details, rankings, and insights use backend IDs. These sources can differ.  
**Decision:** Keep the public directory and its existing source attribution intact while validating whether entries map to API IDs. Use backend catalog data for workflows that link to backend details. If no stable mapping exists, label the public directory as a separate informational source and avoid broken detail links.  
**Alternatives considered:** Replace all directory records with synthetic backend data or guess IDs. Both would discard useful source-backed data or create invalid links.  
**Consequences:** Any future mapping must be derived from actual records and documented; client-side ranking or company analysis remains prohibited.

## ADR-FE-005 — Model missing settings capabilities as unavailable

**Status:** Accepted  
**Context:** Actual API supports password/session operations and account deletion with a receipt. OpenAPI does not provide general data export or consent-preference update endpoints.  
**Decision:** Show only operations backed by these endpoints. For deletion, show pending/succeeded state from the returned job/receipt and explain configured retention accurately. Do not simulate export or consent persistence.  
**Alternatives considered:** Add local-only settings that claim server effects, or infer endpoints from the historical specification. Rejected because it creates false product behavior.  
**Consequences:** Export and general consent preference controls remain blocked pending backend support.

## Unresolved decisions

- Student account identity provider, provisioning, authorization roles, and API contract.
- Whether the public technology directory should remain a separate informational catalog or receive a verified mapping to backend role/company IDs.
- Whether backend export and user-managed consent preferences will be implemented.
- Hosted API database and migration readiness; local UI readiness is not evidence of production readiness.
