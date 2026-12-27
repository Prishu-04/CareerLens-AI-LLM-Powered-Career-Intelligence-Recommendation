# Phase 13 release audit and reviewer handoff

**Local review complete. Public release blocked.** The tested application matches revision `2fd467fb591e1841141ba819847787c8092ff173` of [the configured repository](https://github.com/Prishu-04/CareerLens-AI-LLM-Powered-Career-Intelligence-Recommendation). On 2026-12-27 the audit began in an isolated Windows checkout of `b70bcf14aa67710670e7b0d8b7e8732b3c8b7193` with Docker Desktop Linux containers. Commits appeared independently during the audit. The only differences outside documentation were the three files identified below. Remote availability and publication of this handoff were not verified.

Start with the [quick start](../../README.md#run-locally) and [demo](../demo.md). Use `http://localhost:3000/demo` while local services run. `make down` stops services and retains volumes. No public URL, cloud receipt or measured AWS cost exists in the reviewed evidence. Local mock calls incur no external model charge. [Restricted staging](../deployment.md) is estimated at USD 156–254/month under the listed assumptions. Production has no approved estimate. An operator, permissions, spend approval and a separate teardown decision are still required.

## Tested changes

The UI initially sent local acknowledgment as external provider consent, so the API rejected dictionary extraction with 403. The fix keeps the checkbox required for extraction and sends `consent: false` for the provider. No backend authorization rule changed. Git blob IDs for the final [workspace](../../frontend/app/workspace.tsx), [browser suite](../../frontend/tests/e2e/site.spec.ts) and [development Compose](../../compose.yaml) are `a968933b0adfb9fbc8aab4d5fb3ffaa85f28b774`, `2a6d279c1d5a9dc2a5674e4ef9f63303de4d3682` and `2ba30b7393cb01e74303f025eaa55ce28994475a` respectively.

## Acceptance checklist

| Check | Result and evidence |
|---|---|
| Local reproduction | `make setup` passed using `mingw32-make`. Pinned MiniLM files were supplied locally and hash-checked. A first `make up` on an empty database blocked on API readiness. Migrate before starting web. The worker inherited an HTTP probe despite having no HTTP listener. The corrected [Compose file](../../compose.yaml) checks the database heartbeat. |
| Data and ranking | Migration, seed, training, indexing 300 roles, ingestion, evaluation and smoke passed. Regeneration produced no tracked backend diff. [Results](../../README.md#measured-ranking-results) separate validation and held-out test. The corrected [data card](../data-card-synthetic-v1.md) counts 1,170 records. |
| Tests and build | `make test` passed 128 backend tests including [architecture boundaries](../../backend/tests/architecture/test_dependency_boundaries.py) and frontend type checking. `make lint` and the production Next build passed. `make api-types` reproduced [55 OpenAPI paths](../openapi-v1.json) and the TypeScript schema with no content drift. |
| Browser | [Six Chromium tests](../../frontend/tests/e2e/site.spec.ts) passed in 25.2 seconds after the fix. Coverage includes guest browsing, landing layout at 390/768/1440 px, keyboard navigation, expired access, simulated provider failure, local sign-in, fictional TXT upload, dictionary extraction, SQL evidence confirmation, saved roles, consented feedback, essay job completion, private chat and student denial at admin jobs. Capture calls and failure traces were disabled in the temporary test harness. No media was generated. |
| Additional checks | Fresh-volume replay of the corrected README sequence passed with all five services healthy. Selecting two companies opened the comparison in Chromium. Local Markdown file and heading links were checked across 41 files. External URLs were not certified. |
| Guest API | Via the local web proxy, two-company comparison returned two companies and synthetic skill gap returned 200. The [demo questions](../demo.md) returned `answered` with one citation and `abstained` with zero. These are mock responses. |
| Production configuration | [Production smoke](../../scripts/phase11_smoke.py) rebuilt both images and reached PostgreSQL 16.10, vector 0.8.0 and `009_workspace` twice. Landing, demo, readiness, guest dashboard, recommendations and features returned 200. Anonymous identity returned 401. Production debug endpoints returned 404 in TestClient. |
| Infrastructure | Terraform 1.17.3 initialized with the backend disabled and lockfile read-only. Validation and [seven mock plans](../../infra/terraform/staging/staging.tftest.hcl) passed. No AWS execution. |
| Dependency and source review | npm and uv audits reported no known vulnerabilities. Four Gitleaks matches were reviewed as noncredentials. See [scope and limitations](../security.md). |
| Image clearance | **Blocked.** Raw Docker Scout counts below need applicability review and remediation. No VEX filtering. |
| Hosted acceptance | **Blocked.** [Phase 11](phase-11.md) and [Phase 12](phase-12.md) contain local evidence only. No staging recovery drill, public HTTPS, Cognito, monitoring, billing or external reviewer verification. |
| Research and rights | **Open.** No independent labels, trained B2, human citation review, live-provider performance or authenticated job load benchmark. See [evaluation](../evaluation.md) and [attribution](../frontend-assets.md). Confirm redistribution rights before publication. |

| Local Docker image ID | Critical | High |
|---|---:|---:|
| API and worker `sha256:f771b1bb043955b6608641dd9ea20e329afa81f68b35d09f4a91ddd231960b4b` | 2 | 15 |
| Web `sha256:673f70e41f607f629f4d201abbb14a16b630135761f72cccd133c41e220f9d26` | 2 | 5 |

These local identifiers cannot substitute for signed or hosted release provenance. The [ranker](../../backend/ranking/ranker.json) run starts `0836e264582e`. The [held-out artifact](../../backend/evaluation/phase10-0836e264582e.json) records the corpus and split hashes. Browser checks sampled critical flows. They do not exhaust every control, network condition, browser or admin role.

## Isolated tests

After setup and model preparation, use a new PowerShell session in the repository root. The following recipe uses loopback ports chosen by Docker, an empty `_test` database and no worker. It removes only its temporary test containers on exit. Close this session afterwards.

```powershell
$tag = 'cltest' + [guid]::NewGuid().ToString('N')
$env:POSTGRES_PASSWORD = [guid]::NewGuid().ToString('N')
try {
  docker run -d --rm --name "$tag-pg" -p 127.0.0.1::5432 -e POSTGRES_PASSWORD -e POSTGRES_DB=cl13_test --tmpfs /var/lib/postgresql/data pgvector/pgvector:0.8.0-pg16@sha256:a132765ec351c65111b5b675928a3a0515a466a40f97277329db8b8209ad8bc9
  if ($LASTEXITCODE) { throw 'PostgreSQL startup failed' }
  docker run -d --rm --name "$tag-cache" -p 127.0.0.1::6379 redis:7.4.2-alpine3.21@sha256:02419de7eddf55aa5bcf49efb74e88fa8d931b4d77c07eff8a6b2144472b6952
  if ($LASTEXITCODE) { throw 'Redis startup failed' }
  $env:DATABASE_URL = "postgresql://postgres:$env:POSTGRES_PASSWORD@$(docker port "$tag-pg" 5432/tcp)/cl13_test"
  $env:REDIS_URL = "redis://$(docker port "$tag-cache" 6379/tcp)/0"
  docker exec "$tag-pg" sh -c 'until pg_isready -h 127.0.0.1 -U postgres -d cl13_test; do sleep 1; done'
  mingw32-make test
  if ($LASTEXITCODE) { throw 'Tests failed' }
} finally {
  docker stop "$tag-pg" "$tag-cache"
}
```

For Chromium, use a fresh disposable development stack with local identity enabled and `APP_ORIGIN=http://localhost:3001` for the Playwright web server. From `frontend`, install Chromium with `npx playwright install chromium`. Set `PLAYWRIGHT_OUTPUT_DIR` to a private temporary directory. The checked-in suite writes screenshots explicitly. For the no-media audit, in a disposable copy remove the `page.screenshot` call in `tests/e2e/site.spec.ts`, set `trace` and `screenshot` to `off` in `playwright.config.ts`, then run `npm run e2e`. Restore port 3000 for interactive use by recreating the development stack with its normal origin.

## Portfolio summary

CareerLens is a local career exploration prototype built with Next.js, FastAPI and PostgreSQL. Reviewers can trace recommendations to profile evidence, compare fictional employers and inspect citations or abstentions. The experiments use generated labels and the hosted architecture remains unverified.

### Résumé bullets

- Built a Next.js and FastAPI career workspace with PostgreSQL job processing, evidence review and privacy controls, verified by 128 backend tests and six Chromium scenarios.
- Evaluated TF-IDF, semantic-plus-skills and hybrid ranking on 600 synthetic judgments across 20 held-out profiles. NDCG@10 was 0.930, 1.000 and 1.000 respectively.
- Packaged web, API and worker services in non-root Docker images, replayed migrations locally and validated seven mock Terraform plans for restricted AWS staging.
