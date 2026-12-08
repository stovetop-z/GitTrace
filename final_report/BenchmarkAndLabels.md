# Benchmark and Labels

## Purpose and scope

GitTrace's algorithmic evaluation uses 18 natural-language code-search questions across two repositories: nine about GitTrace and nine about `llama.cpp`. The benchmark is intended to compare retrieval configurations using Precision@5, Recall@5, and mean reciprocal rank (MRR), including comparisons with and without reranking. The frozen benchmark defines the questions and corpus for those comparisons; it does not establish results by itself.

## Questions and hand labels

The questions have 19 positive evidence spans in total. Each label records a repository-relative file path, an inclusive line range, a relevance value, and a rationale. The original labels were authored from source code. All 18 questions and their designated spans were reviewed against the pinned source revisions, and unclear wording and several ranges were revised. A second span was added for the split-model question to cover the helper that generates shard paths as well as the loader's validation logic.

A result is counted as relevant when its path and line range overlap a positive label and its displayed commit is the snapshot or has an identical file blob at that path. GitTrace can display an earlier commit for unchanged snapshot content. The scorer treats relevance values above zero as binary positives. It counts each labeled span at most once for recall, while multiple retrieved chunks can match the same span for precision. Results that do not match a labeled span are counted as non-relevant by the metrics, although they have not necessarily been judged. Broad spans can also produce incidental matches; the GitTrace file-state question has a span covering intervening code between identity construction and reuse.

The original annotation search process was not fully recorded. The subsequent audit checked the designated spans and selectively inspected related references, but it did not exhaustively label all valid answers or independently adjudicate the labels. A separate candidate-level hand-labeled set, including explicit negatives, is needed to compare Laya and Gemini relevance decisions against human judgments.

## Repository snapshots

- **GitTrace:** Source revision `43a49a5ab34127612f7926a775636172467c401d`, with reachable Git history and a synthetic ignore commit that filters documentation, evaluation artifacts, and other configured paths. The frozen snapshot commit is `55aa19664c71ab3f481ad680e4e4a0d255b9c7a6`.
- **llama.cpp:** Source revision `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44`, reduced to a one-commit snapshot of 15 selected source files. Eight files contain labeled evidence and seven are nearby distractors. The frozen snapshot commit is `36724776ba535fea35412a51b8441287c8c31725`.

The GitTrace exclusions reduce benchmark-question leakage but also remove potentially relevant material. The llama.cpp files were selected with knowledge of the labeled answers, reducing the search space; they do not represent the full repository or its history. A broader indexing attempt was previously too slow under CPU fallback, and the two-model comparison remained incomplete. The two corpora also differ in history: GitTrace includes reachable commits, while the curated llama.cpp snapshot has one commit.

The benchmark is therefore a small, author-selected sample. Results should be described as retrieval of designated evidence in these snapshots, not as proof of full-repository performance, answer correctness, human usefulness, or generalization to other repositories.

## Metrics and comparisons

- **Precision@5:** Relevant returned chunks among the first five, divided by five. Positions left empty after reranking count as non-relevant.
- **Recall@5:** The fraction of labeled evidence spans matched at least once in the first five results for a question.
- **MRR:** The mean reciprocal rank of the first relevant result, with zero for a question with no relevant result in the evaluated top five.

Report metrics per repository and across questions. Compare keyword, vector, and hybrid retrieval, with and without each reranker, using matched conditions and recording any failures. Both conditions retrieve ten candidates. The reranker filters and orders them and displays up to five accepted results; the baseline scores the first five in the original order.

See [Retrieval Results](RetrievalResults.md) for the captured reranker runs and their comparison with available labels. A complete, independently reviewed candidate-level judgment set, further ablations, and error analysis are still needed to support the paper's algorithmic claims.

## Frozen version and reproduction

The main comparison uses [frozen-v1](../evaluation/benchmark/frozen-v1/README.md), which preserves the questions, labels, snapshot preparation scripts, checksums, and expected snapshot commit and tree IDs. The benchmark runner reads its frozen question file. Two independent local snapshot constructions produced matching commit IDs, and all 18 questions and 19 spans were checked for valid source paths and line bounds.

The freeze does not fix the executable, embedding model, grammar revisions, or reranker configuration; record those for each experiment. Existing benchmark results predate the frozen questions and labels and must be rerun before being attributed to this version. The original question set is retained for interpreting earlier results.

For the detailed review, judgment limits, and reproduction instructions, see the [question review](../evaluation/benchmark/question-review.md), [labeling and corpus audit](../evaluation/benchmark/labeling-audit.md), and [benchmark README](../evaluation/benchmark/README.md).
