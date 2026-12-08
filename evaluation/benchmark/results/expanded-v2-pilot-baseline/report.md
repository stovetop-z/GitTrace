# Two-repository retrieval benchmark results

Run date: 2026-12-07
GitTrace revision: `55aa19664c71ab3f481ad680e4e4a0d255b9c7a6`
llama.cpp upstream revision: `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44`
llama.cpp source snapshot revision: `36724776ba535fea35412a51b8441287c8c31725`

Reranking was not run; only local retrieval results are included.

The relevance labels are source-backed evidence spans authored for this benchmark, not independently adjudicated judgments. Reranking uses a ten-candidate pool and displays up to five accepted results. No-reranking displays the top five directly. Query expansion is off.

## Overall metrics

| Mode | Reranking | Questions | Precision@5 | Recall@5 | MRR |
|---|---:|---:|---:|---:|---:|
| vector | No | 18 | 0.033 | 0.167 | 0.083 |
| vector | Yes | Not run | — | — | — |
| keyword | No | 18 | 0.133 | 0.472 | 0.266 |
| keyword | Yes | Not run | — | — | — |
| hybrid | No | 18 | 0.111 | 0.472 | 0.254 |
| hybrid | Yes | Not run | — | — | — |

## gittrace

| Mode | Reranking | Questions | Precision@5 | Recall@5 | MRR |
|---|---:|---:|---:|---:|---:|
| vector | No | 9 | 0.022 | 0.111 | 0.111 |
| vector | Yes | Not run | — | — | — |
| keyword | No | 9 | 0.089 | 0.444 | 0.231 |
| keyword | Yes | Not run | — | — | — |
| hybrid | No | 9 | 0.089 | 0.444 | 0.156 |
| hybrid | Yes | Not run | — | — | — |

## llama_cpp

| Mode | Reranking | Questions | Precision@5 | Recall@5 | MRR |
|---|---:|---:|---:|---:|---:|
| vector | No | 9 | 0.044 | 0.222 | 0.056 |
| vector | Yes | Not run | — | — | — |
| keyword | No | 9 | 0.178 | 0.500 | 0.300 |
| keyword | Yes | Not run | — | — | — |
| hybrid | No | 9 | 0.133 | 0.500 | 0.352 |
| hybrid | Yes | Not run | — | — | — |

## Metric definitions

- Precision@5 divides relevant returned chunks by five, including any unfilled positions after reranking filters candidates.
- Recall@5 counts each labeled evidence span once if any returned chunk overlaps it.
- MRR is the mean reciprocal rank of the first relevant result; a miss contributes zero.
- These metrics evaluate recovery of the designated evidence, not whether a participant can synthesize a correct answer.
- `metrics.json` and the condition logs in `outputs/` retain per-question judgments and full CLI output.
- Any `Not run` reranking rows are intentionally blank; repository snippets were not sent to the external reranker.
