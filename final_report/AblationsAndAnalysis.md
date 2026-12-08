# Ablations and Analysis

## Metrics and baselines

The professor requested Precision@5, Recall@5 and MRR. These measure, respectively, the fraction of five result positions occupied by labeled evidence, the proportion of labeled evidence spans covered, and the rank of the first matching result (here MRR@5). The cutoff matches the five results shown to a reader. As a point of comparison, the [MS MARCO passage-ranking task](https://github.com/spacemanidol/MSMARCO/blob/master/Ranking/README.md) uses MRR@10; this study uses a different cutoff and its scores are not directly comparable.

[BEIR](https://arxiv.org/abs/2104.08663) evaluates lexical, dense and reranking systems and finds BM25 a useful baseline; GitTrace’s BM25-style keyword lane, dense vector lane, and their hybrid provide relevant internal baselines. The hybrid uses [reciprocal rank fusion](https://doi.org/10.1145/1571941.1572114). These are GitTrace’s implementations rather than independently implemented external systems.

[CodeSearchNet](https://arxiv.org/abs/1909.09436) uses expert relevance judgments, and its [challenge evaluation](https://github.com/github/CodeSearchNet/blob/master/BENCHMARK.md) uses nDCG for graded rankings. nDCG@5 would be useful after independent graded candidate judgments are available; the frozen span labels here are binary, sparse and overlapping, so we do not claim to reproduce that benchmark. [Buckley and Voorhees](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) describe limitations of incomplete judgments and propose bpref; calculating it responsibly requires explicit judged negatives, which the frozen span qrels do not provide.

Each metric here measures recovery of designated evidence spans, not user success or factual correctness. Non-overlapping retrieved chunks are scored as non-relevant even when unjudged; multiple returned chunks can match one span. The two repositories and 18 questions are a small, selected sample. See [Benchmark and Labels](BenchmarkAndLabels.md) for snapshot construction and [Retrieval Results](RetrievalResults.md) for per-repository and reranker results.

## Matched retrieval and reranking

The prior matched run used ten candidates per query, then scored the first five without reranking or up to five accepted candidates with Laya or Gemini. Both rerankers saw identical candidate lists. Its per-repository and overall Precision@5, Recall@5, and MRR@5 are in [Retrieval Results](RetrievalResults.md), and per-question results are in [the CSV](RetrievalResultsPerQuestion.csv). The new no-reranker ablations ran under CPU fallback; the previous reranker experiment reported automatic device selection. Compare rerankers to the baseline from their own matched run, not to the new ablation baseline.

## Controlled ablations

The following comparisons change one factor at a time within each matched run. Each value is macro-averaged across 18 questions, nine per repository. For lineage, a copy of each existing SQLite index had every lineage depth set to zero; chunks and embeddings were retained, and all conditions loaded the expected index. This tests score decay with the existing alignment, not the lineage-alignment algorithm itself. The llama.cpp snapshot contains one commit and has no nonzero lineage depth, so it provides no test of decay.

| Comparison (treatment minus baseline) | P@5 before → after | Recall@5 before → after | MRR@5 before → after | MRR Δ, 95% interval | MRR improved / tied / worse |
| --- | --- | --- | --- | --- | --- |
| keyword: expansion on - off | 0.133 → 0.133 | 0.472 → 0.472 | 0.266 → 0.266 | +0.000 [+0.000, +0.000] | 0 / 18 / 0 |
| hybrid: expansion on - off | 0.111 → 0.111 | 0.472 → 0.472 | 0.254 → 0.254 | +0.000 [+0.000, +0.000] | 0 / 18 / 0 |
| vector: zero depth - normal depth | 0.033 → 0.067 | 0.167 → 0.333 | 0.083 → 0.119 | +0.036 [-0.106, +0.181] | 3 / 14 / 1 |
| hybrid: zero depth - normal depth | 0.111 → 0.111 | 0.472 → 0.472 | 0.254 → 0.326 | +0.072 [-0.067, +0.250] | 2 / 13 / 3 |
| vector: raw query - instructed query | 0.033 → 0.156 | 0.167 → 0.417 | 0.083 → 0.303 | +0.219 [+0.067, +0.397] | 7 / 10 / 1 |
| keyword - vector | 0.033 → 0.133 | 0.167 → 0.472 | 0.083 → 0.266 | +0.182 [-0.003, +0.372] | 8 / 8 / 2 |
| hybrid - keyword | 0.133 → 0.111 | 0.472 → 0.472 | 0.266 → 0.254 | -0.012 [-0.187, +0.148] | 6 / 7 / 5 |
| vector: Laya - no reranker | 0.033 → 0.044 | 0.167 → 0.222 | 0.088 → 0.106 | +0.018 [-0.119, +0.173] | 3 / 13 / 2 |
| vector: Gemini - no reranker | 0.033 → 0.067 | 0.167 → 0.333 | 0.088 → 0.333 | +0.245 [+0.093, +0.431] | 5 / 13 / 0 |
| keyword: Laya - no reranker | 0.133 → 0.056 | 0.472 → 0.278 | 0.266 → 0.144 | -0.122 [-0.266, +0.017] | 3 / 9 / 6 |
| keyword: Gemini - no reranker | 0.133 → 0.189 | 0.472 → 0.611 | 0.266 → 0.528 | +0.262 [+0.130, +0.407] | 8 / 10 / 0 |
| hybrid: Laya - no reranker | 0.111 → 0.078 | 0.417 → 0.306 | 0.243 → 0.155 | -0.088 [-0.193, -0.002] | 1 / 12 / 5 |
| hybrid: Gemini - no reranker | 0.111 → 0.178 | 0.417 → 0.583 | 0.243 → 0.611 | +0.369 [+0.194, +0.554] | 9 / 9 / 0 |

The intervals are exploratory 95% percentile intervals from 5,000 paired question resamples, stratified by repository (nine questions resampled within each repository; seed 20261207). They do not account for repository selection, label errors, tuning, or multiple comparisons. They are unstable with so few correlated questions and should not be interpreted as conclusive significance tests. [Smucker et al.](https://ciir-publications.cs.umass.edu/getpdf.php?id=885) discuss how retrieval-test behavior can depend on topic sample size. Full per-question differences and intervals for all three metrics are in [paired analysis](../evaluation/benchmark/results/frozen-v1-ablations/paired-analysis.json) and [per-question CSV](../evaluation/benchmark/results/frozen-v1-ablations/paired-per-question.csv).

- **Expansion hypothesis:** weighted query synonyms improve lexical matching. No P@5, Recall@5, or MRR@5 changed for any question in either expanded lane, although the top-ten ordering changed for gt-03 in keyword and gt-02/gt-03 in hybrid. This does not show the expansion has no effect on other queries.
- **Lineage hypothesis:** penalizing older matched chunks improves current evidence retrieval. In this benchmark setting, removing decay improved vector MRR for gt-01, gt-02 and gt-09 but worsened gt-08; for example, gt-01 moved from a miss to rank 1, while gt-08 moved from rank 1 to rank 5. It also changed hybrid ranks in both directions. The aggregate intervals include zero, and the llama.cpp half is structurally unaffected. The current snapshot-oriented labels cannot independently establish the value of historical search.
- **Query-format hypothesis:** the instruction wrapper improves Jina retrieval. Raw queries instead improved vector MRR on seven questions and worsened one; llama-02 improved from a miss to rank 1, while llama-08 fell from rank 4 to outside the top five. This is exploratory on the same authored question set, not a held-out model selection result.
- **Reranking hypothesis:** either relevance service improves the top five. Gemini improved aggregate metrics in this run; Laya improved vector aggregate MRR but reduced keyword and hybrid aggregate MRR. For hybrid, Laya caused misses on gt-07 and gt-08 while improving llama-09 from rank 3 to rank 2. Sparse evidence spans and an AI-authored, non-blind candidate review limit interpretation of these changes.

For context, vector MRR on GitTrace was 0.111 with instructed queries and normal depth, 0.183 with zero depth, and 0.300 with raw queries. The corresponding llama.cpp values were 0.056, 0.056 and 0.306. With hybrid retrieval, GitTrace MRR changed from 0.156 to 0.300 when depth was zeroed; llama.cpp remained 0.352. Each repository value represents only nine questions.

## Model and cost

**Embedding-model hypothesis:** changing the local GGUF embedding model changes retrieval and cost. Two cold indexes used the same GitTrace snapshot, C++ binary, instructed queries, vector retrieval, ten-candidate pool, no reranker, and five-result scoring. The indexes had the same 417 chunks; a digest of path, commit, lines, syntax information and text matched across models. Both used four CPU threads. This comparison covers only the nine GitTrace questions; the full `llama.cpp` model comparison remains unfinished.

| Model | P@5 | Recall@5 | MRR@5 | Chunk embedding | Cold run wall time | Median query |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jina code Q4_K_M | 0.022 | 0.111 | 0.111 | 38.85 s | 40.03 s | 25.1 ms |
| BGE-Code-v1 Q8_0 | 0.156 | 0.556 | 0.337 | 436.42 s | 446.83 s | 213.1 ms |

BGE had higher measured MRR on four questions and tied on five; its MRR difference was +0.226, with an exploratory paired-bootstrap interval of [0.044, 0.467] over just nine questions. It required about 11.2 times the chunk-embedding time. The model packages differ in architecture, quantization, dimensions and native pooling, and the common instructed wrapper may favor them differently. Model-dependent alignment also produced nonzero lineage depth for 207 Jina chunks versus 198 BGE chunks, so this is a comparison of the complete model configurations, not an isolated effect of the embedding vectors. The model and query-format experiments are on the same authored benchmark, not independent validation. Per-question scores, profiles, hashes, and [matching chunk metadata digests](../evaluation/benchmark/results/frozen-v1-model-ablation/index-metadata.json) are in the [model ablation directory](../evaluation/benchmark/results/frozen-v1-model-ablation/).

The model loads first attempted Metal, but Metal could not create a command queue; the successful fallback loads reported 0/13 GPU layers for Jina and 0/29 for BGE. See the [backend evidence](../evaluation/benchmark/results/frozen-v1-model-ablation/backend-evidence.txt). This establishes CPU fallback for these two runs; actual GPU use in the earlier reranker run is not established.

The host is a MacBook Air with Apple M3, 8 CPU cores (4 performance, 4 efficiency), a 10-core GPU, 8 GB memory and macOS 27.2.1. The new cache-based ablations reported CPU fallback and four embedding threads. The index contains 417 chunks for GitTrace and 2,846 for the curated llama.cpp snapshot. Each saved cold model profile reports 54 unique file versions, 42 parsed files, 12 failed files and zero embedding failures. Those parsing failures limit the evaluated corpus.

For the new warm-index, no-reranker instructed-query conditions, median per-query times across both repositories were 46.4 ms for vector, 12.5 ms for keyword, and 41.8 ms for hybrid. These are single-run summaries including first-query initialization effects, not a controlled latency benchmark.

The prior reranker profiles report automatic device selection, not verified GPU allocation. Their median per-query times across 18 questions were approximately 0.95–0.97 s with local Laya and 21.7–22.1 s with Gemini, depending on retrieval mode; Gemini was deliberately delayed by eight seconds before each of two candidate batches, and one failed request required a retry. These are descriptive measurements, not clean end-to-end speed comparisons: setup, device access, concurrency, model warmup, network latency and artificial pacing differ. Per-run profiles and model/configuration details are linked in [Retrieval Results](RetrievalResults.md).

## Reproduction and remaining work

Run [run_ablations.py](../evaluation/benchmark/run_ablations.py) with the frozen snapshots and populated indexes, then [analyze_ablations.py](../evaluation/benchmark/analyze_ablations.py). [run_model_ablation.py](../evaluation/benchmark/run_model_ablation.py) runs the two cold indexes on GitTrace; [analyze_model_ablation.py](../evaluation/benchmark/analyze_model_ablation.py) produces the paired summary. Raw logs, timings, source index hashes and results are in [frozen-v1-ablations](../evaluation/benchmark/results/frozen-v1-ablations/). For this run, index metadata was captured separately before the temporary indexes were removed; future model runs capture it directly. A matched model comparison on llama.cpp, verified device allocation in future reranker runs, a larger independent benchmark and human-adjudicated candidate labels remain necessary for stronger conclusions.
