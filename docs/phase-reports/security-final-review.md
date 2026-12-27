# Final security and real-data review

## Status

Local review on 2026-12-27. No production or cloud changes. Core synthetic workflows and suite passed at the reviewed revisions, but important defects remain: résumé claim extraction returns 403, essay analysis did not complete in the browser check, and the last production image scan reported critical findings. Do not call this release-ready or security-clear.

| Check | Evidence |
|---|---|
| Backend suite | 128 integration, unit and architecture tests passed before O*NET pipeline changes. Three occupation pipeline unit tests pass. Rerun the complete suite before merging. |
| Browser suite | 6/6 passed on the historical harness. The trace and failure screenshot options were disabled only in the isolated copy. A later focused browser check verified company compare and occupation browsing but exposed résumé 403 and incomplete essay analysis. |
| Production Compose | Migration replay and core guest smoke passed. Existing raw image scans: backend 2 critical / 15 high; web 2 critical / 5 high. O*NET web rebuild not rescanned yet. |
| Dependencies | npm audit and uv audit reported zero known vulnerabilities. This does not clear container OS packages or establish license rights. |
| Terraform | Seven mock tests, no cloud account apply. No evidence of live protections, alarms, callbacks, backups or cost. |
| Source scanning | Four Gitleaks generic-key matches reviewed as checksums/blank sample configuration, not credentials. No claim about Git history or ignored local files. |
| Browser boundaries | New web proxy limits streaming request bodies and emits CSP/security headers. Occupation route worked at 390, 768 and 1440 CSS pixels with no horizontal overflow or JS errors. One oversized API body received 413. |

## Real dataset

Source: O*NET® 31.1 CSV files, downloaded from the official [O*NET Database](https://www.onetcenter.org/database.html). The database states CC BY 4.0 applies to downloadable files. Attribution and change notice are rendered on `/occupations`; refer to USDOL/ETA and the O*NET® trademark correctly. O*NET did not approve or test CareerLens transformations.

The verified source files are pinned in `backend/scripts/occupations.py` by SHA-256. Eligible importance records: **100,917** across **910** O*NET-SOC occupations and **120** distinct assessment elements; 47,320 abilities, 9,100 essential skills, 22,750 transferable skills and 21,747 nonsuppressed knowledge ratings. Ratings are licensed third-party occupational estimates, not 100,917 job postings, students or independent labels. O*NET's separate related-occupation table supplies weak tier-based relevance judgments.

The canonical CSV and catalog are generated under ignored `backend/artifacts/occupations/`. They are not committed. Run `mingw32-make occupations` from the repo root; the first run downloads the pinned source files and verifies each checksum. It fits IDF, rating scaling and a pairwise logistic coefficient model using train-only occupations, selects/evaluates on prefix-separated partitions, embeds descriptions with the exact pinned MiniLM revision, then atomically writes generated data and metrics. Source occupation prefixes are partitioned into 400 train, 270 validation and 240 test occupations. 159,600 ordered training pairs include 5,229 positives; held-out related-occupation links are not used to fit parameters. `catalog.json` contains 910 licensed derived descriptions, six skill ratings and five model-nearest occupations per code.

| Method | Validation P@5 | Validation R@10 | Validation NDCG@10 | Test P@5 | Test R@10 | Test NDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| Description TF-IDF | .396 | .317 | .406 | .367 | .300 | .390 |
| MiniLM semantic similarity | .593 | .464 | .586 | .573 | .458 | .572 |
| O*NET ratings cosine | .417 | .313 | .413 | .380 | .311 | .410 |
| Train-fitted hybrid | .638 | .505 | .629 | .636 | .524 | .636 |

Each validation/test query is one occupation with at least one primary related link. Gains are relative to O*NET's own relationship tiers, not user feedback or labor-market outcomes. Results include all 270 validation and 240 test occupations. No bootstrap intervals, crosswalk, annual drift or human usefulness study. Family/prefix holdout may share broader occupation taxonomy information; these figures are an initial reproducible baseline, not external validation.

Source bundle: SHA-256 `34cc83255d3b112094f404470b2b122dee955261c56fed4a5fc7271ec3edb9cf`. Generated rating CSV: `acba4524bd206b8a0b28e6b58dd9d11cec0f21b3f3ca8727a93e919211f6e6d5`. Evaluation JSON is committed at `backend/evaluation/occupations-31-1.json`. Current source files and generated catalog remain local/ignored. Rebuild is deterministic with the same source, dependencies and embedding. The report stores generated values; it does not include downloaded records.

The prior `occupations.py` implementation counted only records with `Recommend Suppress == N`; an interim run reported 100,917. That correctly excludes suppressed rows but treated the blank suppression values as excluded by virtue of being blank. Review the upstream scale dictionary before asserting blank always means suppression. The evaluation's “ratings cosine” currently imputes column means from train and standardized ratings. Reproduce before publication. The logged run has no test confidence intervals and should not be used as a hiring claim.

## Current defects and follow-up

1. **Resume extraction:** `/profile` upload succeeds but dictionary extraction is denied with 403. API enforces explicit `consent` for `mode=llm`; current UI checkbox is described as local processing and submits it as the external-provider consent. Split the UI state. `consent:false` must work with `mode=dictionary`; only explicit `consent:true` can permit configured external providers. Add a browser assertion through claim confirmation.
2. **Essay analysis:** Browser-created, consented essay job did not yield analysis. The worker heartbeat reported `essay_enabled=false`. Inspect provider/adapter configuration, feature status and job response. Do not mask with mock success.
3. **Image vulnerabilities:** Final earlier scans remain 2C/15H backend and 2C/5H web. Rebuild after current changes, scan exact images, attach evidence-based VEX per exact image, and block publication on applicable critical findings.
4. **MLflow:** Optional profile exposes unauthenticated tracking server and writable artifact storage bound to loopback. Loopback reduces remote reachability but local processes can upload artifacts and metadata. Remove profile or add authentication, path restrictions, retention and volume protection before multi-user use.
5. **CI/release hardening:** GitHub actions use mutable major tags. Pin actions to reviewed full SHAs and add frontend browser/integration coverage to CI. No deployment run is proven.
6. **History and browser evidence:** Gitleaks current snapshot is not a historical secret scan. The ordinary Playwright suite writes screenshots and retain-on-failure traces. Disable in CI unless reviewed, or publish them only after synthetic data review.

## Next safe verification

1. Fix and retest extraction and essay status.
2. Rerun full lint, mypy, backend tests, npm audit, uv audit, production build, Playwright, O*NET checksum/evaluation replay and a production Compose smoke.
3. Inspect ignored input/output data, refresh raw image scans, run Gitleaks over history, validate the external license obligations, then decide whether to commit source-derived O*NET catalog or keep reproducible local generation.
4. Keep AWS deployment blocked until security findings, privacy review, maintenance owner, account/region/domain, pricing and explicit provisioning/publication approvals are resolved.
