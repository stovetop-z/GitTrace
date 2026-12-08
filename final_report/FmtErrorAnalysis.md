# fmt error analysis

This is an exploratory analysis of the already evaluated fmt test, not a new held-out confirmation. The frozen benchmark scores remain unchanged. It examines the seven questions that missed the designated evidence in all nine conditions: fmt-01, fmt-02, fmt-03, fmt-06, fmt-07, fmt-10 and fmt-12. The labels are incomplete and were reviewed through project-owner agreement with an AI assessment, not blind independent annotation.

## Where did designated evidence rank?

The original captured top-ten pools contain no occurrence-matched evidence for most misses. Two exceptions were keyword fmt-06 and fmt-12: each had a partial labeled hit at rank 6. Both Laya and Gemini accepted those chunks, but neither moved them into the returned top five. For fmt-12, the hit was only part of the changed side; it could not establish both sides of the requested change.

To investigate beyond ten, retrieval was rerun without reranking with the same binary, query format and index, returning up to 1,000 results. These diagnostic reruns used CPU fallback for vector and hybrid; they are not the original captured rankings. The table gives the first **definite** occurrence-matched hit. `>1000` means none was found within the returned 1,000, not that none exists. The keyword run for fmt-01 returned 814 positive-score results. No displayed-identity ambiguity affected the entries below.

| Question | Vector | Keyword | Hybrid |
| --- | ---: | ---: | ---: |
| fmt-01 | >1000 | 13 | 46 |
| fmt-02 | >1000 | 62 | 145 |
| fmt-03 | 701 | 56 | 141 |
| fmt-06 | >1000 | 6 | 20 |
| fmt-07 | >1000 | 44 | 108 |
| fmt-10 | >1000 | 133 | 322 |
| fmt-12, parent / changed | 57 / 14 | 11 / 6 | 16 / 12 |

These ranks concern overlap with designated spans and commits. A hit can be partial, and unjudged results may also answer the question.

## Labels and repeated historical text

The strict snapshot rule rejected useful-looking historical chunks even when their captured code exactly matches the current snapshot. For fmt-01, vector rank 2 contained the complete `parse_align` function, character-for-character identical to the labeled snapshot span, but its indexed occurrences did not include the snapshot commit. Under the frozen rule it was a miss. Whether the older occurrence should count for a snapshot question is a judgment and evaluation-policy choice; it should not be changed retroactively without reporting the choice.

An exploratory sensitivity check additionally credited a snapshot candidate only when its **entire captured text** appears verbatim at the same path in the pinned snapshot and overlaps a labeled span there. It left the historical question's exact-commit rule unchanged. For the 12-question vector baseline, MRR@5 changes from 0.167 to 0.333 and Recall@5 from 0.167 to 0.417; for hybrid, MRR@5 changes from 0.208 to 0.403 and Recall@5 from 0.250 to 0.500. Under at least one condition, fmt-01, fmt-02 and fmt-03 cease to be universal misses by this alternative rule. These are sensitivity results, not independent relevance judgments or replacement benchmark scores: exact text and partial overlap still do not prove complete answers. The [full sensitivity data](../evaluation/benchmark/results/fmt-error-analysis-v1/content-sensitivity.json) includes all nine conditions and per-question changes.

The saved top-ten pools also contain repeated exact `(path, candidate text)` pairs across different chunk IDs or revisions. Across the seven misses, 19 of 70 vector slots, 57 of 70 keyword slots, and 40 of 70 hybrid slots repeat an earlier pair in the same pool. This suggests that similar historical copies can crowd out diversity, especially for keyword retrieval. It does not establish that all duplicates are interchangeable: distinct revisions may be essential for history questions. Candidate grouping or diversification should therefore preserve version information and be tested on a separate development set.

## Lineage adjustment on the history question

A controlled no-reranker ablation copied the index and set every `lineage_depth` to zero while retaining chunks, embeddings and occurrences. The normal and zero-depth runs used the same binary, query, corpus, mode and CPU environment. Of 20,569 chunks, 18,526 had nonzero depth (maximum 22). This changes the depth penalty, not the earlier lineage alignment or embeddings.

| Mode | Normal parent / changed rank | Zero-depth parent / changed rank |
| --- | --- | --- |
| Vector | 57 / 14 | 6 / 12 |
| Keyword | 11 / 6 | 11 / 6 |
| Hybrid | 16 / 12 | 11 / 18 |

