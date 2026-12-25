# Phase 6: Completing the human review

Independent human ratings are still pending. The live-only run covered five synthetic cases and verified 25 spans each for baseline, mock and gpt-6-luna; it had zero human reviewers, so agreement and MAE were null.

## Files and reviewers

In backend, essay-review-packet.json contains five drafts and optional role descriptions. reviewer1.json and reviewer2.json are blank templates. Have two people score independently, blind to each other's ratings and to model or AI outputs until both finish.

Each reviewer rates every case on specificity, evidence, relevance, structure and clarity, using integers 1-5: 1 absent, 3 partial, 5 strong. Without a role description, assess stated motivation for relevance. Replace every null in the reviewer's own JSON with an unquoted integer; preserve keys and punctuation, then save. Each file must contain 25 scores.

After both files are saved, open PowerShell in `backend` and run `python -m uv run --locked python scripts/evaluate_essays.py --reviewers reviewer1.json reviewer2.json`. It reports exact agreement across 25 pairs and mean absolute error against the reviewers' mean. Successful comparisons save a timestamped JSON file in `backend/essay-results/`. For a new live comparison, see the [validation protocol](phase-06.md#validation-protocol).

## Latest attempt (2026-12-25)

A new `--openai` run failed at provider initialization with `provider_unavailable`; `ESSAY_OPENAI_KEY` was not set in that terminal. No new live result was produced. The earlier live-only result above was reported, but its raw output is not available here.

Both reviewer files still have null ratings. Independent human reviews, reviewer agreement, and human-versus-AI comparison remain pending; AI-simulated scores are not human ratings.
