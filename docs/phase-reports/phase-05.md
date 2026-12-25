# Phase 5 report: company review analysis

## Delivered

- Added a synthetic-only company catalog and review detail, insight, and compare
  routes under `/api/v1/companies`, `/api/v1/insights`, and `/api/v1/compare`.
- Detail and compare accept source URI or source ID, inclusive start/end dates,
  and return matching counts, date range, sentiment distribution, and review
  excerpts with source URI, version, license, and attribution. Theme display is
  suppressed below 10 matching reviews. There is no employer rating.
- Added `tfidf-logreg-v1`, an interpretable TF-IDF/logistic regression analysis,
  a frozen train/validation evaluation script and its generated output, plus a
  data card documenting synthetic labels, limitations, model provenance, and a
  human theme coherence rubric.
- Added forward-only migration `006_company_analysis`, scoped insight metadata,
  review withdrawal with stale invalidation, an admin refresh endpoint, and a
  durable `company_analysis` job handler in the worker.
- The two-class DistilBERT SST-2 candidate is documented as incompatible with
  the required neutral class. No transformer execution metrics are claimed.

## Evidence

- `python -m uv run ruff check src tests scripts`: passed.
- `python -m uv run mypy src/careerlens/company_analysis.py src/careerlens/adapters/inbound/api/v1/companies.py src/careerlens/worker.py`: passed.
- `python -m uv run pytest -q`: 44 passed, 17 skipped. The skipped tests need
  PostgreSQL.
- `python -m uv run python scripts/evaluate_company_sentiment.py`: 300 train,
  100 validation; each class has 102/96/102 train and 34/32/34 validation.
  Macro F1 is 1.0. This only measures recovery of deterministic generator
  labels and is not evidence of real review sentiment performance.

## Blockers and remaining validation

- PostgreSQL was not listening on localhost:5432. Migration application, seeded
  endpoint smoke checks, durable job execution, and database-backed permission,
  withdrawal, and comparison tests could not run here.
- The sentiment model's perfect synthetic validation score is expected from
  explicit generator vocabulary. It should not be presented as a production
  quality estimate.
- A transformer was screened from its published model card and label space but
  not executed. Human theme coherence scoring has a documented rubric but no
  completed annotation set. Those acceptance items remain open.
- The route currently computes filtered analysis at request time; the worker
  writes versioned unfiltered company aggregates. Filter-specific stored
  aggregates and cache selection need PostgreSQL integration validation.

Phase 6 was not started.
