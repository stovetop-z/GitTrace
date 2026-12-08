# Candidate Judgment Comparison

All 374 distinct question-and-candidate pairs in the matched retrieval pools were reviewed by Codex from the captured candidate text. The review used `direct`, `related`, and `irrelevant` labels with a reason for each; direct and related are positive in the binary comparison below. The review was not blinded to earlier benchmark results and is not an independent human annotation. Historical snippets were judged for usefulness as presented, regardless of their displayed commit. This differs from the snapshot-specific evidence-span rule used for retrieval metrics.

The same pair can appear in multiple retrieval modes. The table counts each of the 540 candidate occurrences, so repeated pairs contribute more than once. Laya and Gemini were evaluated on the same candidate pool in every condition. Agreement is (TP + TN) / 540; a false positive is an accepted candidate labeled irrelevant, and a false negative is a rejected candidate labeled direct or related.

| Reranker | True positive | False positive | False negative | True negative | Agreement | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Laya | 213 | 99 | 124 | 104 | 58.7% | 68.3% | 63.2% |
| Gemini | 208 | 12 | 129 | 191 | 73.9% | 94.5% | 61.7% |

These are agreement with this single Codex review, not measured human agreement. The review used the rerankers’ broad relevance rubric, so contextual labels are subjective; an independent human audit, a blinded second annotator, and agreement analysis would improve the evidence. The candidates and 18 questions are a small, selected sample; these scores do not establish general performance.

For example, on gt-01 Laya marked candidate 347 related, while the review marked its generic interactive query and reranker plumbing irrelevant (a false positive). Gemini marked candidate 57 irrelevant, while the review marked historical lineage inference related context (a false negative).

The [per-occurrence comparison](CandidateJudgmentResults.csv) includes both models’ labels, confidence, outcomes and judgment reasons. The [machine-readable comparison](../evaluation/benchmark/results/candidate-judgment-comparison.json) includes per-question counts. Source judgments are in [the judgments directory](../evaluation/benchmark/judgments/); the original [retrieval results](RetrievalResults.md) and captured responses remain unchanged.

## Per-question counts

| Question | Laya TP / FP / FN / TN | Gemini TP / FP / FN / TN |
| --- | --- | --- |
| gt-01 | 7 / 1 / 12 / 10 | 13 / 1 / 6 / 10 |
| gt-02 | 6 / 7 / 5 / 12 | 7 / 1 / 4 / 18 |
| gt-03 | 14 / 7 / 4 / 5 | 13 / 0 / 5 / 12 |
| gt-04 | 10 / 10 / 5 / 5 | 12 / 1 / 3 / 14 |
| gt-05 | 10 / 4 / 13 / 3 | 15 / 0 / 8 / 7 |
| gt-06 | 3 / 6 / 10 / 11 | 6 / 1 / 7 / 16 |
| gt-07 | 3 / 8 / 16 / 3 | 15 / 1 / 4 / 10 |
| gt-08 | 12 / 5 / 12 / 1 | 14 / 2 / 10 / 4 |
| gt-09 | 9 / 1 / 10 / 10 | 12 / 0 / 7 / 11 |
| llama-01 | 20 / 9 / 0 / 1 | 17 / 0 / 3 / 10 |
| llama-02 | 8 / 3 / 7 / 12 | 10 / 0 / 5 / 15 |
| llama-03 | 10 / 6 / 8 / 6 | 9 / 1 / 9 / 11 |
| llama-04 | 20 / 6 / 2 / 2 | 16 / 0 / 6 / 8 |
| llama-05 | 11 / 0 / 6 / 13 | 4 / 1 / 13 / 12 |
| llama-06 | 19 / 8 / 3 / 0 | 16 / 3 / 6 / 5 |
| llama-07 | 25 / 4 / 1 / 0 | 6 / 0 / 20 / 4 |
| llama-08 | 7 / 11 / 4 / 8 | 10 / 0 / 1 / 19 |
| llama-09 | 19 / 3 / 6 / 2 | 13 / 0 / 12 / 5 |
