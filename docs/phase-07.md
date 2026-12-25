# Phase 7 — Grounded career copilot

The local catalog contains fictional material. Ask for one specific guide, role or review. Answers are single attributed extracts. Unsupported requests abstain. Each question stands alone, so previous turns never enter a new model request.

## Reproduce from PowerShell

Start in the repository root. Use the existing local database env file. The example uses the development template and `CHAT_PROVIDER=mock`. The API and worker mount the pinned encoder from `backend/artifacts/minilm` read-only. If the weights are missing, fetch and verify the approved public files once from `backend` with `python -m uv run --locked python -c "from careerlens.adapters.outbound.minilm import verify,ROOT; verify(ROOT,fetch=True)"`.

```powershell
docker compose --env-file .env.example build api worker
docker compose --env-file .env.example up -d postgres redis
docker compose --env-file .env.example run --rm api uv run --frozen alembic upgrade head
docker compose --env-file .env.example run --rm api uv run --frozen python -m careerlens.ingest
docker compose --env-file .env.example up -d --wait api worker web

$url = 'http://127.0.0.1:8000/api/v1/demo/chat'
foreach ($question in @('Which Mobile guide covers Swift?', 'What is the guaranteed salary for Swift in Mobile?')) {
    $body = @{question=$question; synthetic=$true} | ConvertTo-Json
    Invoke-RestMethod -Method Post -Uri $url -ContentType application/json -Body $body | ConvertTo-Json -Depth 8
}
```

With Compose configured through `.env`, `make ingest` runs the same local database operator command. The CLI accepts only the pinned synthetic snapshot and refuses production. A missing model or failed import leaves the previous publication intact. The first response should cite `Mobile-guide-00` with offsets `[0,73)`. The second should return `abstained`, a null answer and no citations.

## HTTP contract

All paths below use `/api/v1`. Authenticated mutations require a session, matching Origin and CSRF token. Use a different `Idempotency-Key` per new message or ingestion job. Reusing the same key and input replays the result. Conflicting content returns HTTP 409.

| Method and path | Behavior |
|---|---|
| `POST /demo/chat` | Stateless synthetic-only retrieval. Only the rate counter persists. |
| `POST /chat/sessions`, `GET /chat/sessions` | Create a private session or list the caller's IDs. |
| `POST /chat/sessions/{id}/messages`, `POST /messages?session_id={id}` | Send `{"question":"Which Backend role uses Python and FastAPI?"}`. Returns the question, turn ID and verified result. |
| `GET /chat/sessions/{id}` or `GET /chat/sessions/{id}/messages` | Read owned history with fresh citation checks. |
| `DELETE /chat/sessions/{id}` | Cascades to messages and citation references. Other accounts receive 404 even with an admin role. |
| `POST /admin/corpus/import` or `/admin/corpus/reindex` | Local admin only. Accepts exactly `{"version":"synthetic-v1"}` and queues a fenced job. Reindex uses existing active sources. |
| `GET /jobs/{id}`, `GET /admin/jobs`, `GET /admin/corpus/events` | Poll owned work, inspect ingestion states or review versioned publication and withdrawal records. |
| `POST /admin/corpus/{source_id}/withdraw` | Admin only. Excludes the source, advances the cache epoch and invalidates previous answers on read. Test this on an isolated database. Reimport preserves withdrawal. |

The owner and session are checked and locked before retrieval through persistence. PostgreSQL stores the private question, outcome and citation references until deletion. Chat never indexes these rows, resumes, essays or user uploads. The demo and signed-in users search only approved public synthetic sources. No arbitrary URI, private ONE CAREER data, model tools or model-generated links are accepted. Answers use plain text and catalog IDs. The standalone [source renderer](../frontend/lib/copilot-source.ts) uses escaped React children. It can be used by the later UI.

## Retrieval and provider limits

The importer checks a pinned snapshot, schema, license, attribution, lineage, seed, URI, version, dates and hashes. It masks contact patterns, rejects unsafe text, deduplicates normalized passages and embeds batches of up to 32. One transaction publishes all rows and the event. The epoch versions public metadata cache entries. No answer cache is used.

English full-text search and pgvector cosine search each shortlist up to 30 eligible chunks. Reciprocal rank fusion sums `1/(60+rank)` and retains five results. Optional local reranking uses up to ten pairs with a 256-token limit. To enable it, provision an approved single-logit BERT `tokenizer.json` and `model.onnx` in `backend/artifacts/cross-encoder` and set `CHAT_CROSS_ENCODER_SHA256` to the digest of their concatenated bytes in that order. It is disabled by default.

All informative query terms must appear in one title and passage combined. Require a matching category or at least two terms. This conservative English rule misses paraphrases. The only accepted answer equals the complete cited passage. The server checks the ID against the shortlist and verifies the current version, offsets and source again on output. Failures return `abstained` or `unavailable` with a reason. Provider errors never fall back to a fabricated response.

The default `mock:extractive-v1` picks the first supported result. `CHAT_PROVIDER=disabled` disables generation. For approved live processing, configure `CHAT_PROVIDER=openai`, `CHAT_MODEL` and `CHAT_OPENAI_KEY` only on the API. With `consent:true` the question and up to five public passages go to OpenAI with `store=false`. Use only fictional questions for the demo. Limits are 10 requests per minute per student or demo client address, 500 characters per question, a 6,000-byte serialized provider input budget, 512 completion tokens, six seconds per HTTP operation and eight seconds overall for the provider. There are no automatic provider retries.

## Validation

After ingestion run the following from the root. The evaluator forces mock generation and reads only the checksum-pinned validation judgments. It rejects fixture publications.

```powershell
docker compose --env-file .env.example run --rm -v "$($PWD.Path)/backend/scripts:/app/scripts:ro" -v "$($PWD.Path)/backend/data/synthetic-v1/val.labels.jsonl:/app/data/synthetic-v1/val.labels.jsonl:ro" api uv run --frozen python scripts/evaluate_copilot.py
node --test frontend/tests/copilot-source.test.mjs
```

For the integration suite use disposable PostgreSQL with pgvector and a database name ending in `_test`. The tests intentionally replace the index with fixture vectors and exercise withdrawal. Set `DATABASE_URL` and `REDIS_URL` for that isolated environment and run `python -m uv run --locked pytest -q` from `backend`.
