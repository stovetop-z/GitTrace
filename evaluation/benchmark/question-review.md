# Benchmark question review

Reviewed the 18 questions and their labeled line ranges against the source revisions specified in [the benchmark description](README.md): GitTrace `43a49a5ab34127612f7926a775636172467c401d` and llama.cpp `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44`. This checks whether the designated source supports an answer, not whether all valid evidence has been labeled or whether the benchmark is representative.

The table records the initial review. The flagged wording and ranges have since been resolved in [questions.jsonl](questions.jsonl): gt-01, gt-02, gt-04, llama-01, llama-03, and llama-07 were clarified; gt-04, llama-03, llama-05, and llama-08 have revised spans. All 18 final questions and spans were checked against the pinned source, including path and line bounds. The earlier version is retained in [questions-original.jsonl](questions-original.jsonl).

| ID | Assessment | Evidence and qualification |
| --- | --- | --- |
| gt-01 | Supported; wording needs qualification | Lines 307–311 multiply cosine by exponential lineage-depth decay. The question should specify vector similarity: keyword mode does not apply this decay, and negative cosine values complicate the claim that older versions are always less competitive. |
| gt-02 | Supported | Lines 264–273 load `.gittraceignore` at the repository root and register its rules. “Its own file-exclusion patterns” could be made more precise by naming `.gittraceignore`. |
| gt-03 | Supported | Lines 472–474 check the path with libgit2 and return early when ignored. |
| gt-04 | Partially supported | Lines 465–471 construct an identity from blob ID and path, explaining the mechanism. The span does not show that identity being used to deduplicate states, and the question asks “why” even though the code establishes how, not the design motivation. Include the subsequent lookup and ask how. |
| gt-05 | Supported | Lines 321–343 load cached chunks, update metrics, and return successfully without rebuilding. |
| gt-06 | Supported | Lines 314–325 write a temporary snapshot and rename it into place; failure handling removes the temporary file. |
| gt-07 | Supported | Lines 124–156 calculate term and document frequencies and apply weighted BM25 with length normalization. |
| gt-08 | Supported | Lines 315–366 construct vector and lexical ranks and combine their reciprocal contributions. |
| gt-09 | Supported | Lines 193–199 warn on reranker failure and display the retrieved matches in their existing order. |
| llama-01 | Supported | Lines 562–593 open GGUF metadata and build a tensor-name-to-weight index for the main file. The question could clarify that this span covers the main file, not the entire split-model loading process. |
| llama-02 | Supported | Lines 595–615 check the first split, generate paths when needed, and validate the supplied count. |
| llama-03 | Supported with qualification | Lines 3771–3823 show both rejected configurations and automatic adjustments. The question asks about rejection, so an answer should distinguish errors from Grok's forced disablement and automatic enabling. |
| llama-04 | Supported | Lines 1061–1124 check grammar stack rules, candidate characters and tokens, partial UTF-8, and subsequent grammar states. |
| llama-05 | Supported; span is broad | Lines 966–1094 search cache cells, including contiguous and noncontiguous placement, reuse, and failure. The labeled range also includes extensive debugging code; a narrower span would reduce incidental overlaps. |
| llama-06 | Supported | Lines 4496–4504 forward `add_special` and `parse_special` to the vocabulary tokenizer. |
| llama-07 | Supported | Lines 1400–1421 resize and retry when the output exceeds the buffer, and report errors. This is the non-Jinja template path; the question could specify it. |
| llama-08 | Supported; span includes unrelated routes | Lines 270–272 register three embedding paths; lines 273–275 are reranking routes and could be excluded from the label. |
| llama-09 | Supported | Lines 966–971 append the sampler pointer and its backend flag to the chain's ordered vector. |

The gt-04 span necessarily covers both construction and lookup under the current single contiguous-span format; unrelated lines between them can also match the overlap rule. Other valid evidence may remain unlabeled. The changed questions and spans can affect results, so rerun affected experiments; previous results correspond to the original version and should not be presented as results for the revised benchmark.
