# Phase 12 — public release gate

**BLOCKED before deployment.** Checked 2026-12-27 at 06:53 UTC against checkout `59ef3c06ee55c1f0a39ef96e5c2e035973e43063`. No verified staging or public URL, release digests, deployment receipt or actual cost data are available. No cloud action, registry push, public migration, rollback or teardown was performed.

## Gate decision

- [Phase 10](phase-10.md) still records release blockers. Its earlier VEX assessment does not automatically clear new images. [Phase 11](phase-11.md) contains local evidence only. The staging-only workflow and Terraform root must never target production.
- Docker Scout `cves --only-severity critical,high` reported 2 critical and 15 high on the local backend, 2 critical and 5 high on web. The critical records are the same two Perl CVEs on each image. Searches under `/usr` found no `Module/Load.pm` in either image. Applicability review and remediation of applicable findings remain open. Scans were unfiltered by VEX.
- Public publishing and billable actions have no explicit approval. Hosted credential configuration, final region, domain, approved cost ceiling, maintenance owner and a tested staging recovery path remain unverified. The [cost worksheet](../deployment.md) estimates staging only. An estimate confers no authorization.

## Local verification only

`python scripts/phase11_smoke.py --no-build` passed using these local Docker IDs. Their build provenance has not been established against the checkout. The web ID differs from the Phase 11 record `873400a7cb09`. Do not promote by tag or substitute these IDs for approved ECR digests.

| Artifact | SHA-256 |
|---|---|
| Web | `a9d7bfa7899f3dffea1452f77bb235846ebaad084618618aec0dbfde0f46ff75` |
| API and worker | `1bf01c781d83c4fec944f5571417c376942e67c50306d57a68a2993f83e1f1a8` |
| Ranker file, same in checkout and image | `cc42dde82db5fd2167d3e7685e8f3e0f16492bbc63a9e9de19824648e2adf0fd` |
| `synthetic-v1` manifest, matches Phase 10 | `d1cac99f6b5002e1c5c1a8fbb46fc3e8c5c7824d7058366a7d45c9dbfc81b143` |

Disposable PostgreSQL 16.10 with vector 0.8.0 reached `009_workspace` twice. Landing, demo, readiness, synthetic dashboard, recommendations without fallback and feature status returned 200. Anonymous `/api/v1/me` returned 401. Chat, private uploads, essays and synthetic import were disabled. ONNX Runtime used an in-memory telemetry identifier after a persistence warning. The temporary stack was removed.

For interactive local access with the same images, use PowerShell from the repository root with Docker running. Use a fresh project and keep the same shell open. This uses disposable synthetic data and loopback HTTP. For a clean machine, follow the [build instructions](../deployment.md) first.

```powershell
$env:P11_DB = python -c "import secrets; print(secrets.token_hex(24))"
$env:P11_SESSION = python -c "import secrets; print(secrets.token_hex(40))"
$project = 'review-' + [guid]::NewGuid().ToString('N')
docker compose -p $project -f compose.production.yaml up -d --wait postgres redis
if ($LASTEXITCODE) { throw 'Dependencies failed' }
docker compose -p $project -f compose.production.yaml run --rm api python -m careerlens.staging
if ($LASTEXITCODE) { throw 'Initialization failed' }
docker compose -p $project -f compose.production.yaml up -d --no-build --wait
```

Open `http://127.0.0.1:13111/demo` and check `http://127.0.0.1:13111/api/health/ready`. End this disposable session with `docker compose -p $project -f compose.production.yaml down` and close the shell. No staging login or public access is provided by this session.

## Steps before resuming

1. Resolve and record the Phase 10 security gates for the exact candidate. Rebuild and rescan both images, reconcile the web revision, preserve synthetic-only limitations and record approved immutable digests. Keep unresolved critical findings blocking.
2. Obtain separate staging authorization and follow the [restricted staging runbook](../deployment.md). Record a successful hosted migration, TLS, Cognito, ownership, job, vector/index, privacy, monitoring, backup restore, purge and rollback drill. Use approved secret management only. Retain the exact image, model, corpus and schema versions.
3. Name a maintenance operator responsible for alerts, patching, backups, costs and incidents. Record separate public approval for the production host, region, domain, services, price estimate, spending ceiling, LLM usage and shutdown policy. Require compatible isolated production IaC and a backup before any production migration. Keep providers disabled with zero budgets. Pausing services leaves fixed costs. Follow the runbook for rollback and cost controls. Teardown requires separate authorization.
4. Only after those gates pass, verify from an external reviewer over HTTPS. Check explanations, gaps, comparison, cited answers or explicit unavailability, approved login, 401/403 boundaries, keyboard controls, 390/768/1440 px layouts, timeouts and redacted network/console output. Record actual URL, UTC, commit, digests, costs, alarms and results. On failure stop promotion and restore the prior compatible release. None of these live checks ran here.
