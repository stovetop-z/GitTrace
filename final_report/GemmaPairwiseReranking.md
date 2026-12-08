# Complete-list Gemma pairwise reranking

On December 8, 2026, we reranked the same five original-query hybrid retrieval results for each of the nine GitTrace questions in the frozen benchmark. The corpus was the filtered current-code snapshot `55aa19664c71ab3f481ad680e4e4a0d255b9c7a6`, with the same Jina embeddings and labels as the [current-code follow-up](GemmaCurrentFollowUp.md). This is a fixed-pool comparison; it does not test retrieval of new candidates or changes in candidate filtering.

For each question, Gemma compared every pair of chunks against the original question, once in each order. A consistent preference awarded the winner one point. A consistent tie or order disagreement awarded each chunk half a point. Chunks were sorted by points, with original retrieval rank breaking equal scores. The model did not receive relevance labels. All five chunks were retained. The run reused 28 matching pairs from the [previous pairwise test](GemmaPairwiseFollowUp.md) and made 62 new pair comparisons, for 90 pairs and 180 total order-specific model responses. Across all pairs, 14 were inconsistent across orders and two were ties; there were no unresolved errors.

| Condition | Questions | Precision@5 | Recall@5 | MRR@5 |
|---|---:|---:|---:|---:|
| Original hybrid retrieval | 9 | 0.178 | 0.667 | 0.439 |
| Gemma pairwise reranking | 9 | 0.178 | 0.667 | 0.667 |
| Difference | 9 | 0.000 | 0.000 | +0.228 |

Precision@5 and Recall@5 necessarily remain unchanged because every one of the same five chunks is returned in both conditions. MRR@5 measures the reciprocal rank of the first chunk that overlaps a labeled span. Precision divides the number of matching chunks by five; recall counts each labeled span at most once. All metrics are macro-averaged over the nine questions.

| Question | First labeled result before | First labeled result after |
|---|---:|---:|
| gt-01 | 5 | 1 |
| gt-02 | 1 | 1 |
| gt-03 | miss | miss |
| gt-04 | 1 | 1 |
| gt-05 | miss | miss |
| gt-06 | miss | miss |
| gt-07 | 2 | 1 |
| gt-08 | 1 | 1 |
| gt-09 | 4 | 1 |

The first labeled result improved on three questions and was unchanged on six; none worsened. The three misses cannot be repaired by reordering their existing five candidates. In this run, every question with a labeled top-five chunk had one at rank 1 after reranking. These nine selected questions and incomplete source-authored spans do not establish general effectiveness, answer correctness, or user usefulness. Results can change with model output, the candidate pool, ties and the rule for handling order disagreement. The outcomes are correlated because each question contributes multiple pairs and chunks recur within those pairs.

The procedure requires 20 model calls per five-chunk query. The median sum of the recorded request durations was 24.4 seconds per question, versus 9.6 ms median recorded original retrieval query time in the earlier run. Request durations were collected across the prior and current runs and exclude other orchestration overhead; they are not a controlled latency benchmark. Actual GPU offload was not verified.

The [machine-readable metrics](../evaluation/benchmark/results/gemma-pairwise-rerank-gittrace-v1/metrics.json), [per-question results](../evaluation/benchmark/results/gemma-pairwise-rerank-gittrace-v1/per-question.csv), full requests and responses, configuration, and reuse flags are preserved. Scores were recomputed from the saved decisions, and the baseline and fixed-pool precision and recall were checked against the earlier results.

To repeat from the project root with the local Ollama model available:

```sh
python3 evaluation/benchmark/rerank_gemma_pairwise.py \
  --output /tmp/gittrace-pairwise-reranking-new
```

The new output directory must not already exist. By default the script verifies and reuses matching prior decisions; add `--no-prior` for fresh decisions on all 90 pairs. Fresh results may differ. It checks the label hash, rejects incomplete tournaments, preserves failed request attempts, and does not produce aggregate scores if comparisons still fail after retries. The ranking and scoring checks can be run with `python3 evaluation/benchmark/test_rerank_pairwise.py` and `python3 evaluation/benchmark/test_scoring.py`.
