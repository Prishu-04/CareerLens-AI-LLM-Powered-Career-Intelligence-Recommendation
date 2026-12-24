# Phase 3 verification — 2026-12-24

**Local acceptance passed.** [Profile API, reproduction steps, consent and retention](../phase-03.md). No Phase 4 work.

## Recorded endpoint evidence

The final loopback run used the real Compose API image, PostgreSQL, private volume and worker. From `backend/`, `python -m uv run --locked python -m tests.resume_demo` returned:

```jsonl
{"fixture":"Backend-example-00","media":"text/plain","upload":201,"parse":"parsed","extract":202,"state":"succeeded","evidence":{"page":1,"start":24,"end":30,"quote":"Python"},"decision":"pending -> confirmed","delete":204,"after_delete":404}
{"fixture":"Backend-example-00","media":"application/pdf","upload":201,"parse":"parsed","extract":202,"state":"succeeded","evidence":{"page":2,"start":24,"end":30,"quote":"Python"},"decision":"pending -> confirmed","delete":204,"after_delete":404}
```

The worker logged `extraction_job_transition` at 17:46:23 and 17:46:26 UTC. The script checked job replay, unchanged profile before review, inclusion after confirmation and removal after deletion. Final SQL counts: uploads 0, claims 0, extraction jobs 0, pending file deletes 0, sessions 0. The private volume contained zero files. Temporary login, PostgreSQL and Redis test containers were stopped. Main Compose services remained running.

## Checks

| Check | Evidence |
|---|---|
| Alembic | Upgraded local `002_runtime` through `003_resume` to `004_resume_sections (head)`. A fresh dedicated PostgreSQL/pgvector database also ran the staged migration suite. |
| Backend | `python -m uv run --locked pytest -q --tb=short` with disposable PostgreSQL and Redis: **45 passed, zero skipped**, 34.98 s. One existing Starlette TestClient HTTPX deprecation warning. Ruff passed on source, tests and Phase 3 revisions. Strict mypy passed on 44 source files. Locked sync check passed. |
| Profile and isolation | Version conflicts, normalization, missing vs unknown, claim decisions, explicit guest selection, CSRF, second-user read/write/delete denial, object isolation, checksums, tampering, expiry, source deletion, workspace clearing, pending-job deletion and storage retry passed. |
| Documents | PDF, multipart TXT, raw TXT and JSON paste exercised. Tests cover encrypted, corrupt, active-content and textless PDF, invalid encoding, signature mismatch, empty text, page and byte limits and parser timeout. |
| Extraction | Dictionary spans, aliases, labeled sections, pending review and duplicate jobs passed. Mock transport tested consent, data minimization, wrong spans, unsupported quotes, malformed JSON and provider timeout. No live LLM call. Training fixtures read 30 existing example labels from `train.labels.jsonl` after checking frozen hashes and membership. No held-out tuning, training or test-set scoring. |
| Frontend and services | Regenerated TypeScript declarations from running OpenAPI; npm lint, typecheck and production build passed. `python scripts/smoke.py` returned 200 for liveness, readiness and web shell. `GET /api/v1/demo/profile?synthetic=true` returned a synthetic profile with no confirmed skills. |

The developer demonstration is an API script. No resume UI, OCR, live provider verification, hosted data handling, account-wide erasure or recommendation model is claimed.
