# Phase 6 — Private application essay feedback

Use fictional text locally. Anyone with access to the temporary login shares the demo student. Production exposes only `GET /api/v1/demo/essays`, a fixed, labeled fictional example with local feedback. Private routes remain disabled in production pending storage, retention, provider and privacy review.

## Run the local demonstration

From the repository root in PowerShell, use the same local env file as the existing Compose database. The commands below use the development template.

```powershell
docker compose --env-file .env.example build api worker
docker compose --env-file .env.example up -d postgres redis
docker compose --env-file .env.example run --rm api uv run --frozen alembic upgrade head
docker compose --env-file .env.example run --rm api uv run --frozen python -m careerlens.seed
docker compose --env-file .env.example up -d api worker
docker compose --env-file .env.example run -d --rm --name cl-essay-login -p 127.0.0.1:18006:8000 -e APP_ORIGIN=http://127.0.0.1:18006 -e LOCAL_DEV_IDENTITY_ENABLED=true api
Push-Location backend
try {
    python -m uv run --locked python -m tests.essay_demo
} finally {
    Pop-Location
    docker stop cl-essay-login
}
```

## Student API

Use the session cookie and [mutation headers](phase-02.md#api). Send a fresh `Idempotency-Key` per create or analysis request and reuse it only for retries. Each operation checks ownership, including for admins.

| Request under `/api/v1` | Behavior |
|---|---|
| `POST /essays` | `{"body":"I tested a parser.","role_id":"Backend-role-00"}` creates version 1. The role is optional. Use 1–6000 characters with readable text. |
| `GET /essays` | List the caller's draft IDs, role IDs and versions. |
| `GET /essays/{id}` | Retrieve the draft, stale-role flag and successful results identified by job ID. |
| `PUT /essays/{id}` | Replace using `{"version":1,"body":"I tested 12 files."}`. Include `role_id` to retain a target. Editing increments the version, removes feedback and cancels pending analysis. A stale version returns 409. |
| `POST /essays/{id}/analyze` or `POST /analyze?essay_id={id}` | `{"version":1}` queues local analysis. An explicit `{"version":1,"mode":"openai","consent":true}` authorizes a single job and bounded retries. Missing consent returns 403. The `mock` mode requires the test environment and an injected fixture reviewer. |
| `GET /jobs/{job_id}` | Poll the returned job ID until `succeeded` or `failed`, then read the draft for feedback. A changed or inactive target requires reviewing and saving the draft again. |
| `DELETE /essays/{id}` | Deletes the draft, jobs and feedback transactionally. An in-flight analysis holds the draft lock. Deletion cannot retract a request already sent or erase backups. |

The analysis never modifies or submits a draft. Each dimension gets a 1–5 writing score, a cue-based rationale, an exact student quote with zero-based half-open Unicode offsets, and a separate suggested edit. Quotes are unverified student statements. No credential or employer decision is inferred.

## Privacy and limits

PostgreSQL stores draft text and quoted feedback in owner-scoped rows until deletion or replacement. There is no application-level encryption or automatic draft expiry. The queue contains IDs, consent time, a digest and analysis parameters. The limiter keeps only account IDs and times and prunes old timestamps on subsequent requests. Essay text never enters the public index, Redis or request logs. API responses use `no-store`.

The default local baseline uses English action and outcome terms, numbers, motivation, role vocabulary overlap, sequence and sentence length. It takes the highest signal per dimension. These heuristics can reward incidental numbers, miss synonyms and overlook weaker passages. More than 32 punctuation or newline segments fails with `token_budget`.

External dispatch requires worker-only `ESSAY_PROVIDER_APPROVED=true`, a reviewed pinned `ESSAY_MODEL`, and `ESSAY_OPENAI_KEY`. Leave these disabled until approved. The worker verifies consent again. It reduces text and target to counts and flags locally. Only those cues, the fixed instructions and schema go to OpenAI Chat Completions with `store=false`. Even the cues can disclose writing patterns. The adapter accepts only five bounded scores and existing sentence indices. All excerpts, rationales and suggestions are assembled locally. Provider failures never trigger simulated success.

Five new analyses per student per minute, a conservative 10,000-byte serialized input budget, 512 completion tokens, six-second HTTP operation timeouts and three total attempts bound usage. Transient failures back off for two and four seconds. Quota and malformed responses fail immediately. Mode, configured model and prompt versions accompany saved feedback.

## Validation protocol

From `backend`, run `python -m uv run --locked python scripts/evaluate_essays.py`. The five fictional cases are separate from held-out data. `--packet` prints the drafts and optional role descriptions for independent review. Keep both reviewers blind to each other and to model outputs. Rate specificity, evidence, relevance, structure and clarity separately from 1 (absent), through 3 (partial), to 5 (strong). For untargeted examples assess stated motivation. Record one JSON object per reviewer keyed by case ID with all five lowercase dimension names and integer scores per case.

`--reviewers a.json b.json` measures exact agreement over 25 paired ratings and mean absolute error against the reviewers' mean. Only add `--openai` after approval for an actual provider comparison. The mock always chooses the first segment and score 3. Citation equality checks do not establish usefulness, semantic support or agreement. No holdout labels are used.
