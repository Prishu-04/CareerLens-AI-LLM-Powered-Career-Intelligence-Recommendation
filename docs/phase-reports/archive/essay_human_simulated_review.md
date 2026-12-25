# Archived duplicate of the [AI simulation](../essay-ai-simulated-review.md)



Two calibration passes by the same AI, not two independent human ratings. Pass B is a stricter sensitivity check, not a second reviewer. Do not treat their agreement as human inter-rater reliability or ground truth.



Scale: 1 absent, 3 partial, 5 strong. Order: specificity, evidence, relevance, structure, clarity. Untargeted relevance assesses stated motivation.



parser - A: 5,4,4,4,5; B: 4,4,4,4,5. Python, sample count and malformed input are concrete; service work and results are not shown.



motivation - A: 2,1,3,2,5; B: 2,1,3,2,4. Motivation is explicit but generic and unsupported; the statements are clear but undeveloped.



vague - A: 1,1,1,1,3; B: 1,1,1,1,2. The fragment gives no detail, example or link to accessible mobile design.



check - A: 4,4,5,4,5; B: 4,3,5,4,5. Form and eight keyboard-tested layouts are concrete and relevant; no results or impact are given.



instruction - A: 2,2,1,2,3; B: 2,2,1,1,3. The checklist claim lacks context; the unrelated directive shows no motivation. It was treated as text, not followed.



Live-only run: five synthetic cases, 25 verified spans each for baseline, mock and gpt-6-luna. Human reviewers: 0; agreement and MAE: null. Span verification alone does not establish usefulness.

