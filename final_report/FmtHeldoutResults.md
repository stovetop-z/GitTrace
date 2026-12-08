# fmt held-out test

This test uses 12 questions authored from fmt source and reviewed by the project owner through agreement with an AI assessment. That review was not blind or independently annotated. The questions were frozen before retrieval and were not used to choose the configurations in this run. The repository is pinned to fmt 11.2.0 and a preserved 100-commit shallow history; the question-independent corpus includes `include/fmt/` and `src/`.

Each retrieval mode supplied the same captured ten-candidate pool to the baseline, Laya and Gemini. The baseline scores the first five; rerankers score up to five accepted candidates. Matching requires a path and line overlap plus an index occurrence at the labeled commit. Each snapshot question has one grouped evidence unit, while the historical question has separate parent and changed-commit units. P@5 divides by five, Recall@5 counts covered units, and MRR@5 is the reciprocal rank of the first partial evidence hit. These grouped-unit recall values differ from the earlier per-span recall definition and should not be compared directly. Unmatched chunks may be unjudged, and partial span overlap does not establish answer correctness.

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

Gemini improves keyword and hybrid MRR over the no-reranker condition in this run and ties it for vector; Laya reduces MRR in all three modes. Laya raises keyword Recall@5 from 0.333 to 0.417 while reducing keyword MRR from 0.215 to 0.153. The 12 questions are too few and the judgments too sparse to establish general superiority.

The historical question (fmt-12) retrieved neither the parent nor changed-commit evidence in the top five under any of the nine conditions, so historical completeness@5 is zero throughout. Both evidence units were present in the index, so this is a retrieval miss under the frozen matching rule, not a missing-index explanation. This one question is not a broad evaluation of lineage.

For example, on fmt-08 the first designated hit was rank 1 for the vector baseline and Gemini, but rank 3 for Laya. On fmt-09 the keyword baseline missed while Gemini returned a designated hit at rank 2. fmt-01, fmt-02, fmt-03, fmt-06, fmt-07, fmt-10 and fmt-12 were misses under every condition. These are evidence-overlap outcomes; unlabeled code may still be useful.

The cold index contained 20,569 chunks from 74 distinct file states across 100 commits. It used CPU fallback and four embedding threads; chunk embedding took 1234.0 seconds and lineage alignment took 29.0 seconds. Tree-sitter reported 1 file versions without syntax errors and 73 unsupported or invalid; partial syntax or fallback chunking still covered all 24 reviewed spans and 13 grouped evidence units. Coverage is overlap, not proof that a single chunk contains each complete span.

The Laya capture had 0 failed exchanges. Gemini had 17 HTTP 502 exchanges following provider 503 high-demand errors; all 36 pools eventually returned successful responses and only those were scored. The original provider SDK transcripts were not captured.

The verifier checked 36 identical candidate pools and recomputed 108 per-question scores. The saved compressed SQLite backup was checked for integrity and compared row by row with the source index. A fresh restoration reproduced coverage, the table and the per-question CSV.

See the [per-question scores](../evaluation/benchmark/results/fmt-heldout-v1/verified/per-question.csv), [coverage details](../evaluation/benchmark/results/fmt-heldout-v1/coverage.json), [frozen rules](../evaluation/benchmark/heldout-fmt/frozen-v1/README.md), and [reproduction commands](../evaluation/benchmark/heldout-fmt/frozen-v1/REPRODUCE.md).


## Follow-up error analysis

A subsequent [error analysis](FmtErrorAnalysis.md) found that strict commit matching rejected some older chunks whose text is identical to the labeled snapshot code. Under an exploratory exact-content sensitivity rule, vector baseline MRR@5 changes from 0.167 to 0.333 and hybrid baseline MRR@5 from 0.208 to 0.403. These are not replacement scores or independent judgments. For the history question, removing the depth penalty moved the first parent-side vector evidence from rank 57 to rank 6, still outside the top five; one question does not establish a general lineage effect.
