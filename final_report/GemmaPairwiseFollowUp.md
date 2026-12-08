# Gemma pairwise chunk comparison

On December 8, 2026, we tested local Gemma 4 on pairs of chunks retrieved by the original-query, current-code hybrid search in the [earlier follow-up](GemmaCurrentFollowUp.md). Each pair contains one chunk overlapping a labeled evidence span and one chunk with no matching positive label. The latter is **unjudged**, not a verified negative. The test used the original user question, not Gemma's generated query sketch.

There were 28 eligible pairs from six GitTrace questions. The other three questions had no labeled chunk in their saved top five, so they produced no eligible pairs. Gemma received each pair twice, with the chunks swapped; it had to choose A, B or tie and provide a short reason. The prompt omitted retrieval ranks and relevance labels. Model settings and full requests, responses, timings, decisions and errors are in the [results directory](../evaluation/benchmark/results/gemma-pairwise-gittrace-v1/).

| Outcome | Pairs |
|---|---:|
| Consistently preferred the labeled-span chunk | 27 |
| Consistently preferred the unjudged chunk | 0 |
| Consistent tie | 0 |
| Changed preference when order was reversed | 1 |
| Service or response errors | 0 |

The original retrieval ranking placed the labeled chunk above the unjudged chunk in 17 of all 28 pairs. On the same 27 pairs where Gemma made a consistent non-tie choice, retrieval placed the labeled chunk first in 17, while Gemma preferred it in 27. This comparison is restricted to the retrieved pool; it is not a measurement of full reranking, Precision@5, Recall@5 or MRR after applying a pairwise sorting algorithm.

These are encouraging examples, not a 100% accuracy claim. The pairs reuse chunks and cover only six selected questions, so they are correlated. A nonmatching chunk may also be relevant, and the original span labels are incomplete. The single order inconsistency shows why one presentation alone is insufficient. A broader, independently judged candidate set and a defined ranking procedure would be needed to evaluate pairwise reranking as a retrieval system.

Use the [Python test](../evaluation/benchmark/test_gemma_pairwise.py) with your own query and two local text files:

```sh
python3 evaluation/benchmark/test_gemma_pairwise.py compare \
  --query "Where is cosine similarity adjusted for lineage depth?" \
  --chunk-a /path/to/first_chunk.txt --chunk-b /path/to/second_chunk.txt \
  --output /tmp/gemma-pair.json
```

It prints and optionally saves both requests and responses. It maps the choices back to the original left and right files and reports `left`, `right`, `tie`, `inconsistent`, or `error`. The default endpoint is local Ollama; `--model` and `--url` can be supplied before the `compare` or `benchmark` subcommand. The query and both snippets are sent to the selected endpoint.

To repeat the benchmark without overwriting the recorded run:

```sh
python3 evaluation/benchmark/test_gemma_pairwise.py benchmark \
  --output /tmp/gittrace-gemma-pairwise-new
```

Use `--max-pairs 3` for a smaller pilot. The output directory must not already exist. Recompute a summary from saved decisions with `summarize --comparisons /path/to/comparisons.jsonl`; a fresh inference run may differ even with temperature zero. The helper checks can be run with `python3 evaluation/benchmark/test_pairwise_helpers.py`.
