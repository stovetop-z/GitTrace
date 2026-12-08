# GitTrace: Algorithmic Evaluation and Ablation Study

## Abstract

GitTrace retrieves syntax-based code chunks from Git history using keyword, vector and hybrid ranking with optional relevance reranking. We evaluate an 18-question GitTrace and llama.cpp pilot, a broader llama.cpp snapshot using the same questions, and a separate 12-question fmt test with 100 commits of shallow history. The study reports Precision@5, Recall@5 and MRR@5, compares Laya and Gemini on matched candidate pools, and examines retrieval and embedding ablations. Gemini improved aggregate keyword and hybrid MRR in the recorded comparisons, while Laya’s effect varied; the fmt historical question missed both designated versions in the top five. An error analysis found strong sensitivity to commit matching and repeated historical code. These are exploratory results from small, incompletely judged collections and do not establish general performance or developer usefulness.

## System and research questions

GitTrace walks Git history, extracts text file versions, parses supported languages with Tree-sitter, chunks source code, embeds chunks through llama.cpp, and saves the index in SQLite. The keyword lane uses normalized BM25-style term scoring; the vector lane ranks embedding similarities with a lineage-depth adjustment; hybrid combines ranks using reciprocal rank fusion (RRF). Laya and Gemini classify retrieved candidates as direct, related or irrelevant; the CLI keeps direct and related candidates. This study asks how these ranking and reranking choices, optional expansion, depth adjustment, query formatting and embedding configurations affect recovery of designated source evidence.

## Benchmark and labels

The original frozen pilot contains 18 questions, nine for GitTrace and nine for llama.cpp, with 19 positive source spans. The GitTrace snapshot uses source revision `43a49a5ab34127612f7926a775636172467c401d`, its reachable history, and an ignore-only benchmark commit `55aa19664c71ab3f481ad680e4e4a0d255b9c7a6`. The llama.cpp snapshot is a one-commit selection of 15 files from upstream `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44`, with snapshot commit `36724776ba535fea35412a51b8441287c8c31725`. Eight selected files contain labeled evidence and seven are nearby distractors. Documentation and evaluation artifacts are filtered to reduce leakage; other exclusions also remove potentially useful code or context. See the [frozen benchmark manifest](../evaluation/benchmark/frozen-v1/README.md) and [labeling audit](../evaluation/benchmark/labeling-audit.md).

The expanded follow-up reuses these questions with a broader llama.cpp snapshot. The separate fmt test adds 12 source-authored questions, including one historical comparison, over 100 shallow-history commits. The project owner reviewed and agreed with an AI assessment of the fmt questions; this was not blinded independent annotation. The fmt test uses commit-aware evidence units rather than the pilot’s per-span recall.

The evidence labels record a path and inclusive line range. A returned chunk matches when its path and lines overlap a positive span and its displayed commit is the snapshot or has an identical file blob at that path. Multiple chunks can each count for precision; each gold span counts at most once for recall. Unmatched chunks are scored as non-relevant but may be unjudged. The broad gt-04 span includes intervening code, so an incidental overlap can count. The labels were authored from source and have not been independently adjudicated.

## Metrics and experimental design

Precision@5 divides the number of matching chunks in the first five positions by five, including empty positions after reranker filtering. Recall@5 is the fraction of designated evidence spans covered at least once in those positions. MRR@5 is the mean reciprocal rank of the first matching result within the first five, with zero for a miss. Pilot scores are macro-averaged over questions, including nine per repository; the fmt test averages its 12 questions and uses grouped evidence units for recall. These are evidence-span recovery measures; they do not measure a user’s ability to answer or exhaustively recover all relevant code.

