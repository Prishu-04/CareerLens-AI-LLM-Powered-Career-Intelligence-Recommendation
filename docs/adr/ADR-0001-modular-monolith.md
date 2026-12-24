# ADR-0001: Modular monolith and Clean/Hexagonal Architecture

- **Status:** Accepted for implementation planning
- **Date:** 2026-12-24
- **Context:** CareerLens requires eight connected product modules, shared ownership/security rules, background jobs and a single authoritative backend. Splitting features into services would add deployment and data-consistency costs before there is demonstrated scale.
- **Decision:** One Python backend codebase organized into domain, application, inbound/outbound adapters and composition root. API and worker are separate processes from the same code/image and invoke the same application use cases. Next.js is presentation-only with one typed HTTP client and optional thin same-origin proxy. PostgreSQL is the system of record; Redis is non-authoritative support. Add automated import-boundary tests and ADRs for material changes.
- **Consequences:** Features can evolve independently behind application-owned ports while sharing transactions/policies. A single database and release remain operationally simpler. Package boundaries and architecture checks are mandatory to prevent a monolith becoming an unstructured codebase.
- **Alternatives:** Microservices (rejected: unnecessary operational, security and distributed-transaction complexity); Next.js backend-for-frontend containing product logic (rejected: duplicates authority and violates chosen Python backend); direct route-to-SQL (rejected: makes domain/application behavior untestable and weakens boundaries).
- **Cost/risks:** Requires discipline and boundary tests; shared backend release couples API/worker deployment. No external cost created.
