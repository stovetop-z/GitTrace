# GitTrace

GitTrace is a C++ prototype for searching source files in a Git repository's working tree, latest commit, or history. It parses supported files with Tree-sitter and stores syntax-based chunks and embeddings in `ChunkDB`.

The main workflow is: optionally rewrite a natural-language question into a code-like sketch with local Gemma, retrieve chunks using keyword, vector, or hybrid search, and optionally rerank the candidates with Laya or Gemini. Gemma translation and reranking are both off by default. The default repository scope is history; use `--scope current` to search the working tree.

## Requirements

- CMake 3.10 or newer
- A C++17 compiler
- The [libgit2](https://libgit2.org/) development package
- libcurl development files discoverable through `pkg-config`
- The Tree-sitter runtime development package and `pkg-config`
- CMake and a C/C++ compiler available on `PATH` (used to build downloaded grammars)
- Network access on the first run for each grammar used by the repository
- A compatible `llama.cpp` checkout in the project root (see below)
- The embedding model file described below
- SQLite 3 development library (discovered through `pkg-config` as `sqlite3`)

## Embedding model

`ChunkDB` loads the Jina v2 base code model from this path relative to the repository root:

```text
GitTrace/chunkdb/embedder/jina-embeddings-v2-base-code-Q4_K_M.gguf
```

Download `jina-embeddings-v2-base-code-Q4_K_M.gguf` from [gaianet/jina-embeddings-v2-base-code-GGUF](https://huggingface.co/gaianet/jina-embeddings-v2-base-code-GGUF) and place it at that path before running the program. It is a 109 MB Q4_K_M quantization with 768 dimensional output. Model files are ignored by Git, so each developer needs to provide the file locally. GitTrace uses the pooling mode recorded in each GGUF; changing models invalidates the cached index.

Choose another local GGUF with `--embedding-model PATH` or `GITTRACE_EMBEDDING_MODEL=PATH`. A model change selects a separate cache fingerprint automatically. Relative model paths are resolved from the current working directory.

## Build

The `llama.cpp/` directory is ignored by Git and is not included in a fresh checkout of GitTrace. To reproduce the dependency revision used by the existing build and evaluations, run from the project root:

```sh
git clone https://github.com/ggml-org/llama.cpp.git llama.cpp
git -C llama.cpp checkout a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44
```

Then configure and build:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
ctest --test-dir build --output-on-failure
```

If CMake cannot find libgit2, configure with `-DLIBGIT2_ROOT=/path/to/libgit2-install`, where that prefix contains libgit2's CMake package files. The build does not assume a developer-specific installation path.

Use a Release build for normal indexing. On macOS, GitTrace can use Metal when the process has access to the system GPU. During a cold index, the CLI reports the selected backend and embedding progress; Debug builds can make CPU embedding substantially slower.

## Run GitTrace

Run from the repository root so the relative model and grammar paths resolve. With no argument, GitTrace scans the current repository; pass a path to scan another local repository:

```sh
./build/GitTrace
./build/GitTrace /path/to/repository
./build/GitTrace --repo /path/to/repository --top-k 8
```

Select the files to search with `--scope`:

- `current` searches the working tree, including uncommitted changes and untracked files. It honors Git and `.gittraceignore` rules, skips symlinks and binary files, and does not index deleted files. It excludes the running CLI's `dev.log` and index files. It requires a non-bare Git repository.
- `head` searches only the latest committed tree, without uncommitted changes.
- `history` searches historical file versions and remains the default for compatibility with existing experiments.

For example, search current code:

```sh
./build/GitTrace --scope current --query "Where is cosine similarity adjusted?"
```

Each scope has a separate default index. The working-tree index is invalidated when included file contents or paths change, and current and HEAD searches do not apply historical lineage decay. GitTrace checks the working tree again after indexing; if it changed during the build, retry the command. Ignore rules apply to all scanned files, including tracked files.

### Search code files only

Add `--type code` to index source code and build scripts instead of every eligible text file:

```sh
./build/GitTrace --scope current --type code --gemma-query \
  --query "Where is cosine similarity calculated?"
```

`--type=file` is an alias for `--type code`; `--type all` is the default. The filter works with `current`, `head`, and `history`. It is applied before reading and embedding files, and code-only indexes use separate cache files, such as `.gittrace/index-current-code.sqlite`. Existing Git and `.gittraceignore` rules still apply: for example, a `*.py` ignore rule will exclude Python code even in code-only mode.

The filter includes the following extensions, case-insensitively:

```text
.c .cc .cpp .cxx .h .hh .hpp .hxx .m .mm
.py .pyi .js .jsx .mjs .cjs .ts .tsx .vue .css .scss .sass .less
.java .kt .kts .scala .cs .fs .fsx .go .rs .swift .rb .php .lua .pl .pm
.sh .bash .zsh .fish .ps1 .bat .cmd .sql .r .jl .ex .exs .erl .hrl .hs
.clj .cljs .cljc .dart .zig .sol .asm .s .v .sv .vhd .vhdl .glsl .vert .frag
```

It also includes `Makefile`, `GNUmakefile`, `CMakeLists.txt`, and `Dockerfile`. It excludes files under `doc`, `docs`, or `documentation` directories and files named `README`, `CHANGELOG`, `CONTRIBUTING`, `LICENSE`, or `AUTHORS`, including those names with extensions. Files such as Markdown, plain text, JSON, YAML, HTML, and extensionless scripts are not included by the allowlist. This is a filename-based filter: documentation comments and docstrings inside source files can still appear in indexed chunks, and code in unsupported or extensionless files is omitted.

### Optional Gemma query transformation

With a local [Ollama](https://ollama.com/) server running, use Gemma 4 to rewrite a natural-language query into a short code-like sketch before retrieval:

```sh
ollama pull hf.co/axteam/gemma-4-E2B-it-GGUF:Q4_K_M
./build/GitTrace --scope current --gemma-query \
  --query "Adjust cosine similarity for lineage depth"
```

Use the same options without `--query` for interactive searches. `--gemma-model MODEL` selects a different installed Ollama model, and `--gemma-url URL` selects another Ollama-compatible chat endpoint. The default endpoint is `http://127.0.0.1:11434/api/chat`. GitTrace sends the query, but no repository snippets, to that endpoint; a separately enabled reranker receives its candidates as usual. The generated sketch is displayed and used for retrieval, while the original question is used for Laya or Gemini reranking. Thinking is requested off; support depends on the installed model and Ollama version. If the request fails or produces no text, GitTrace warns and searches the original query. The sketch is a heuristic and may invent identifiers or reduce retrieval quality, so compare with `--gemma-query` omitted.

After indexing, the CLI accepts natural-language or code queries. By default it combines vector and BM25 keyword rankings with reciprocal rank fusion. Use `--retrieval-mode vector`, `keyword`, or `hybrid` to compare the retrieval lanes; `keyword` uses normalized BM25 terms without embedding the query. Keyword matching lowercases tokens, splits common identifier boundaries, and normalizes basic plural and verb endings. Add `--query-expansion` to include a small weighted synonym map in the lexical lane; it is off by default so the unexpanded baseline remains easy to reproduce. Results show the retrieval score, raw cosine, and lineage-adjusted similarity separately. Reranking is off by default. Start the relevance service and add `--rerank` to use its selected Laya or Gemini backend. The CLI then displays candidates accepted as `direct` or `related`; if the service is unavailable, it warns and displays results from the selected retrieval mode. `--laya-url URL` sets the service endpoint and also enables reranking for compatibility with existing benchmark scripts. `GITTRACE_LAYA_URL` sets the endpoint but does not enable it. `--no-laya` disables reranking. If multiple enable/disable options are given, the last one wins. `--no-interactive` ends after indexing.

For example, to inspect exact keyword matches without a reranker:

```sh
./build/GitTrace --repo /path/to/repository --retrieval-mode keyword --no-laya --top-k 10
```

For repeatable comparisons, pass one or more `--query` arguments. GitTrace indexes once, prints each query's ranked results, and exits:

```sh
./build/GitTrace --repo /path/to/repository --retrieval-mode hybrid \
  --no-laya --top-k 5 \
  --query "Where is the lineage decay applied?" \
  --query "How are ignored paths handled during the history walk?"
```

Queries use raw text by default with Jina. Pass `--query-format instructed` to compare against the earlier BGE-Code-v1 retrieval instruction wrapper; this is intended for retrieval evaluation. Corpus chunks remain embedded as source text in either mode.

At startup the CLI displays `Loading...` while initialization and indexing output is appended to `dev.log` in the current working directory. In interactive mode, successful startup proceeds directly to the `query>` prompt. Verbose model diagnostics go to the log; query-time Gemma and reranker fallback warnings appear on the console.

Embedding-enabled runs save their chunks and embeddings in `.gittrace/index.sqlite` for history, `.gittrace/index-head.sqlite` for HEAD, or `.gittrace/index-current.sqlite` for the working tree. An unchanged scope and inputs reuse the cached index. For history, when HEAD advances from the cached commit, GitTrace walks only the new commits, adds their path/commit occurrences, and embeds only unseen file states. New chunks are embedded in bounded batches of up to four independent sequences per model call, subject to the model's token-batch limit. Causal models use `llama_decode`; encoder models use `llama_encode` with a microbatch large enough for the token batch. If any chunk fails to tokenize or embed, GitTrace reports the failures and refuses to save or use an incomplete index. Use `--index PATH` to choose another SQLite file and `--index-status` to inspect compatibility without loading the embedding model. The database contains source snippets and vectors, so keep it local and remove `.gittrace/` to delete the default cache. Use `--rebuild-index` to force a fresh scan and replace the cached index. `--profile PATH` writes JSON counts and stage timings for indexing, queries, and cache load/save; it includes the scope, embedding failures and the selected model path.

The cache fingerprint includes the repository `HEAD`, model path/size/modified time, platform, nested `.gitignore` files, `.git/info/exclude`, configured global excludes, grammar revisions and parser/scanner file metadata, Tree-sitter ABI, compiler version, chunker version, embedding input version, and embedding batch implementation. The batch implementation version invalidates indexes created before batching so a repository is rebuilt once instead of mixing vectors from separate and batched inference. Model and grammar source files are fingerprinted by metadata rather than full content hashes; if one is replaced while preserving both size and modification time, use `--rebuild-index`.

## Evaluation and limitations

An exploratory follow-up on nine GitTrace questions compared current-code hybrid retrieval with and without Gemma query translation. Both used the same filtered snapshot and source-authored evidence spans:

| Query | Precision@5 | Recall@5 | MRR@5 | Median query time |
|---|---:|---:|---:|---:|
| Original question | 0.178 | 0.667 | 0.439 | 9.6 ms |
| Gemma query sketch | 0.178 | 0.667 | 0.528 | 1,376 ms |

The query sketch improved the first labeled result's rank for three questions, worsened it for one, and left five unchanged. This is a small, selected benchmark with incomplete relevance judgments; it does not establish a general improvement or user usefulness. Timings are single-run and machine-specific. See the [full follow-up](final_report/GemmaCurrentFollowUp.md) for methods and per-question results.

A separate [pairwise reranking experiment](final_report/GemmaPairwiseReranking.md) improved MRR@5 to 0.667 on the same nine questions, but required 20 model calls per five-chunk query. That experiment is not part of the runtime search pipeline. See the [final report](final_report/final_report.md) for the broader benchmark and its limitations, and the [codebase audit](final_report/CodebaseAudit.md) for the current implementation and validation.

### Earlier embedding-model comparison (2026-11-25)

GitTrace now defaults to the smaller Jina code model. The CLI can select another local GGUF, cache compatibility follows the model path, and model-native pooling is used. Batched indexing handles both causal and encoder models. Tokenization or embedding failures are counted and prevent GitTrace from saving an incomplete index. CMake no longer assumes a developer-specific libgit2 installation path.

A partial C++ comparison used the same filtered GitTrace snapshot, scanner, raw queries, vector retrieval, and top-five output for both models. Each run indexed 417 chunks with zero embedding failures:

| Model | Embedding time | P@5 | Recall@5 | MRR |
|---|---:|---:|---:|---:|
| Jina Q4_K_M | 11.04 s | 0.089 | 0.222 | 0.222 |
| BGE Q8_0 | 99.41 s | 0.044 | 0.222 | 0.167 |

These nine-question results show Jina indexed this snapshot about nine times faster. The profiles report `automatic device selection` for both runs, but the actual GPU offload was not verified, so treat the speed difference as preliminary. See the [Jina profile](evaluation/benchmark/results/cpp-model-comparison/jina-gittrace-profile.json), [BGE profile](evaluation/benchmark/results/cpp-model-comparison/bge-gittrace-profile.json), [Jina log](evaluation/benchmark/results/cpp-model-comparison/jina-gittrace.log), and [BGE log](evaluation/benchmark/results/cpp-model-comparison/bge-gittrace.log).

The full two-repository embedding-model comparison remains unfinished. The BGE run on the curated `llama.cpp` snapshot was interrupted at 2,720 chunks; the matching Jina run was not started. No aggregate two-repository model comparison was produced. The later Release build and CTest suite passed after the prototype cleanup; see the [audit](final_report/CodebaseAudit.md) for the checks performed.

## Grammar parsing

`GitTrace::beginGitTrace()` collects text files or historical versions from the selected scope and looks up their filename extensions in `GitTrace/rsc/grammar.txt`. For each configured grammar it clones the repository into `GitTrace/rsc/grammars/`, builds the generated parser sources as a shared library, loads the library, and parses the collected blobs. Grammar source checkouts and build products are local and ignored by Git. Subsequent runs reuse the source checkouts and rebuild the parser libraries; to refresh a grammar source checkout, remove its directory under `GitTrace/rsc/grammars/`.

This requires `tree-sitter` to be discoverable by `pkg-config` at configure time. On first use, CMake and a C/C++ toolchain must also be available on `PATH`, and the machine needs network access. Files without extracted syntax spans use fixed-size fallback chunks. The manifest uses `extension = repository URL`, with optional `| source subdirectory | exported function` fields for repositories containing multiple parsers or keeping the parser below the repository root. When omitted, the source is read from the repository root and the exported function is inferred from the repository name (for example, `tree-sitter-cpp` maps to `tree_sitter_cpp`).

## Excluding files

Add a `.gittraceignore` file to the repository root to exclude paths from history collection, parsing, and search indexing. It accepts Git ignore syntax, including comments, glob patterns, directory patterns, and `!` negation rules. For example:

```gittraceignore
LICENSE
README*
docs/*
!docs/architecture.md
```

Paths ignored by the repository's regular Git ignore files are also excluded.

## Laya relevance service

`laya_service.py` is an optional local HTTP sidecar for the C++ CLI. Start it and pass `--rerank` when relevance reranking is wanted. GitTrace sends candidates from the selected retrieval mode to `POST /rerank`; the selected backend returns a `direct`, `related`, or `irrelevant` decision, confidence, original similarity, and an `accepted` flag. It listens on `127.0.0.1:8787` by default. Laya is the default service backend and loads its English checkpoint once when it starts. Laya judges relevance; neither backend proves that a chunk is factually correct.

The relevance rubric distinguishes evidence from nearby context and incidental keyword matches. `training/laya_relevance.jsonl` contains hand-labeled seed examples in JSON Lines format (`query`, `path`, `text`, `label`) for refining that rubric and building a future task-specific training or evaluation pipeline. These examples do not fine-tune the downloaded checkpoint by themselves; runtime behavior currently comes from the rubric in `laya_service.py`.

Install and start the service from the project root:

```sh
python3 -m venv .venv-laya
source .venv-laya/bin/activate
python -m pip install -r requirements-laya.txt
python laya_service.py
```

To use Gemini instead of running Laya locally, install the optional Gemini dependencies and select the backend. Set an API key in `GOOGLE_API_KEY` or `GEMINI_API_KEY`; `GITTRACE_GEMINI_MODEL` optionally selects another Gemini model (default `gemini-3.8-flash`). Candidate source snippets and queries are sent to Google's Gemini API, so use this option only when that data sharing is appropriate. API usage may incur charges.

```sh
python3 -m venv .venv-gemini
source .venv-gemini/bin/activate
python -m pip install -r requirements-gemini.txt
export GITTRACE_RERANKER=gemini
export GOOGLE_API_KEY="your-api-key"
python laya_service.py
```

Set `GITTRACE_RERANKER=laya` (the default) to use Laya instead. The C++ client and `/rerank` response format are the same for both backends. The Gemini backend groups candidates in small batches and requests structured JSON classifications.

After starting either service, enable reranking for a search:

```sh
./build/GitTrace --scope current --gemma-query --rerank --query "Find cosine similarity"
```

Check readiness at `GET http://127.0.0.1:8787/health`. The C++ client can post candidate chunks like this:

```sh
curl -s http://127.0.0.1:8787/rerank \
  -H 'content-type: application/json' \
  -d '{
    "query": "Where is the embedding model initialized?",
    "min_relevance": "related",
    "candidates": [
      {
        "id": "candidate-1",
        "path": "GitTrace/chunkdb/chunkdb.cpp",
        "text": "bool ChunkDB::init() { ... }",
        "similarity": 0.62,
        "commit_sha": "abc123",
        "start_line": 15,
        "end_line": 28
      }
    ]
  }'
```

The response keeps each caller-provided `id`, so GitTrace can join the decisions back to its chunks. `min_relevance` accepts `direct`, `related` (the default), or `any`; every result is returned in relevance order with an `accepted` flag. Requests accept up to 64 candidates. The request's `max_len` defaults to 256 tokens to keep reranking responsive; the English checkpoint supports up to 512. Set `GITTRACE_LAYA_HOST` and `GITTRACE_LAYA_PORT` to change the bind address and port. Set `GITTRACE_LAYA_MODEL` or `GITTRACE_LAYA_SUBFOLDER` to select a different checkpoint.

## Project layout

```text
main.cc                   CLI and search orchestration
GitTrace/chunkdb/         Embeddings, retrieval, and SQLite index persistence
GitTrace/gemma_client.*   Optional local query transformation
GitTrace/laya_client.*    HTTP client for the relevance service
GitTrace/utils/           Tree-sitter grammar loading and parsing
GitTrace/rsc/grammar.txt   File-extension to grammar manifest
laya_service.py           Local Laya or Gemini relevance reranker
llama.cpp/                llama.cpp dependency
CMakeLists.txt            Build configuration
```

The project is under active development. The SQLite cache reuses an unchanged index; history-mode indexes can also refresh incrementally when HEAD advances from the cached commit.

Historical chunks are aligned heuristically within the same file. GitTrace compares chunks from older versions using embedding similarity, syntax-node type, and their relative order in the file. A matched chunk inherits a lineage depth; search similarity is then reduced by `exp(-0.12 × depth)` so newer versions rank ahead when otherwise equally relevant. This is a per-file snapshot heuristic: it does not currently use Git parent/merge relationships, and unmatched or low-confidence chunks start new lineages.
