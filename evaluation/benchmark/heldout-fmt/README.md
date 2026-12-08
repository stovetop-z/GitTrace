# Candidate held-out repository: fmt

[fmt](https://github.com/fmtlib/fmt) is a separate MIT-licensed C++ formatting library. It offers a different codebase and actual revision history, and GitTrace already has a local C++ Tree-sitter grammar. These properties make it a useful third-repository candidate, not proof of representative coverage across projects.

The pinned checkout is upstream release `11.2.0`, commit `40626af88bd7df9a5fb80be7b25ac85b122d6c21`, tree `8c2c445c4fb81ad4d799193ba4bcb2de48af0ee6` (commit date 2025-05-03). It is a **shallow clone with 100 reachable commits**, not the full history. `reachable-commits.txt` records that exact bounded history, and `fmt-shallow-checkout.tar.gz` preserves the checkout including its shallow Git object store. Restoring the archive and running `git fsck --full`, `git rev-parse HEAD HEAD^{tree}`, and `git rev-list --count HEAD` verified the expected identity and count. A history boundary may truncate earlier lineage; no conclusions should extend beyond the captured commits.

## Status: human reviewed, not independently annotated

`questions-draft.jsonl` contains 12 new Codex-authored questions, 11 about the pinned snapshot and one about an explicitly named historical commit and its parent. `proposed-evidence.jsonl` contains separate Codex-authored candidate spans. A subsequent AI proxy review checked all 12, revised two questions and added supporting spans; see [ProxyReview.md](ProxyReview.md). The project owner subsequently reported reviewing and agreeing with the assessment. The reviewed questions and evidence are marked human reviewed based on this overall agreement; no separate per-question labels or independently located spans were provided, and the review was not blinded. The source was consulted while drafting questions, so their source-authored selection is itself a limitation. No blinded independent annotation or exhaustive final benchmark label is asserted. The frozen questions have now been evaluated; do not tune on these results and continue to call them untouched test evidence. See [the results](../../../final_report/FmtHeldoutResults.md).

## Independent review procedure

Give a reviewer the questions and checkout **without sharing `proposed-evidence.jsonl`, any reranker results, or author conclusions**. The reviewer should judge clarity and answerability and locate their own supporting source spans. The program does not enforce reviewer independence; record who reviewed, their relationship to the author and whether they saw prior labels. It validates that reported files, commits and line ranges exist, but it does not decide whether evidence is relevant.

```sh
BENCH_ROOT=/private/tmp/fmt-review
mkdir -p "$BENCH_ROOT"
tar -xzf evaluation/benchmark/heldout-fmt/fmt-shallow-checkout.tar.gz -C "$BENCH_ROOT"
python3 evaluation/benchmark/heldout-fmt/review_questions.py \
  --repo "$BENCH_ROOT/source" --reviewer 'REVIEWER_ID' \
  --output "$BENCH_ROOT/reviewer-judgments.json"
```

The reviewer may accept, revise, reject or skip each question. Accepted and revised questions require at least one independently located span; historical answers should identify both relevant commits and distinguish what was observed from inferred behavior. The script saves incrementally and can resume with the same reviewer and output path. Afterward, compare the reviewer's spans with the proposed ones and adjudicate differences; retain raw judgments and who resolved each difference. Describe the set as *human reviewed through agreement with an AI assessment, not independently or blindly annotated*.

## Before an evaluation

1. Decide a question-independent corpus policy. A reasonable starting point is C++ source under `include/fmt/` and `src/` across the preserved 100-commit history; document all other exclusions and account for GitTrace's ignore rules. Check file and chunk coverage, particularly for the reviewed evidence. Measure indexing cost before committing to the full history.
2. Review and freeze the final questions, labels, corpus policy, history range and matching rules before running retrieval. Reserve these questions from configuration tuning. Pool and independently judge additional candidate results if possible; leave unjudged candidates distinct from confirmed negatives.
3. The test uses a separately specified occurrence-aware historical relevance rule with separate parent and changed-commit units. Its tests and limits are documented in [frozen-v1](frozen-v1/README.md); the older snapshot scorer cannot be substituted.
4. Run matched keyword, vector and hybrid retrieval and reranking using identical candidate pools within each comparison. Preserve actual failures, requests, responses, configurations and source hashes; then report per-question and aggregate metrics alongside the existing limitations.
