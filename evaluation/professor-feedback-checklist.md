# Algorithmic evaluation checklist

This checklist translates the feedback from Aditya Choudhury and Dr. Toxtli into work for the paper. The goal is to provide enough reproducible evidence to support an algorithmic evaluation without relying on human-study results.

## Benchmark and labels

- [x] Resolve the wording and evidence-span issues identified in the [review of all 18 benchmark questions](benchmark/question-review.md), and confirm the questions and labeled source spans against the pinned revisions.
- [x] Review and document the hand-labeling process, relevance criteria, repository revisions, and evidence spans. Consider additional relevant spans and record judgment limits. See the [audit](benchmark/labeling-audit.md).
- [x] Assess the filtered GitTrace and curated `llama.cpp` snapshots and document their limits in the [audit](benchmark/labeling-audit.md).
- [x] Freeze the questions, labels, and snapshot construction for the main comparison in [frozen-v1](benchmark/frozen-v1/README.md).

## Retrieval results

- [x] Run all questions on both repositories and report Precision@5, Recall@5, and MRR for retrieval without reranking and with each reranker. Report per-repository and overall results, plus per-question results. See [Retrieval Results](../final_report/RetrievalResults.md).
- [x] Specify the relevance matching rule, how multiple relevant chunks and evidence spans are counted, how fewer than five returned results are treated, and whether MRR is calculated over the top five or another cutoff. See [Retrieval Results](../final_report/RetrievalResults.md).
- [x] Keep the candidate pool, corpus, labels, and other settings consistent when comparing reranking conditions. Record failures and distinguish reranker errors or fallback results from successful runs. The report documents the one failed Gemini request and its successful retry.
- [ ] Obtain independent human candidate judgments and compare Laya and Gemini decisions against them, reporting agreement, false positives and false negatives. A [complete Codex-authored candidate review](../final_report/CandidateJudgments.md), service requests, normalized responses and configurations are saved; the review is not a substitute for independent human hand labels. Raw provider SDK transcripts remain unavailable.

## Ablations and analysis

- [x] Identify appropriate metrics and baselines from related algorithmic retrieval papers, cite them, and explain why they fit this task. See [Ablations and Analysis](../final_report/AblationsAndAnalysis.md).
- [x] Compare keyword, vector, and hybrid retrieval under matched conditions. Measure the effect of Laya and Gemini reranking for each relevant retrieval configuration.
- [x] Test feasible contributors with stated hypotheses: expansion, query format, lineage decay, and a GitTrace-only model comparison. The report records model-dependent alignment as a confound and the missing llama.cpp model comparison.
- [x] Report configuration differences, per-question variation, examples, and exploratory paired-bootstrap intervals, with the small-sample limits.
- [x] Record observed indexing and query costs, hardware, model versions, and verified CPU fallback for the cold model runs; the earlier reranker run's GPU allocation remains unverified.

## Paper and reproducibility

- [x] Present the benchmark, metrics, baselines, ablation design, results, and error analysis in the [consolidated report](../final_report/final_report.md).
- [x] Discuss limitations, including the small question set, source-authored and incomplete labels, snapshot selection, and absence of human feedback.
- [x] Preserve the available experimental artifacts, document commands and provenance limitations, and verify the reported results against saved evidence. The [final report](../final_report/final_report.md) records the unavailable provider SDK transcripts, overwritten CLI log, and missing dirty build-time source.
- [ ] For stronger final-paper reproducibility, rerun the main experiments from a clean, recorded commit and preserve the new build provenance and outputs.

Existing starting points include the [benchmark description](benchmark/README.md), [evaluation materials](README.md), and [model comparison status](../README.md#implementation-and-benchmark-status-2026-11-25). Their existence does not by itself establish that the requested evaluation is complete.
