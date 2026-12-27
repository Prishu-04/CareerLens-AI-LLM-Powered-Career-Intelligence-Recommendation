# Data card: O*NET 31.1 derived occupation catalog

## Purpose and origin

Real U.S. occupational reference data from the [official O*NET Database](https://www.onetcenter.org/database.html), release 31.1. Source consists of `occupation_data`, `related_occupations`, `essential_skills`, `transferable_skills`, `knowledge` and `abilities`. The licensed download page specifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for these database files. Attribute the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), retain the O*NET® mark, link the license and identify CareerLens changes. USDOL/ETA does not endorse these changes.

## Contents

The source holds 1,016 occupation descriptions. The derived analysis includes **100,917 distinct, nonsuppressed importance ratings** across 910 represented occupations and 120 distinct assessment element IDs:

| Rating family | Records |
|---|---:|
| Abilities | 47,320 |
| Essential skills | 9,100 |
| Transferable skills | 22,750 |
| Knowledge, with suppression flag `N` | 21,747 |

Keep occupation descriptions, importance ratings and related links distinct. Descriptions are source text; these records are not job postings, named employers, applicants, or employment outcomes. Several files contain separate rating levels, suppressed values or blank suppression flags; those are excluded. The pipeline uses importance scale `IM` and requires `Recommend Suppress == N`.

## Transformation and evaluation

Raw rows are CSV-escaped with Python's CSV reader/writer; hashes of each selected source file are locked in `backend/scripts/occupations.py`. The output CSV adds source file/domain, rating date, source attribution and a reproducible code-prefix partition. Suppressed rows and unrelated scales are excluded. Ratings use the public element ID. The browser includes all 100,917 rows in a searchable, paginated table and downloadable CSV, alongside the occupation summary and similarity explorer.

O*NET related-occupation tiers are weak relevance labels: primary long/short = 2; supplemental = 1. Fit TF-IDF vocabulary, scaling statistics and a balanced logistic pair scorer on pairs whose two occupations are in the 400-occupation training partition. Validation and test partitions contain 270 and 240 occupations respectively, determined by the documented two-digit code-prefix groups. Semantic descriptions are embedded with pinned all-MiniLM-L6-v2. Report Precision@5, Recall@10 and NDCG@10 against these links. This evaluation measures agreement with O*NET relationships, not candidate suitability, user utility or job success.

## Rights, fairness and limits

This route does not require user identity and does not pass private profile content to the model. It has no protected-group data and cannot support fairness or employment-outcome analysis. O*NET occupational means can hide within-occupation variation, geography, seniority, industry, changes over time and individual circumstances. Similar occupations are exploratory links, not career advice or qualification evidence. Do not use this catalog to screen applicants, rank individuals or claim vacancy demand.

The generated public JSON, public CSV, canonical ratings CSV and run manifest live under ignored `backend/artifacts/occupations/`; they're derived from the pinned, licensed download and are not committed as raw records. Recreate them with `make occupations`. Compose mounts the public folder read-only into the web service. The machine-readable evaluation is tracked at `backend/evaluation/occupations-31-1.json`. Review any redistribution against the upstream terms and attribution guidance. Counts and metrics were regenerated twice and matched byte-for-byte on this host. The complete hashes, protocol and score table are in [the final audit](phase-reports/security-final-review.md#real-dataset).
