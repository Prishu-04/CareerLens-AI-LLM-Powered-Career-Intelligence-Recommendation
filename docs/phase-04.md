# Phase 4: role relevance and skill gaps

Use the [local setup](../README.md#phase-4-local-quick-start) through migration and seed. Run `make train` (`mingw32-make train` on Windows) from the root with Compose configured. Equivalent commands:

```sh
cd backend
python -m uv run --locked python -m careerlens.train --fetch
cd ..
docker compose run --rm api uv run --frozen python -m careerlens.index_roles
```

The first command downloads missing Apache-2.0 [MiniLM files](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) to ignored `backend/artifacts/minilm`. Omit `--fetch` for offline runs with cached files. SHA-256 checks cover both tokenizer and ONNX model. Serving uses local CPU inference with attention-masked pooling and L2 normalization. No profile text goes to a provider. Compose mounts the weights and ranking directory read-only. Restart the API after replacing weights; reindex after catalog changes.

The [configuration](../backend/ranking/config.json) pins the synthetic manifest, seed, baselines and four hybrid trials. Training verifies the manifest, records, all split ID lists and train/validation judgments before fitting. The local run log `backend/artifacts/runs/<digest>/run.json` and [serving artifact](../backend/ranking/ranker.json) contain identical parameters, encoder hashes, IDF, metrics and selection. Identical runs share a digest (SHA-256 of the canonical serialized `run` object). The serving model ID includes that digest. See [validation results](phase-reports/phase-04.md).

## API

All routes below use `/api/v1`. Example with the normal login-disabled stack:

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$api/roles?q=Python&family=Backend&skill=sql"
$ranking = Invoke-RestMethod "$api/demo/recommendations" -Method Post -ContentType application/json -Body '{"synthetic":true,"limit":5}'
$ranking.results[0]
$id = $ranking.results[0].role.role_id
Invoke-RestMethod "$api/demo/skill-gap?synthetic=true&role_id=$id"
```

- `GET /roles`: public catalog with `q` (English full text), `family`, `company` (ID), `skill` (canonical name, alias or ID), `location`, `work_mode`, `experience`, `offset` and `limit` (1–50). `GET /roles/{role_id}` returns the published role, source ID/version/URI, canonical skill requirements and evidence. Unavailable sources are excluded.
- `POST /recommendations` accepts `{"limit":10}` (1–30) with the [student session, Origin and CSRF header](phase-03.md). The server reads the caller's current profile. Each returned role has a persistent `recommendation_id`. `GET /recommendations/{recommendation_id}` returns that item with its original rank and model metadata. Other owners, expired evidence and changed profiles or role cards cannot retrieve stale results.
- `GET /roles/{role_id}/skill-gap` and `GET /skill-gap?role_id=...` use the current caller's profile. A confirmed canonical skill counts once. `self_reported_missing` requires an explicit report. `not_evidenced` includes unverified positives identified separately by `self_reported_only`. No absence is inferred from a resume omission.
- Demo routes use the fixed synthetic `/demo/profile?synthetic=true` fixture and synthetic roles only. No guest profile, ranking or recommendation ID is saved. The demo accepts no arbitrary resume or owner ID.

## Retrieval and interpretation

Explicit location, work mode and experience filters require a known case-insensitive match before scoring. Blank and `any` impose no restriction. The existing seed has no constraint values: responses expose nulls, and specifying a hard filter can exclude all 300 roles. `excluded_by_constraints` counts those exclusions. Experience values are `intern`, `entry`, `mid`, `senior`, `any`.

Confirmed skill names and stated interests form the query. PostgreSQL ranks English full-text matches and computes exact cosine distances over eligible 384-dimensional role vectors. A GIN and cosine HNSW index exist; this small catalog uses complete distance results to check index completeness. Each list contributes up to 60 unique IDs to reciprocal rank fusion (sum of `1/(60 + rank)`, one-based). Score up to 60 fused roles. By default, sort by descending eight-decimal relevance then role ID. Empty retrieval returns `[]`; a profile with no query receives a deterministic zero-score list marked `cold_start`.

The selected hybrid uses 35% nonnegative cosine, 10% TF-IDF cosine, 30% required coverage, 15% preferred coverage and 10% interest token coverage. Missing components are null and their weights redistributed proportionally. Unseen tokens use IDF 1. Missing or incompatible ranking artifacts use fixed keyword/required/preferred/interest weights 40/30/20/10. Encoder failure or incomplete, stale or incompatible vectors disable semantic scoring across the whole query. The optional reranker can change order within the 60-role retrieved shortlist; it cannot add roles or change base feature scores, and it is disabled by default. Check `fallback`, `components`, `contributions`, `gap`, `unknown_constraints` and the cited role before interpreting a result. **Scores express relative relevance only.**