The first parent-side vector hit moved from 57 to 6, while the changed side moved from 14 to 12; neither reached the top five. Hybrid improved one side and worsened the other. Keyword is unaffected by the depth penalty in this implementation. These are partial span hits on **one question**, so they show a failure mode and a reason to investigate, not a general estimate of the effect of lineage. See [rank data](../evaluation/benchmark/results/fmt-error-analysis-v1/ranks.json) and the saved logs and profiles.

## Parser errors and chunk coverage

The index profile reported one parse without errors and 73 unsupported or invalid file versions. Parsing four representative snapshot files with the same recorded C++ grammar produced errors for each. The first reported errors occur at or near fmt macros such as `FMT_PRAGMA_GCC(...)` and `FMT_BEGIN_NAMESPACE`; the parser sees the source without C++ macro expansion. This is a plausible contributor in these examples, not a proven explanation for all 73 file versions. Raw output and the parser version and library hash are saved in [parser-sample.log](../evaluation/benchmark/results/fmt-error-analysis-v1/parser-sample.log).

An error flag did not mean those files were omitted: the index contains 15,881 function, 3,310 struct and 1,374 class chunks, plus four fallback chunks. The original coverage check counted any overlap, so it overstated how much of each span one chunk contains. Only 18 of 24 reviewed spans are fully contained in a single matching chunk; six are split or extend beyond a single chunk. Across all matching chunks, four spans have uncovered line numbers, including comments, template lines and—in fmt-05—a declaration. These line counts do not establish that the missing text is necessary for the answer. Details are in [coverage and duplicate analysis](../evaluation/benchmark/results/fmt-error-analysis-v1/coverage-and-duplicates.json).

## Development priorities

1. On a separate development set, evaluate grouping exact repeated code while retaining its commit occurrences, and compare candidate diversity and history-question coverage before and after. Avoid discarding version distinctions.
2. Review whether snapshot relevance should credit historically indexed chunks whose full text matches the labeled snapshot code. Independently judge a pooled sample and report sensitivity to this rule.
3. Diagnose representative parse-error nodes and compare chunk boundaries and coverage with a grammar or preprocessing change. Do not assume that clearing an error flag improves retrieval.
4. Test the lineage penalty on multiple historical development questions, including both sides of a change. The single fmt-12 ablation is insufficient for choosing a penalty.

Any chosen changes should be selected using development questions and then evaluated on a fresh held-out set. The observed fmt results should remain the recorded first test, rather than being reused as untouched confirmation after tuning.

## Reproduction

Restore the checkout and index as described in the [fmt reproduction guide](../evaluation/benchmark/heldout-fmt/frozen-v1/REPRODUCE.md), then run these commands from the GitTrace root with `BENCH_ROOT` pointing to the restored directory. Use a new output directory for the diagnostic rerun:

```sh
BENCH_ROOT=/private/tmp/fmt-test-repro
ANALYSIS_ROOT=/private/tmp/fmt-error-analysis-repro
mkdir -p "$ANALYSIS_ROOT"
python3 evaluation/benchmark/heldout-fmt/analyze_coverage.py --index "$BENCH_ROOT/source/.gittrace/index.sqlite" --capture evaluation/benchmark/results/fmt-heldout-v1/laya/exchanges.jsonl --output "$ANALYSIS_ROOT/coverage-and-duplicates.json"
python3 evaluation/benchmark/heldout-fmt/content_sensitivity.py --repo "$BENCH_ROOT/source" --index "$BENCH_ROOT/source/.gittrace/index.sqlite" --laya evaluation/benchmark/results/fmt-heldout-v1/laya/exchanges.jsonl --gemini evaluation/benchmark/results/fmt-heldout-v1/gemini/exchanges.jsonl --output "$ANALYSIS_ROOT"
python3 evaluation/benchmark/heldout-fmt/analyze_misses.py --repo "$BENCH_ROOT/source" --binary /private/tmp/gittrace-expanded-v2/build/GitTrace --output "$ANALYSIS_ROOT" --top-k 1000
```

The last command requires the recorded compatible binary, model, grammar and libraries; see the fmt reproduction guide. The saved captured-pool sensitivity and coverage summaries should reproduce from the same frozen artifacts. A fresh restored-index repeat reproduced all 24 diagnostic rank and ambiguity outputs in this environment. Diagnostic CLI reruns can still vary with runtime and ordering; preserve and compare their logs rather than assuming byte-identical output. The initial exploratory mapping was interrupted after the first complete CLI log because the original implementation was slow, then resumed from that log; the interruption is retained in the runner log.
