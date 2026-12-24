# ADR-0004: Local-first deployment and AWS target

- **Status:** Accepted as target; hosted deployment conditional
- **Date:** 2026-12-24
- **Context:** The README requires reproducible local Compose and identifies an AWS hosted portfolio deployment target. No project runtime, cloud approval, budget, domain or live environment has been established.
- **Decision:** Build and verify local Compose first, independently of paid cloud accounts, with web/API/worker/PostgreSQL+pgvector and Redis support. Keep API and worker on the same backend revision. AWS ECS/Fargate, ALB/ACM, private RDS PostgreSQL+pgvector, S3, IAM/Secrets Manager and CloudWatch are the proposed hosted target. Stage before public release. Do not create resources, incur charges, deploy or claim a live URL without explicit approval and live verification.
- **Alternatives:** Public cloud first (rejected: authorization, budget and local reproducibility gates unmet); undocumented cheaper provider substitution (rejected: silent architecture drift); SQLite replacing PostgreSQL/pgvector tests (rejected: fails to validate required retrieval/migration behavior).
- **Consequences/cost:** AWS can provide managed runtime/storage but costs depend on region, DB size, ALB, NAT/endpoints, logs, storage, identity and provider use. Cost estimate and explicit approval are required before provisioning. Docker CLI is available in the audited environment but its Linux daemon is currently unreachable; Terraform is not installed. These block local runtime verification and IaC validation here until resolved.
