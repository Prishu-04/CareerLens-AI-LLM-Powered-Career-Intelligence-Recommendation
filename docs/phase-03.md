# Phase 3 — private profiles and resumes

## Reproduce the synthetic endpoint demo

Use the [local quick start](../README.md#phase-3-local-quick-start) first. Apply Alembic through `004_resume_sections` and seed the skill dictionary. This demo uses a temporary API with the deterministic local student, the regular worker, PostgreSQL and the shared private volume. It never calls an external model. Use a disposable local workspace. The local identity is shared by everyone with access to that listener.

From the repository root in PowerShell with Docker Desktop running:

```powershell
docker compose --env-file .env.example run -d --rm --name cl-resume-login -p 127.0.0.1:18003:8000 -e APP_ORIGIN=http://127.0.0.1:18003 -e LOCAL_DEV_IDENTITY_ENABLED=true api
try {
    docker compose --env-file .env.example logs --tail=5 worker
    python -m uv run --project backend --locked python -m backend.tests.resume_demo
} finally {
    docker stop cl-resume-login
}
```

Use `--env-file .env` instead when the stack uses your own local settings. Wait for API startup before invoking the demo. From `backend/` the equivalent command is `python -m uv run --locked python -m tests.resume_demo`. [The script](../backend/tests/resume_demo.py) checks training fixture hashes, generates TXT and a two-page PDF, logs in, submits each document and replays each job, polls, checks exact spans, confirms the claim, deletes the upload and verifies loss of access. It logs out after the run. It advances the empty profile's version and leaves pseudonymous audit events.

## Endpoint contract

Prefix `/api/v1`. Follow [Phase 2 session rules](phase-02.md#api). Authenticated mutations require both the configured `Origin` and `X-CSRF-Token` from `/me`. The authenticated actor supplies ownership; administrators have no private override. Only the demo permits guests. No raw document download or public object URL exists. See `/docs` on the local API and [generated types](../frontend/lib/api/schema.d.ts).

| Request | Behavior |
|---|---|
| `GET /demo/profile?synthetic=true` | Explicit read-only synthetic profile. Creates no session, upload or persistent profile. |
| `GET /profile` | Preferences, version (initially 1), reports, confirmed skills and confirmed sections. |
| `PUT /profile` | Full replacement, e.g. `{"version":1,"preferences":{"work_mode":"hybrid","interests":["Backend"]},"reports":{"SQL skills":"self_reported","Rust":"missing"}}`. Work mode accepts any, remote, hybrid or onsite; location is optional. Aliases resolve to canonical names. Omitted or explicitly unknown skills are unknown. Missing requires an explicit report. Conflicts with a confirmed skill and stale versions return 409. |
| `POST /uploads` | Requires `Idempotency-Key`. Multipart `file`, raw `application/pdf`, raw UTF-8 `text/plain` or `application/json` with `{"text":"Built a Python prototype"}`. Returns 201 with opaque ID, media type, SHA-256, parsed status, page count, parser version and retention deadline. A changed body or type under the same key returns 409. |
| `GET /uploads/{id}` | Owner-only parse metadata. Expired or inaccessible sources return 404. |
| `POST /uploads/{id}/extract` | New `Idempotency-Key`, optional body `{"mode":"dictionary"}`. Returns 202. Same request/key returns the existing job. Only one active or successful extraction per upload. A failed job can be retried under a new key. |
| `GET /jobs/{id}` | Owner-scoped status and failure. The worker verifies the bytes, parser version and page hash. Claim insertion and fenced success commit together. |
| `GET /uploads/{id}/claims` | Review IDs, pending/confirmed/rejected status, source, kind, literal quote, 1-based page, zero-based half-open Unicode character range, extractor version and applicable skill/taxonomy metadata. |
| `PUT /profile/claims` | `{"version":1,"decisions":{"<claim UUID>":"confirmed"}}`. Accepts confirmed, rejected or pending. Changes commit together. Undo confirmation by moving back to pending or rejected. Reject incorrect suggestions and edit self-reports separately; clients cannot replace source evidence. |
| `DELETE /uploads/{id}` | Purges the owner's source, linked jobs and claims, invalidates derived recommendations if confirmed evidence was removed, and deletes the private file. |
| `DELETE /profile?version=…&confirm=clear-resume-data` | Clears the entire owner's resume workspace, including preferences, reports, all sources and derived rows. Keeps an empty version marker to reject stale edits. The login account and unrelated data remain. |

Only `confirmed_skills` and `confirmed_sections` are eligible extracted evidence for future recommendations. A self-report, explicit absence, and unknown evidence are separate. Version checks protect both editing and review. Extraction neither increments the profile version nor confirms claims. No ranking runs here.

## Parsing and extraction limits

`003_resume` adds upload integrity metadata, skill reports, extraction jobs, review state and a durable pending-deletion table. `004_resume_sections` permits labeled section claims alongside skills. Private files use random UUIDs; filenames are ignored. MIME and signatures, decoding, content and limits are checked before persistence. Maximum file size is 5,000,000 bytes, 20 pages and 200,000 parsed characters. Form feeds separate text pages. A child interpreter runs in a temporary directory with a restricted environment, a seven-second wall timeout and two parser slots per parent process. Linux additionally caps CPU at four seconds and address space at 512 MiB. This is resource isolation, not an OS security sandbox. Use synthetic inputs only.

Rejected files return safe reason codes such as `unsupported_media`, `signature_mismatch`, `invalid_utf8`, `empty_text`, `corrupt_pdf`, `active_pdf`, `encrypted_pdf`, `textless_pdf_no_ocr`, `too_many_pages`, `too_large` or `parse_timeout`. No OCR runs. PDF offsets refer to parser output, not visual coordinates or PDF bytes. Image-only pages contribute no claims. Plain text and PDF text can contain misleading assertions; a match is evidence of a mention only.

The baseline matches the longest whole taxonomy term or alias, case-insensitively. `Project:`, `Education:` and `Experience:` single-line values up to 500 characters are extracted locally. Unlabeled narrative is not interpreted as career history. Maximum 500 suggestions. Each skill must match the actual page, offsets, literal quote and dictionary entry. Duplicate or invalid provider spans reject the entire selection. There are no estimated confidence scores.

## Consent, retention and deletion

* The default is local dictionary extraction. Production uploads are disabled. Use synthetic fixtures only. No actual provider has been approved or contacted. Keep `EXTRACTION_URL`, `EXTRACTION_MODEL` and `EXTRACTION_KEY` blank. Real use requires review of storage isolation, transport, provider policies, region, retention, backup expiry and cost.
* Before any approved external processing, disclose the provider, model revision, purpose and retention terms. The owner must explicitly choose `{"mode":"llm","consent":true}` per job; the job stores the consent time. Selection uses an optional worker-only HTTPS structured chat-completions endpoint. Email and URL tokens are masked before matching. Only matching taxonomy terms with page and offsets are sent; even this subset may reveal skills. Full pages, section text, identity, filenames and free-form context stay local. Deletion cannot retract an already transmitted request. Missing provider or malformed output yields `provider_unavailable` or `invalid_output`; no mock fallback.
* `RETENTION_DAYS` defaults to 30 (1–90). Expired sources immediately stop contributing to profile reads. The running worker sweeps expired sources about once a minute in batches of ten. Confirmed evidence disappears with its source. Preferences and independent self-reports remain until edited or cleared. No private document or evidence enters Redis or the public corpus.
* Deletion returns 204 when file removal finishes, or 202 after logical deletion if storage cleanup needs retry. The worker retries the durable queue. Monitor `pending_object_deletes` after storage outages. A crash between file creation and database commit can leave an unreferenced local file; reconcile the private volume before any hosted use. Local unlink does not erase existing backups. Pseudonymous audit events remain without resume content. Account-wide deletion remains outside this slice.
