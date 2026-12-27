# Model card: CareerLens ranking v1

## Model and intended use

The serving ranker combines MiniLM semantic similarity, lexical TF-IDF, required/preferred skill coverage and optional interest overlap. It orders eligible roles for exploration and skill-gap review. Its score is relative relevance, never a hiring probability or employment outcome.

## Components and provenance

- Embeddings: `sentence-transformers/all-MiniLM-L6-v2`, pinned revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, local ONNX CPU runtime, dimension 384; files are verified by SHA-256.
- IDF is fitted only on train role documents.
- Semantic baseline and hybrid weights were compared on validation. Hybrid weights were frozen before test evaluation.
- Artifact run SHA-256: `0836e264582e7f9b2bd188fcfa8d56e9c5b737fd84c04c55d9c9b531c312af8f`.
- Learned ranker B2 is not available: independent approved relevance judgments are missing.

## Evaluation

Validation used 20 profile groups. B0, B1 and B3 reached NDCG@10 of 0.915, 1.000 and 1.000 respectively in the [frozen run](../backend/ranking/ranker.json). The semantic baseline and hybrid tie on held-out NDCG. Hybrid coverage is lower by 1 of 60 roles. The experiment provides no evidence of incremental ranking quality over B1.

See [Phase 10 evaluation](evaluation.md) and the immutable [run JSON](../backend/evaluation/phase10-0836e264582e.json). On 20 synthetic test profiles and 600 generated same-family judgments, TF-IDF NDCG@10 was .930 and semantic/hybrid were each 1.000. These fixtures are not independent: relevance is generated from skill overlap. Only `Embedded` and `Streaming` were held out. The values cannot estimate real-user quality.

## Failure modes and safeguards

- Relevance can reward surface skill overlap and miss context, seniority, accessibility or unstated requirements.
- New families and vocabulary may behave differently from the two held-out families.
- Profile interests can be absent; the interest weight is not empirically identified by this dataset.
- A skill gap means “not evidenced in the current profile,” not that a person lacks the skill.
- Constraints and explanations must retain unknown states and evidence references; results must not be presented as probabilities.
- Human relevance judgments, subgroup evaluation and live catalog evaluation remain release blockers.

## Monitoring and version changes

Record artifact, embedding and corpus versions with evaluations. Re-evaluate on independently judged, permissioned data before changing weights or promoting another model. Do not use private user data or test labels for fitting without a reviewed consent and split protocol.
