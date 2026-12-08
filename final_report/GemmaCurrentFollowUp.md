# Current-code retrieval with Gemma query sketches

Run date: December 8, 2026. This follow-up evaluates the nine GitTrace questions in the frozen 18-question, two-repository benchmark; the other nine questions concern llama.cpp and are not valid GitTrace labels. The test uses the filtered GitTrace snapshot at `55aa19664c71ab3f481ad680e4e4a0d255b9c7a6`, rather than the evolving project working tree, so the existing evidence spans remain applicable.

Both runs searched the **current working tree** of that same snapshot using hybrid retrieval, raw query formatting, top five results, Jina Q4_K_M embeddings, no expansion and no reranker. The first run used the original questions; the second sent each question to the locally installed Gemma 4 Q4_K_M model and searched its generated sketch. All nine Gemma requests produced text. The second run reused the first run's current-code index of 203 chunks. No repository snippets were sent to Gemma. The model was `hf.co/axteam/gemma-4-E2B-it-GGUF:Q4_K_M`, Ollama listed model ID prefix `a33964c3f8d7`, and Ollama version was `0.40.21`.

| Query input | Questions | Precision@5 | Recall@5 | MRR@5 |
|---|---:|---:|---:|---:|
| Original question | 9 | 0.178 | 0.667 | 0.439 |
| Gemma sketch | 9 | 0.178 | 0.667 | 0.528 |
| Difference, Gemma minus original | 9 | 0.000 | 0.000 | +0.089 |

A result is relevant when its path matches a positive labeled span and its line range overlaps it. Precision@5 divides relevant chunks by five; overlapping chunks may both count. Recall@5 counts each labeled span once, and MRR@5 is the reciprocal of the first matching rank, or zero for a miss. The results are macro-averages over questions. These sparse, source-authored labels are not exhaustive judgments of every returned chunk.

| Question | First labeled result: original | First labeled result: Gemma |
|---|---:|---:|
| gt-01: lineage adjustment | 5 | miss |
| gt-02: ignore rules | 1 | 1 |
| gt-03: history walk exclusions | miss | 4 |
| gt-04: file-state identity | 1 | 1 |
| gt-05: saved index | miss | miss |
| gt-06: atomic index swap | miss | miss |
| gt-07: BM25 | 2 | 1 |
| gt-08: hybrid retrieval | 1 | 1 |
| gt-09: service failure | 4 | 2 |

Gemma improved reciprocal rank for three questions, worsened one, and left five unchanged. The gain is exploratory: nine selected questions are too few to establish a reliable general improvement. Both conditions missed the labeled evidence for gt-05 and gt-06. Gemma's gt-06 sketch invented page-pointer updates and a transaction; its gt-09 sketch described an error state rather than the actual fallback to retrieved results. A sketch is a retrieval aid, not evidence of what the repository does.

The median recorded per-query time was 9.6 ms for original questions and 1,376 ms with Gemma. These are single-run, machine-specific timings; the Gemma condition includes local model generation, while the original condition does not. The original run built the index and the Gemma run reused it, though the reported per-query times exclude startup indexing. The backend reported automatic device selection; actual GPU offload was not verified.

The frozen snapshot is filtered and does not represent the entire live repository. Current-code mode does not search historical versions, even where a question asks about the implementation of historical search. These numbers should not be directly compared with earlier historical-index results: the corpus, index, executable and settings differ. No new independent human relevance judgments or end-user usefulness assessment were performed.

The [metrics and per-question results](../evaluation/benchmark/results/gemma-current-gittrace-v1/metrics.json), [CSV](../evaluation/benchmark/results/gemma-current-gittrace-v1/per-question.csv), full CLI logs, profiles, commands, model and executable hashes, and build-source changes are in the same results directory. The CLI log preserves the generated text, not raw Ollama HTTP transcripts. A fresh model generation can differ.

To repeat, from the project root, with the built executable, Jina model and local Ollama model available:

```sh
bash evaluation/benchmark/frozen-v1/prepare_gittrace_snapshot.sh "$PWD" /private/tmp/gittrace-gemma-repro/gittrace
python3 evaluation/benchmark/run_gemma_current.py --repo-name gittrace \
  --snapshot /private/tmp/gittrace-gemma-repro/gittrace \
  --output /private/tmp/gittrace-gemma-repro/results
```

The output path must not exist. The runner checks the snapshot revision and rejects fallback responses; results may vary with the current executable, grammars, embedding model, Ollama version and stochastic model output.