[BEIR](https://arxiv.org/abs/2104.08663) compares lexical, dense and reranking approaches and motivates BM25 as a retrieval baseline. The hybrid is an internal implementation of [RRF](https://doi.org/10.1145/1571941.1572114), not an independent external system. The [MS MARCO passage task](https://github.com/spacemanidol/MSMARCO/blob/master/Ranking/README.md) uses MRR@10; our MRR@5 is a different cutoff. [CodeSearchNet](https://arxiv.org/abs/1909.09436) and its [challenge evaluation](https://github.com/github/CodeSearchNet/blob/master/BENCHMARK.md) use expert relevance judgments and graded nDCG. A graded measure would be useful after independent judgments are available. [Buckley and Voorhees](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) discuss the effect of incomplete judgments; our sparse labels should not be treated as exhaustive negatives.

For the matched reranking experiment, each query and retrieval mode supplied the same ten candidates to Laya and Gemini; the no-reranking condition scored the first five in that original order. Reranking could return fewer than five accepted candidates. All conditions used the Jina Q4_K_M model, instructed queries and no query expansion. The saved Laya and Gemini pools match the Laya baseline pools by candidate and order. The no-reranker ablations were run separately under CPU fallback; they must be compared against their own baselines.

## Retrieval and reranking results

Each cell reports P@5 / Recall@5 / MRR@5. Repository rows use nine questions; overall uses all 18. Values come from the saved matched runs; [per-question results](RetrievalResultsPerQuestion.csv) and [raw results](RetrievalResults.md) provide the detailed rankings.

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

Gemini improved the three overall metrics in every retrieval lane in this run. Laya improved aggregate vector scores but reduced keyword and hybrid scores. These comparisons do not show that either reranker is generally better: the fixed candidate pool, sparse span labels, and question selection affect the result. The recorded Gemini 502 fallback for llama-04 was replaced by a successful retry. One complete GitTrace keyword Gemini CLI log was overwritten during an interrupted resume; its captured requests, normalized responses and scored results remain available.

## Expanded-corpus follow-up

A follow-up used the same frozen 18 questions with clean-built indexes and a broader llama.cpp snapshot. The snapshot contains 335 source and header files, but the inherited `models/` ignore rule excludes `src/models/`, leaving 179 files with indexed chunks. It remains a single-commit corpus; source-authored labels are incomplete, and the questions are not held out.

For each question and retrieval mode, the baseline and both rerankers used the same captured ten-candidate pool. The baseline scored its first five; Laya and Gemini scored their accepted results. The verifier checked 54 matching pools and recomputed 162 per-question scores. Values below are overall P@5 / Recall@5 / MRR@5.

| Repository | Mode | Condition | P@5 | Recall@5 | MRR@5 |
| --- | --- | --- | ---: | ---: | ---: |
| overall | vector | none | 0.011 | 0.056 | 0.056 |
| overall | vector | laya | 0.011 | 0.056 | 0.011 |
| overall | vector | gemini | 0.022 | 0.111 | 0.111 |
| overall | keyword | none | 0.122 | 0.417 | 0.227 |
| overall | keyword | laya | 0.078 | 0.361 | 0.138 |
| overall | keyword | gemini | 0.189 | 0.611 | 0.528 |
| overall | hybrid | none | 0.078 | 0.361 | 0.182 |
| overall | hybrid | laya | 0.067 | 0.194 | 0.083 |
| overall | hybrid | gemini | 0.167 | 0.528 | 0.556 |

Gemini improved aggregate MRR over the no-reranker condition in each mode; Laya reduced it in each mode. For the nine llama.cpp questions, all vector conditions scored zero on all three span-based metrics. The results do not establish that unmatched chunks are irrelevant. The no-reranker pilot and expanded scores also declined in all modes, but the pilot used a restored earlier index and separate retrieval invocations can reorder candidates, so the comparison does not isolate the corpus change.

The expanded cold index used CPU fallback on an Apple M3 with 8 GB memory and four embedding threads; its profile records 8,231 chunks, zero embedding failures, and 958.3 seconds of chunk embedding. One Gemini request returned a temporary 502 after an upstream 503; a successful retry was scored. Both index backups passed integrity and row-by-row checks. The clean build passed two CTest tests. See [expanded results](expanded_evaluation/Results.md), [per-question scores](../evaluation/benchmark/results/expanded-v2-verified/per-question.csv), and the [reproduction guide](../evaluation/benchmark/expanded-v2/README.md).

## fmt held-out repository test

A separate test used 12 source-authored fmt questions that the project owner reviewed by agreeing with an AI assessment; the review was not blinded or independently annotated. The questions were frozen before retrieval. The corpus covers `include/fmt/` and `src/` across 100 preserved shallow-history commits. Each retrieval mode used the same ten candidates for the baseline and both rerankers.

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

Unlike earlier tables, Recall@5 here counts grouped evidence units: one per snapshot question and two for the historical question. A path and line overlap must also have an indexed occurrence at the labeled commit. A partial match does not establish a complete answer, and unmatched chunks may be unjudged. On the historical question, no condition retrieved either designated unit in its top five; both were present in the index.

The cold index contained 20,569 chunks from 74 file states. Tree-sitter reported 73 unsupported or invalid parses; indexed chunks still overlapped all 24 reviewed spans. Embedding used CPU fallback and took 1,234.0 seconds, with no embedding failures. All 36 Laya requests succeeded; 17 Gemini requests encountered temporary failures and were retried successfully. The verifier checked 36 matched pools and 108 question scores, and a restored index reproduced the results. The small, source-authored, non-blindly reviewed question set limits generalization. See [fmt test details](FmtHeldoutResults.md) and [reproduction commands](../evaluation/benchmark/heldout-fmt/frozen-v1/REPRODUCE.md).

## Reranker decision audit

Codex reviewed 374 distinct question-and-candidate pairs using direct, related and irrelevant labels. The review was not blinded to previous results and is not independent human annotation. For the following binary comparison, direct and related are positive; repeated pairs in different retrieval modes count separately, producing 540 candidate occurrences. This contextual relevance criterion differs from snapshot-specific span matching.

| Reranker | TP | FP | FN | TN | Agreement | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Laya | 213 | 99 | 124 | 104 | 58.7% | 68.3% | 63.2% |
| Gemini | 208 | 12 | 129 | 191 | 73.9% | 94.5% | 61.7% |

For example, Laya accepted generic interactive reranker plumbing for gt-01 that the review marked irrelevant, while Gemini rejected lineage-inference context the review marked related. These counts measure agreement with one AI reviewer, not with humans. The [judgment report](CandidateJudgments.md) and [per-occurrence CSV](CandidateJudgmentResults.csv) contain the labels and reasons. Laya warned that some confidence temperatures were clamped; affected confidence values are uncalibrated.

## Controlled ablations

Each comparison uses paired questions and holds the other settings fixed within that run. Query expansion adds weighted lexical synonyms. To ablate lineage decay, a copy of each index had its lineage depths set to zero while preserving chunks and embeddings; this does not remove or independently evaluate lineage alignment. Raw versus instructed format changes only the query embedding input. The table includes the two single-lane comparisons for context.

| Comparison (treatment minus baseline) | P@5 before → after | Recall@5 before → after | MRR@5 before → after | MRR Δ [95% interval] | Improved / tied / worse |
| --- | --- | --- | --- | --- | --- |
| keyword: expansion on - off | 0.133 → 0.133 | 0.472 → 0.472 | 0.266 → 0.266 | +0.000 [+0.000, +0.000] | 0 / 18 / 0 |
| hybrid: expansion on - off | 0.111 → 0.111 | 0.472 → 0.472 | 0.254 → 0.254 | +0.000 [+0.000, +0.000] | 0 / 18 / 0 |
| vector: zero depth - normal depth | 0.033 → 0.067 | 0.167 → 0.333 | 0.083 → 0.119 | +0.036 [-0.106, +0.181] | 3 / 14 / 1 |
| hybrid: zero depth - normal depth | 0.111 → 0.111 | 0.472 → 0.472 | 0.254 → 0.326 | +0.072 [-0.067, +0.250] | 2 / 13 / 3 |
| vector: raw query - instructed query | 0.033 → 0.156 | 0.167 → 0.417 | 0.083 → 0.303 | +0.219 [+0.067, +0.397] | 7 / 10 / 1 |
| keyword - vector | 0.033 → 0.133 | 0.167 → 0.472 | 0.083 → 0.266 | +0.182 [-0.003, +0.372] | 8 / 8 / 2 |
| hybrid - keyword | 0.133 → 0.111 | 0.472 → 0.472 | 0.266 → 0.254 | -0.012 [-0.187, +0.148] | 6 / 7 / 5 |

Intervals are exploratory 95% percentile intervals from 5,000 paired question resamples, stratified by repository (nine questions per repository, seed 20261207). They do not account for repository selection, label error, tuning, correlated topics or multiple comparisons. Small-topic evaluation can make statistical comparisons unstable ([Smucker et al.](https://ciir-publications.cs.umass.edu/getpdf.php?id=885)); these intervals are not conclusive significance claims. [Paired per-question data](../evaluation/benchmark/results/frozen-v1-ablations/paired-per-question.csv) and [all three-metric intervals](../evaluation/benchmark/results/frozen-v1-ablations/paired-analysis.json) are preserved.

- **Expansion:** no P@5, Recall@5 or MRR@5 changed for any question, although some top-ten rankings changed. This does not establish that expansion is ineffective elsewhere.
- **Lineage decay:** removing decay improved vector MRR on three questions and worsened one. For gt-01, the designated evidence moved from a miss to rank 1; for gt-08, it moved from rank 1 to rank 5. Hybrid also changed in both directions. All llama.cpp depths were zero in the single-commit snapshot, so that repository does not test decay.
- **Query format:** raw Jina queries improved vector MRR on seven questions and worsened one relative to the instructed wrapper. For llama-02, the first matching result moved from outside the top five to rank 1; for llama-08, it fell from rank 4 to outside the top five. This is not a held-out model-selection experiment.
- **Reranking:** Laya hybrid turned gt-07 and gt-08 into misses while improving llama-09 from rank 3 to rank 2. The 18-query sample and incomplete qrels constrain conclusions about causes and generalization.

## Embedding configurations and cost

The model comparison uses the nine GitTrace questions, the same C++ binary, snapshot, vector mode, instructed queries and no reranker. The two cold indexes contain the same 417 chunks according to a digest of paths, commits, line ranges, syntax information and text. It compares whole configurations: the GGUF models differ in architecture, quantization and native pooling; their inferred nonzero lineage depths also differ (207 Jina chunks versus 198 BGE chunks). The llama.cpp model comparison remains unfinished.

| Model | P@5 | Recall@5 | MRR@5 | Chunk embedding | Cold run wall time | Median query |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jina code Q4_K_M | 0.022 | 0.111 | 0.111 | 38.85 s | 40.03 s | 25.1 ms |
| BGE-Code-v1 Q8_0 | 0.156 | 0.556 | 0.337 | 436.42 s | 446.83 s | 213.1 ms |

BGE improved MRR on 4 questions, tied on 5, and worsened on 0; the difference was +0.226 with an exploratory paired-bootstrap interval [0.044, 0.467] over nine questions. Its chunk embedding took 11.2 times as long. The common instruction wrapper may favor models differently, and model-dependent alignment is a confound. [Per-question model results](../evaluation/benchmark/results/frozen-v1-model-ablation/per-question.csv), profiles and [backend evidence](../evaluation/benchmark/results/frozen-v1-model-ablation/backend-evidence.txt) are saved.

The host was a MacBook Air with Apple M3, eight CPU cores, a ten-core GPU, 8 GB memory and macOS 27.2.1. The two model loads first attempted Metal, then fell back to CPU after command-queue creation failed; the successful loads reported zero GPU layers and four embedding threads. Each cold profile reports 54 unique file versions, 42 parsed files, 12 failed files and zero embedding failures. The failures limit the evaluated corpus. The earlier reranker runs reported automatic device selection; their actual GPU allocation was not verified. Gemini timing included an intentional eight-second delay before each candidate batch, so its latency is not a clean comparison with local Laya.

## fmt error-analysis follow-up

The [fmt error analysis](FmtErrorAnalysis.md) inspected the seven questions missed under every original condition. A strict snapshot-commit match rejected some older chunks containing exactly the same text as the labeled snapshot code. Under an exploratory exact-content sensitivity rule, vector baseline MRR@5 changes from 0.167 to 0.333 and hybrid baseline MRR@5 from 0.208 to 0.403. These are sensitivity results, not replacement scores or independent judgments. Exact repeated path-and-text pairs also occupied 57 of 70 keyword candidate slots across the seven misses.

For the historical question, setting lineage depth to zero moved the first parent-side vector evidence from rank 57 to rank 6; the changed side moved from 14 to 12. Neither was in the top five, and hybrid moved the two sides in opposite directions. This is one exploratory question, not a general estimate. Representative parser errors occurred at or near unexpanded fmt macros; only 18 of 24 evidence spans fit entirely within a single matching chunk. The first fmt results remain the recorded test and should not be treated as untouched confirmation after tuning.

## Limitations and interpretation

The collections are small and selected: the pilot has 18 questions, and the fmt test has 12. Questions and evidence were authored from source; judgments are incomplete. The pilot candidate review was conducted by Codex, and the project owner’s fmt review agreed with an AI assessment rather than independently annotating candidates. The pilot llama.cpp snapshot was selected around answer-bearing files and has no history; the expanded snapshot excludes `src/models/`, and the GitTrace corpus filters documentation and evaluation artifacts. The fmt corpus contains only 100 shallow-history commits and one historical question. The fmt questions were frozen before their first retrieval run, but subsequent error analysis used those results, so they are not untouched confirmation for future tuning. Results depend on chunk boundaries, repeated historical content, corpus selection, relevance matching and model input formatting. The model comparison conflates architecture, quantization, pooling and model-dependent lineage alignment. The study does not establish answer correctness, developer usefulness, external validity or full-repository llama.cpp performance.

## Reproducibility and artifact integrity

The benchmark and scored outputs are retained under [evaluation/benchmark](../evaluation/benchmark/). Exact captured Laya and Gemini service requests and normalized responses, profiles, configurations, failure and retry records, and model ablation outputs are preserved. Raw provider SDK transcripts were not captured. The [preserved executable and indexes](../evaluation/benchmark/results/frozen-v1-preserved/) include source snippets and vectors and should be treated as local data. SQLite backups were checked row by row against the indexes used; their file checksums differ from the originals because they are backups. The executable identifies itself as `0.1.0+43a49a5ab341-dirty`, while a later recorded source reference was `89d52a71f372d3d6316ddafcf274c3d073b9a891`. Its exact dirty build-time source was not preserved. Its hash and some non-system libraries have been retained, but its absolute runtime paths and system dependencies make the copy platform-specific, not a self-contained reproducible build. The GGUF model files, full source dependencies and exact environment are not embedded; model and executable hashes are recorded. The checksum manifest excludes the pre-existing local change in `GitTrace/chunkdb/retrieval.cpp`; the tracked source revision and the original dirty build state are distinct. A clean rebuild may differ from the original binary, and a fresh Gemini call may produce different results or incur charges.

The saved result verifier recomputed 54 paired candidate pools, 216 baseline and reranked question scores, 144 ablation scores, 18 model scores, aggregates and judgment totals. A fresh temporary snapshot and restored-index run reproduced all 16 no-reranker ablation conditions with no per-question metric differences on this host. The commands below are run from the GitTrace root. They reproduce calculations from saved artifacts and, where possible, rerun experiments. They require CMake dependencies, the two local GGUF files, access to both pinned Git objects, compatible grammar checkouts, Python packages for the rerankers, and separate Gemini credentials for the external service. The benchmark scripts refuse to use unexpected snapshot commits. Use new output paths to avoid overwriting preserved runs.

```sh
# Prepare new snapshots (destinations must not already exist).
BENCH_ROOT=/private/tmp/gittrace-report-repro
bash evaluation/benchmark/frozen-v1/prepare_gittrace_snapshot.sh "$PWD" "$BENCH_ROOT/gittrace"
bash evaluation/benchmark/frozen-v1/prepare_llama_snapshot.sh "$PWD/llama.cpp" "$BENCH_ROOT/llama"
# Restore preserved warm indexes. Compatibility is environment-dependent.
mkdir -p "$BENCH_ROOT/gittrace/.gittrace" "$BENCH_ROOT/llama/.gittrace"
cp evaluation/benchmark/results/frozen-v1-preserved/gittrace.sqlite "$BENCH_ROOT/gittrace/.gittrace/index.sqlite"
cp evaluation/benchmark/results/frozen-v1-preserved/llama.sqlite "$BENCH_ROOT/llama/.gittrace/index.sqlite"
# Verify archived artifact checksums and recompute stored tables.
rg -v '  final_report/final_report.md$' evaluation/benchmark/results/frozen-v1-artifacts.sha256 | shasum -a 256 -c -
python3 evaluation/benchmark/verify_report_results.py --gittrace-snapshot "$BENCH_ROOT/gittrace" --llama-snapshot "$BENCH_ROOT/llama"
python3 evaluation/benchmark/analyze_ablations.py
python3 evaluation/benchmark/analyze_model_ablation.py
python3 evaluation/benchmark/compare_candidate_judgments.py
# Re-run the no-reranker ablations on the restored compatible indexes.
python3 evaluation/benchmark/run_ablations.py --gittrace-snapshot "$BENCH_ROOT/gittrace" --llama-snapshot "$BENCH_ROOT/llama" --binary evaluation/benchmark/results/frozen-v1-preserved/GitTrace-macos-arm64 --output "$BENCH_ROOT/ablations"
# Re-run the two GitTrace cold model indexes (BGE is much slower).
python3 evaluation/benchmark/run_model_ablation.py --snapshot "$BENCH_ROOT/gittrace" --binary evaluation/benchmark/results/frozen-v1-preserved/GitTrace-macos-arm64 --output "$BENCH_ROOT/models"
# Check the preserved follow-up inputs, reports and outputs.
shasum -a 256 -c evaluation/benchmark/results/expanded-v2-artifacts.sha256
shasum -a 256 -c evaluation/benchmark/results/fmt-heldout-v1-artifacts.sha256
shasum -a 256 -c evaluation/benchmark/results/fmt-error-analysis-v1-artifacts.sha256
```

The original checksum manifest is checked excluding the report, which was updated with the expanded follow-up. The original pilot report generator overwrites the consolidated Markdown and should be run only after saving a separate copy. The analysis scripts above read the preserved results directories; they do not automatically analyze the newly generated temporary outputs. To reproduce the reranker tables with new inference, start each backend and a capture proxy, then run `run_benchmark.py` against the frozen snapshots as documented in [Reranker reproduction](../evaluation/benchmark/reranker-reproduction.md). Running Gemini sends the selected repository snippets to Google. Original results cannot be regenerated exactly from the incomplete build provenance or from the missing raw provider transcript.

The expanded and fmt runs preserve their own snapshots, indexes, requests, normalized responses, configurations and checksums. Their [expanded reproduction guide](../evaluation/benchmark/expanded-v2/README.md), [fmt reproduction guide](../evaluation/benchmark/heldout-fmt/frozen-v1/REPRODUCE.md), and [error-analysis commands](FmtErrorAnalysis.md) describe how to regenerate their tables. Original provider SDK transcripts were not captured, and hosted Gemini responses may change. Remaining work includes independent candidate judgments, broader corpora and history, the missing llama.cpp embedding comparison, and a fresh confirmation set for any tuned change.
