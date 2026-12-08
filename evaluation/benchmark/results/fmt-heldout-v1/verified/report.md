# fmt held-out evaluation

Twelve source-authored questions were reviewed through project-owner agreement with an AI assessment, not blinded independent labeling. The C++ corpus spans 100 shallow-history commits. Relevance uses indexed occurrences at the designated commit and overlapping lines. Unmatched candidates may be unjudged. Snapshot questions have one designated evidence unit; the historical question has separate before and after units, and completeness requires both. A match can contain only partial evidence and does not establish answer correctness.

| Mode | Condition | P@5 | Recall@5 | MRR@5 |
| --- | --- | ---: | ---: | ---: |
| vector | none | 0.033 | 0.167 | 0.167 |
| vector | laya | 0.033 | 0.167 | 0.049 |
| vector | gemini | 0.033 | 0.167 | 0.167 |
| keyword | none | 0.100 | 0.333 | 0.215 |
| keyword | laya | 0.083 | 0.417 | 0.153 |
| keyword | gemini | 0.117 | 0.417 | 0.333 |
| hybrid | none | 0.083 | 0.250 | 0.208 |
| hybrid | laya | 0.050 | 0.250 | 0.083 |
| hybrid | gemini | 0.100 | 0.333 | 0.278 |

Each comparison uses the same captured ten candidates; baseline scores its first five. Reranker output scores up to five accepted candidates. P@5 divides by five even when fewer are accepted; MRR is at five. See per-question.csv for historical completeness and individual results.

Verified 36 matched pools and 108 scores. Failed exchanges (not scored): Laya 0, Gemini 17.
