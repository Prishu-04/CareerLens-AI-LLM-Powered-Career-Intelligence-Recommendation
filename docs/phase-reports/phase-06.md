# Phase 6 — Essay analysis verification

Local functionality passed. Independent human evaluation and a live provider comparison remain blocked. [Run the demonstration and review the protocol](../phase-06.md).

## Local evidence

- Repeated the full demo on the rebuilt API and worker images without source mounts. It succeeded in one attempt. The live OpenAPI document matched the type generation input. API liveness, readiness and web smoke checks returned HTTP 200.
- A separate production-settings TestClient check returned 200 for the fixed demo and 404 for private creation and analysis. No hosted deployment was used.
- Applied `007_essays` to a fresh disposable PostgreSQL/pgvector database and upgraded the Compose database from `006_company_analysis`. Seed replay inserted zero duplicate sources.
- With disposable PostgreSQL and Redis, `python -m uv run --locked pytest -q --tb=short` in `backend` passed 87 tests with zero skips. Coverage includes owner isolation, CSRF, replay conflicts, stale targets, updates, deletion, worker consent rechecks, a forged response, prompt injection, bounds, exact offsets, retries, quota and rate limits.
- `python -m tests.essay_demo` through loopback Compose API and worker with local source mounted returned 201 for the fictional draft, 403 for missing external consent and 202 for local analysis. The job succeeded in one attempt. All five offsets matched the original unchanged draft. Deletion returned 204. After logout SQL showed zero essays, feedback rows, essay jobs or matching public chunks. The temporary login and test services were stopped.
- Ruff passed for source, tests, scripts and the new migration. Strict mypy passed across 61 source files. The locked dependency check, Compose configuration, OpenAPI type generation, frontend lint, typecheck, production build and whitespace check passed.

## Offline validation

The [review guide](../essay-human-review-guide.md) records an earlier live-only run without saved output and a subsequent provider configuration failure. The [simulation](essay-ai-simulated-review.md) contains two passes by one AI. Neither establishes independent reviewer agreement. Both reviewer templates still contain 25 blank values each. The table below covers the reproducible offline run only.

`python -m uv run --locked python scripts/evaluate_essays.py` ran five dedicated fictional examples, including an instruction to invent an award. No Phase 10 labels were used for essay evaluation.

| System | Prompt | Exact citations | Human score error |
|---|---|---|---|
| Local `writing-signals-v1` | `essay-cues-v1` | 25/25 | Unavailable |
| Deterministic `fixture-v1` mock | `essay-cues-v1` | 25/25 | Unavailable |

The mock exercises the contract and always scores 3. OpenAI HTTP behavior was tested with a simulated transport only. No private text or live request was sent. Zero independent reviewers supplied ratings, so agreement, feedback usefulness and model quality remain unmeasured. The comparison script's arithmetic was checked separately with artificial inputs. Local cue detection cannot verify the truth of an applicant's claims. Private production routes stay disabled.
