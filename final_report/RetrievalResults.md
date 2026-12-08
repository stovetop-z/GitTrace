# Retrieval Results

## Scope and method

The frozen-v1 benchmark contains 18 questions: nine for GitTrace and nine for the curated `llama.cpp` snapshot. All questions were run with vector, keyword, and hybrid retrieval. The comparison uses the Jina Q4_K_M embedding model, instructed query format, no query expansion, and the frozen labels and snapshots described in [Benchmark and Labels](BenchmarkAndLabels.md). Each condition retrieves ten candidates. The baseline scores the original first five; the reranker classifies the same candidates and returns up to five accepted results. All 54 captured candidate lists matched between the Laya and Gemini runs and the corresponding Laya baseline lists, including order and identity.

A retrieved chunk counts as relevant if its path matches a positive evidence span, its lines overlap that span, and its displayed commit is the snapshot or contains the same file blob at that path. GitTrace can display an earlier commit for unchanged snapshot content. Precision@5 divides the number of relevant returned chunks by five, even if fewer than five are returned. Multiple chunks may each count for precision when they overlap the same span. Recall@5 counts each positive span at most once and divides by the number of spans for the question. MRR is the mean reciprocal rank of the first relevant result within the first five; a miss contributes zero. Results are macro-averaged over questions.

Nonmatching chunks are scored as non-relevant for retrieval metrics, but are not necessarily manually judged negatives. The 18 questions, sparse labels and curated corpus constrain what can be concluded. Laya and Gemini classify direct and related evidence as accepted, which is broader than the snapshot-span retrieval metric.

## Results

The table reports Precision@5 / Recall@5 / MRR. Each repository has nine questions; the overall row averages all 18. Per-question results are in [RetrievalResultsPerQuestion.csv](RetrievalResultsPerQuestion.csv), with machine-readable metrics, profiles and captured exchanges in the [Laya results directory](../evaluation/benchmark/results/frozen-v1-laya/) and [Gemini results directory](../evaluation/benchmark/results/frozen-v1-gemini/).

| Corpus | Retrieval | No reranker | Laya | Gemini |
| --- | --- | --- | --- | --- |
| GitTrace | Vector | 0.022 / 0.111 / 0.111 | 0.022 / 0.111 / 0.022 | 0.044 / 0.222 / 0.222 |
| GitTrace | Keyword | 0.089 / 0.444 / 0.231 | 0.044 / 0.222 / 0.111 | 0.178 / 0.667 / 0.556 |
| GitTrace | Hybrid | 0.067 / 0.333 / 0.133 | 0.044 / 0.111 / 0.056 | 0.156 / 0.556 / 0.556 |
| llama.cpp | Vector | 0.044 / 0.222 / 0.065 | 0.067 / 0.333 / 0.189 | 0.089 / 0.444 / 0.444 |
| llama.cpp | Keyword | 0.178 / 0.500 / 0.300 | 0.067 / 0.333 / 0.176 | 0.200 / 0.556 / 0.500 |
| llama.cpp | Hybrid | 0.156 / 0.500 / 0.352 | 0.111 / 0.500 / 0.254 | 0.200 / 0.611 / 0.667 |
| Overall | Vector | 0.033 / 0.167 / 0.088 | 0.044 / 0.222 / 0.106 | 0.067 / 0.333 / 0.333 |
| Overall | Keyword | 0.133 / 0.472 / 0.266 | 0.056 / 0.278 / 0.144 | 0.189 / 0.611 / 0.528 |
| Overall | Hybrid | 0.111 / 0.417 / 0.243 | 0.078 / 0.306 / 0.155 | 0.178 / 0.583 / 0.611 |

On these labels, Laya improves aggregate vector results but reduces aggregate keyword and hybrid results. Gemini improves all three aggregate configurations over their baselines on this run. This small, incompletely judged benchmark does not establish a general ranking of methods.

## Candidate decisions and limitations

The [captured Laya exchanges](../evaluation/benchmark/results/frozen-v1-laya/exchanges-main.jsonl) contain the local service requests and responses, including IDs, snippets, relevance decisions and confidence. Of 540 candidate occurrences, 39 overlap a known positive span at matching snapshot content: Laya accepted 27 and rejected 12. Gemini accepted all 39 positive-span overlaps. The remaining 501 candidate occurrences are unjudged by the frozen span set; accepted unjudged chunks cannot be called false positives. The candidate comparisons for [Laya](../evaluation/benchmark/results/frozen-v1-laya/candidate-label-comparison.json) and [Gemini](../evaluation/benchmark/results/frozen-v1-gemini/candidate-label-comparison.json) record each occurrence. The [Gemini exchanges](../evaluation/benchmark/results/frozen-v1-gemini/exchanges-main.jsonl) preserve the local service requests and normalized responses; raw provider SDK transcripts were not captured. Laya warned at startup that some checkpoint confidence temperatures were invalid and clamped; affected confidence values are uncalibrated.

For a small illustrative manual audit, Codex reviewed the same ten candidates for the first vector question against the direct/related/irrelevant rubric. The [judgments](../evaluation/benchmark/judgments/gt01-vector-pilot.json) are not independent human labels and are not representative of the full benchmark. At the accepted-versus-irrelevant threshold, Laya had 1 true positive, 1 false positive, 2 false negatives, and 6 true negatives; the Gemini pilot had 0 true positives, 0 false positives, 3 false negatives, and 7 true negatives. Each agreed on 7 of 10 labels. This pilot includes historical candidates and judges contextual usefulness, so its criterion differs from snapshot-span retrieval scoring. A complete, independently reviewed candidate-level judgment set is still needed for reliable agreement, false-positive, and false-negative rates.

Codex subsequently reviewed all 374 distinct question-and-candidate pairs across the three retrieval modes. The full [candidate judgment comparison](CandidateJudgments.md) reports agreement and error counts over 540 candidate occurrences. That review is not an independent human evaluation and was not blinded to prior results.

The initial Laya attempt encountered a writer lock while the larger index was still being built and was rerun after indexing. The completed main Laya capture has 54 successful HTTP responses and no fallback results. The cold GitTrace indexing run reported 12 failed files and zero embedding failures; cached profiles do not retain the cold parsing details. One Gemini request returned HTTP 502 because the provider reported temporary high demand (503). The CLI silently fell back, so that result was replaced with a successful retry; both attempts are retained in the [full exchange log](../evaluation/benchmark/results/frozen-v1-gemini/exchanges.jsonl). An initial test request and an interrupted attempt are also retained there but excluded from the main comparison. During recovery, the complete GitTrace keyword reranking CLI log was overwritten by an interrupted resume; its candidate requests, responses and scored results remain saved. The runner now detects fallback even when the warning is redirected to `dev.log`.
