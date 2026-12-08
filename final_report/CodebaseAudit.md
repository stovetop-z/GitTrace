# Prototype cleanup and audit

Audit date: December 8, 2026. The prototype keeps current-working-tree, HEAD, and historical search, including keyword, vector, and hybrid retrieval. The optional Gemma 4 query translator remains available. Laya and Gemini remain optional backends of the existing relevance service.

The experimental Gemma pairwise reranker was never part of the CLI or production search path. Its evaluation scripts, saved decisions, and reports remain under `evaluation/benchmark` and `final_report` so the experiment can still be reproduced and cited. Normal searches make no pairwise calls.

## Changes

- Reranking is off by default. After starting the relevance service, use `--rerank` to opt in. Existing benchmark commands that supply `--laya-url` still enable reranking; `--no-laya` disables it. If conflicting options are supplied, the last one wins. Selecting the Laya or Gemini backend remains a service configuration choice.
- Removed the unused `getSimilarChunks` implementation and the unused, unimplemented `lastError` declaration. Simplified the internal embedding interface while retaining the single-input fallback for batched indexing.
- Skipped historical lineage inference for working-tree and HEAD indexes, whose chunks come from one snapshot. Stable chunk ordering remains in place; history mode still performs lineage inference and applies its existing ranking adjustment.
- Rejected duplicate or unknown candidate IDs in reranker responses. A malformed response now produces a warning and falls back to the retrieval ranking.
- Fixed console restoration so users see Gemma and reranker fallback warnings. Verbose llama.cpp and ggml diagnostics remain in `dev.log`, including when the embedding model is initialized lazily during a query.
- Updated the README to describe the defaults, opt-in reranking, local query translation, and incremental history cache behavior.

## Validation

The Release build succeeded. Both CTest suites passed, including tests for historical and single-snapshot alignment, the three repository scopes, query translation, opt-in reranking, use of the original question by the reranker, malformed responses, and fallback warnings. The service integration tests used a local mock; they did not call the real Laya or Gemini providers.

A smoke test used the installed local Gemma model with the rebuilt CLI and a frozen GitTrace snapshot. It produced a query sketch and search results without contacting a reranker or emitting verbose model diagnostics on the console. A fresh index rebuild reproduced all nine saved original-query hybrid top-five rankings on the frozen GitTrace snapshot. This check does not establish identical results across all repositories, models, or search modes, and the earlier benchmark numbers should not be interpreted as a new evaluation of this build.

## Use

Run from the project directory with Ollama and the Gemma model available:

```sh
./build-release/GitTrace --scope current --gemma-query \
  --query "Where is cosine similarity adjusted?"
```

To also use the configured relevance service, start `laya_service.py` with the desired backend and add `--rerank`. `--scope head` and `--scope history` retain the other search scopes. See the [README](../README.md) for setup, backend configuration, and the data sent to each service.
