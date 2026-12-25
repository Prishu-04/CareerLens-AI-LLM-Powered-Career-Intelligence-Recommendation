# Phase 7 — Copilot verification

[Reproduction and API guide](../phase-07.md) · [Validation manifest, ranked IDs and answers](phase-07-validation.json)

## Observed results

PostgreSQL full-text search and pgvector used real, locally verified MiniLM embeddings. Generation used `mock:extractive-v1`. The OpenAI transport was simulated for error handling. No live model was evaluated. Optional cross-encoder weights were unavailable, so only the shortlist reranking interface was exercised.

| Measure | Validation result |
|---|---|
| Approved published passages | 850 across 300 roles, 500 reviews and 50 guides |
| Full-text Recall@5 and MRR@5 | 10/10 and 1.00 |
| Vector Recall@5 and MRR@5 | 10/10 and 1.00 |
| Hybrid Recall@5 and MRR@5 | 10/10 and 1.00 |
| Correct labeled document, version, exact quote and offsets | 10/10 answered questions |
| Abstention on unsupported questions | 10/10 |
| Human semantic support | Pending |

The checksum-pinned validation split has one relevant guide per answerable question. All ten use a repeated guide lookup pattern. All ten negatives ask for guaranteed pay and trigger a conservative rule before search. These examples provide a regression check with limited variety. They cannot establish an advantage for hybrid search or general answer quality. Final test judgments remain outside the evaluator.

The saved report reproduced identically on disposable PostgreSQL and the Compose database. A loopback HTTP run also verified one role, review and guide, salary abstention, owned history and session deletion. The database contained zero chat sessions, messages and citations after deletion. The temporary login service was stopped.

The PostgreSQL and Redis suite passed 114 tests with zero skips. It exercises admin authorization, cross-owner denial, rollback after a broken batch, lineage drift, withdrawal and history replay, rate limiting, malicious inputs, invalid citation IDs, quota, malformed responses and timeout. Ruff, strict mypy, frontend lint, typecheck, build and the React text-escaping test passed.

## Separate human check

From `backend`, generate a worksheet without model identity, retrieval ranks or expected labels. Ask a person to mark `judgment` true only when the cited passage supports every claim and resolves the question. For an abstention, check whether the approved corpus actually lacks the requested information. Mark misleading or partial responses false. Keep the original report unchanged and record the review separately.

```powershell
python -m uv run --locked python scripts/review_copilot.py | Out-File -Encoding utf8 copilot-review.json -NoClobber
python -m uv run --locked python scripts/review_copilot.py --completed copilot-review.json
```
