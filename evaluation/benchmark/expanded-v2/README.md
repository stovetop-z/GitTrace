# Expanded benchmark v2

The corpus is a deterministic single-commit snapshot of all `.c`, `.cpp`, `.h`, and `.hpp` files under `src/`, `common/`, and `tools/server/` in the pinned llama.cpp revision, independent of question answers. It deliberately does not represent all directories or history. The inherited `models/` ignore rule also excludes the 156 files under `src/models/`, leaving 179 snapshot files with indexed chunks; this reduces the effective corpus. The nine original llama.cpp questions and their evidence remain unchanged. `llama-manifest.json` records every included file's SHA-256, the tree and commit. Rebuilding the snapshot twice produced the same manifest and commit.

## Recreate the snapshots

Run from the GitTrace root. The destination paths must not already exist. The local Git repositories must contain the pinned revisions; the GitTrace snapshot script uses a shared object store, so the original GitTrace objects must remain available.

```sh
BENCH_ROOT=/private/tmp/gittrace-expanded-v2-repro
mkdir -p "$BENCH_ROOT"
bash evaluation/benchmark/frozen-v1/prepare_gittrace_snapshot.sh "$PWD" "$BENCH_ROOT/gittrace"
python3 evaluation/benchmark/expanded-v2/prepare_llama_snapshot.py "$PWD/llama.cpp" "$BENCH_ROOT/llama" --manifest "$BENCH_ROOT/llama-manifest.json"
cmp evaluation/benchmark/expanded-v2/llama-manifest.json "$BENCH_ROOT/llama-manifest.json"
```

The evaluated build used a clean clone of GitTrace at `9d396948360ca09f0d90326ff770977beca94778` and an archive of llama.cpp at `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44` in the clone's `llama.cpp` directory. Both source archives, compiler configuration, binary, library copies, tests, hashes, package versions, and hardware information are under `../results/expanded-v2-provenance/`. The saved binary has absolute runtime dependencies and is not a portable self-contained build. A matching Jina GGUF and grammar checkouts are required; their versions and model hash are recorded there. Build and run from a clean checkout using the relevant local library paths, for example:

```sh
git clone --local --no-hardlinks . "$BENCH_ROOT/source"
git -C "$BENCH_ROOT/source" checkout 9d396948360ca09f0d90326ff770977beca94778
mkdir "$BENCH_ROOT/source/llama.cpp"
git -C llama.cpp archive a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44 | tar -xf - -C "$BENCH_ROOT/source/llama.cpp"
cmake -S "$BENCH_ROOT/source" -B "$BENCH_ROOT/build" -DCMAKE_BUILD_TYPE=Release -DLIBGIT2_ROOT=/Users/stovetop/lib/libgit2-install
cmake --build "$BENCH_ROOT/build" --parallel 4
ctest --test-dir "$BENCH_ROOT/build" --output-on-failure
```

The current experiment ran the binary from the project root so that the configured model and grammar resources resolve there. A different host must substitute its libgit2 path and compatible dependency versions. Index and run a no-reranker baseline into a new directory:

```sh
python3 evaluation/benchmark/run_benchmark.py --gittrace-snapshot "$BENCH_ROOT/gittrace" --llama-snapshot "$BENCH_ROOT/llama" --binary "$BENCH_ROOT/build/GitTrace" --output-dir "$BENCH_ROOT/baseline" --no-rerank-only
```

Indexing the expanded snapshot is resource intensive. Preserve the cold-index profile and the resulting SQLite databases; a warm-cache profile does not contain the indexing cost.

## Matched service comparisons

Use the recorded package versions, checkpoint revision and settings in `../results/expanded-v2-provenance/`. Start the Laya service and capture proxy as described in `../reranker-reproduction.md`, using a **new** capture file. The following calls append GitTrace then llama.cpp exchanges to one file, in that order:

```sh
python3 evaluation/benchmark/expanded-v2/run_rerank_subset.py --repo-name gittrace --snapshot "$BENCH_ROOT/gittrace" --binary "$BENCH_ROOT/build/GitTrace" --url http://127.0.0.1:18787/rerank --output "$BENCH_ROOT/laya"
python3 evaluation/benchmark/expanded-v2/run_rerank_subset.py --repo-name llama_cpp --snapshot "$BENCH_ROOT/llama" --binary "$BENCH_ROOT/build/GitTrace" --url http://127.0.0.1:18787/rerank --output "$BENCH_ROOT/laya"
```

Start Gemini and its capture proxy separately, with credentials supplied through the environment. The calls send candidate source snippets to Google and may incur charges. Replay the identical Laya requests instead of retrieving a new pool:

```sh
python3 evaluation/benchmark/expanded-v2/replay_pools.py --source "$BENCH_ROOT/laya/exchanges.jsonl" --capture "$BENCH_ROOT/gemini/exchanges.jsonl" --url http://127.0.0.1:18790/rerank --target 54
```

The verifier reads the preserved `results/expanded-v2-final-laya` and `results/expanded-v2-final-gemini` exchanges and recalculates the report. It checks identical requests, candidate IDs, snapshot revisions and the Laya CLI metrics:

```sh
python3 evaluation/benchmark/expanded-v2/verify_and_report.py --gittrace-snapshot "$BENCH_ROOT/gittrace" --llama-snapshot "$BENCH_ROOT/llama"
```

For a fresh run, keep the original result directories intact and add `--laya-dir "$BENCH_ROOT/laya" --gemini-dir "$BENCH_ROOT/gemini" --output "$BENCH_ROOT/verified"` to the verifier command. This is an exploratory 18-question evaluation, not a held-out test or independent human relevance assessment. Normalized service exchanges do not include original provider SDK transcripts.

Check the preserved expanded inputs and outputs from the repository root with:

```sh
shasum -a 256 -c evaluation/benchmark/results/expanded-v2-artifacts.sha256
```

The original pilot manifest includes a checksum for the earlier version of `final_report/final_report.md`; that one entry is expected to differ after the follow-up was added. To check the remaining pilot artifacts, exclude that entry as shown in the consolidated report. The old `build_final_report.py` writes over the consolidated Markdown, so save a separate copy before running it.
