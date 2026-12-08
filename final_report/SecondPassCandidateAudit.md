# Second-pass candidate audit

This is a **partial AI review**, not an independent human review. Codex had already seen the project and aggregate results; the candidate snippets were reviewed without opening their prior individual labels or reranker decisions, but the process was not blinded overall. It does not replace independent adjudication.

Six questions were selected for this audit (gt-01, gt-04, gt-07, llama-01, llama-04 and llama-07); two distinct candidates per question were sampled with Python's `random.Random('audit20261207' + question_id)` from the captured pool. The question selection was purposive, not a representative random sample. The captured candidate text was assessed using the existing direct / related / irrelevant rubric. Historical snippets were evaluated as displayed; a related historical implementation may differ from the snapshot's behavior. Full judgments, reasons, timestamps and input fingerprints are in [codex-second-pass-sample.json](../evaluation/benchmark/judgments/codex-second-pass-sample.json).

After assigning the labels, the audit compared them with the previous Codex review. Eleven of 12 matched exactly. The exception was gt-01 candidate 30: this audit labeled an older cosine-only search implementation **related** because it gives ranking context, whereas the earlier review labeled it **irrelevant** because it omits the requested lineage adjustment. Neither label makes it direct evidence of the requested adjustment. This disagreement illustrates the subjectivity of broad contextual relevance and the need for a reviewer to decide how much historical context qualifies as related.

Using direct and related as positive, and counting the same pair again when it occurs in another retrieval mode, the 12 pairs correspond to 15 candidate occurrences:

| Reranker | TP | FP | FN | TN | Agreement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Laya | 5 | 5 | 2 | 3 | 53.3% |
| Gemini | 5 | 0 | 2 | 8 | 86.7% |

These figures describe only this deliberately small, nonrepresentative sample and should not be generalized or added to the earlier 374-pair evaluation as independent corroboration. The binary comparison differs from the snapshot-specific span rule used for retrieval metrics. Reproduce it with:

```sh
python3 evaluation/benchmark/review_candidates.py --output evaluation/benchmark/judgments/codex-second-pass-sample.json --compare
```

A separate human reviewer who has not seen model decisions or prior labels is still needed. They should review the full pooled set, record uncertainty and disagreements, and, if possible, have a second person independently judge a subset.

## Additional reviewer feedback

The project owner reports that another person reviewed the work and reached the same conclusions. The person's identity, review date, materials and candidates examined, individual judgments, and degree of access to prior conclusions have not been provided. The reviewer's underlying records were not available for verification. This feedback is therefore documented as a reported qualitative agreement; it does not establish independent candidate-level agreement or full-pool coverage.

Quantitatively, **1 of 1 additional reviewers reported by the project owner (100%)** is described as reaching the same overall conclusions. The denominator is one reported person, not the number of candidates or questions. This is a count of reported overall agreement, not a measured candidate-level agreement rate, inter-rater reliability statistic, or estimate of agreement among reviewers generally.
