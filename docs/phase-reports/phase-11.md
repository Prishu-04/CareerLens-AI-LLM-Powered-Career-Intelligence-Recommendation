# Phase 11 — production artifacts and restricted staging plan

**Hosted staging BLOCKED.** Local evidence from 2026-12-27 on Windows 11 and Docker Desktop Linux amd64. No AWS plan against an account, state initialization in AWS, apply, registry push, hosted workflow run or deployment occurred. The [operations runbook](../deployment.md) covers approval, cost, initialization, smoke, rotation, rollback and teardown.

## Evidence

| Check | Observation |
|---|---|
| `python scripts/phase11_smoke.py` | Production Compose built standalone web and a single Python image for API, worker and migration. All five services healthy. Disposable PostgreSQL 16.10, vector 0.8.0, migration `009_workspace` on both initial run and replay. |
| Loopback through web | `/`, `/demo`, readiness, demo dashboard, recommendations and features returned 200. `/api/v1/me` returned 401. Synthetic markers present, ranking without fallback, uploads, private essays, chat and import disabled. |
| Backend | `python -m uv run --locked pytest` run separately for `tests/unit` (89), `tests/integration` (37 with disposable PostgreSQL and Redis), `tests/architecture` (2). All 128 passed. Ruff and strict mypy passed. |
| Dependencies | `python -m uv audit --locked` reported no known vulnerabilities across 70 packages. `npm audit --prefix frontend` reported zero. |
| Runtime and secrets | Gitleaks 8.24.3 found no leaks in the Phase 11 changes. The production backend rejected local identity. Both final images ran as non-root. Default local API build and frozen uv import also passed. |
| Terraform 1.17.3, AWS provider 6.75.0 | Format check, backend-disabled init and validate passed. Six mock plans passed for foundation, release, existing cache, rejection of public access, plaintext input and mutable tags. No regional resource availability or actual IAM access inferred. |
| Workflow | actionlint 1.7.9 and `bash -n scripts/staging.sh` passed. GitHub environment protection, OIDC trust, Trivy scans in Actions and execution against AWS remain unverified. |

## Image review

Use `docker scout cves local://careerlens-p11-backend:latest --only-severity critical,high` and repeat for `careerlens-p11-web`. Results are raw, without VEX filtering. IDs below identify local images only. Approval requires fresh scans of the exact release digests.

| Component | Findings and disposition |
|---|---|
| Both images | Two critical Perl source-package records CVE-2026-151128 and CVE-2026-151129. `Module/Load.pm` absent on inspection. Recheck for each image and review applicability before release. No automatic waiver. |
| Both images | Five high findings in glibc (CVE-2026-146838, 84243, 146837), zlib (76844) and Perl (148636). No Debian fix listed by Scout. Keep open for patched base or reviewed component-level disposition. |
| Backend | Six additional SQLite highs (CVE-2026-159452, 154740, 154739, 119586, 119379, 119373), four OpenSSL highs (107493, 84786, 120664, 107496). No fixed versions reported. PostgreSQL use alone cannot establish that SQLite is unreachable. TLS libraries remain runtime dependencies. |
| Web `873400a7cb09` | Removed runtime npm, Corepack and Yarn. High count fell from 35 to 5. Two raw critical remain. |
| API and worker `1bf01c781d83` | Removed runtime pip and its vendored setuptools finding (CVE-2025-47273). High count fell from 16 to 15. Two raw critical remain. |

## Boundaries

The hosted design follows [ADR-0004](../adr/ADR-0004-deployment-target.md). The staging root references an issued ACM certificate, separate secret ARNs and pre-existing encrypted state infrastructure. It provisions no public database. App roles have no S3 access while uploads are disabled. The optional managed cache can be replaced with an existing private TLS cache. A shared storage adapter, privacy review and deletion evidence are prerequisites for private uploads. The worker probe checks a shared heartbeat and assumes one worker replica. Local smoke used HTTP. Live HTTPS, Cognito login, CSRF/cookie behavior, hosted jobs, backup restore, purge and alarm delivery remain unverified.

Keep staging closed pending security disposition and explicit approval of account, region, service list, budget, zero provider usage and teardown. Preserve the [Phase 10 limitations](phase-10.md). This phase provides no public release or research-quality sign-off.
