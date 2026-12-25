# Company review data card

## Source and scope

All records are fictional generator output (`synthetic-v1`, seed 27041), under
`LicenseRef-CareerLens-Synthetic-Internal`. The 20 fictional companies have 25
reviews each (500 total), with generated dates from 2016 through 2025. These records do not
describe real employers or people. No external review source is currently
ingested. The database stores source URI, license, attribution, version, and date
with each review.

## Labels and analysis

Review sentiment labels are weak fixture labels inferred from generator terms:
`clear` → positive, `confusing` → negative, `routine` → neutral. They are not
human judgments. `tfidf-logreg-v1` uses word and bigram TF-IDF and balanced
logistic regression. The reproducible evaluation uses the frozen time partition
(train before 2022; validation 2022–2023); the 2024+ test partition is reserved.
Run `cd backend && uv run python scripts/evaluate_company_sentiment.py` for
class counts and grouped metrics. Scores measure recovery of generator rules,
not sentiment quality on real reviews.

The transformer candidate is `distilbert/distilbert-base-uncased-finetuned-sst-2-english`
at revision `714eb0fa89d2f80546fda750413ed43d93601a13`, Apache-2.0, trained on
SST-2/GLUE. Its binary positive/negative output cannot represent neutral. It is
therefore unsuitable for the three-class catalog without a documented neutral
policy and was not promoted to serving. No transformer execution metrics are
claimed.

## Themes, uncertainty, and review

Themes are top class-associated TF-IDF terms, with matching review excerpts
returned as evidence. This is an exploratory label association, not a validated
topic model. Human coherence rubric: (1) terms describe one recognizable topic,
(2) excerpts support every term, (3) no unrelated topic is mixed in, and (4)
the theme remains interpretable without the sentiment label. Reviewers score
each item 0–2 and record disagreements; no human rubric run is claimed yet.
Theme output is suppressed below 10 matching reviews. Counts, date range, source
scope, and per-excerpt provenance accompany results. No employer rating is
computed.

## Limitations and withdrawal

Synthetic repetitive language, balanced generated labels, and small groups do
not represent real employee experience, languages, industries, or sampling
bias. Admin withdrawal marks the review withdrawn and invalidates stored insight
rows. Refresh requests are durably queued for analysis processing.
