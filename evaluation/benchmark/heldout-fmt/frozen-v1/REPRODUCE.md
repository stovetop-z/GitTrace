# Reproducing the fmt test

From the GitTrace root, verify the frozen inputs and restore the pinned 100-commit checkout and saved index to a new temporary directory:

```sh
shasum -a 256 -c evaluation/benchmark/heldout-fmt/frozen-v1/SHA256SUMS
PROJECT_ROOT="$PWD"
BENCH_ROOT=/private/tmp/fmt-test-repro
mkdir -p "$BENCH_ROOT"
tar -xzf evaluation/benchmark/heldout-fmt/fmt-shallow-checkout.tar.gz -C "$BENCH_ROOT"
cp evaluation/benchmark/heldout-fmt/frozen-v1/corpus.gittraceignore "$BENCH_ROOT/source/.gittraceignore"
mkdir -p "$BENCH_ROOT/source/.gittrace"
gzip -cd evaluation/benchmark/results/fmt-heldout-v1/index.sqlite.gz > "$BENCH_ROOT/source/.gittrace/index.sqlite"
(cd "$BENCH_ROOT/source/.gittrace" && shasum -a 256 -c "$PROJECT_ROOT/evaluation/benchmark/results/fmt-heldout-v1/index-uncompressed.sha256")
python3 evaluation/benchmark/heldout-fmt/check_coverage.py --index "$BENCH_ROOT/source/.gittrace/index.sqlite" --output "$BENCH_ROOT/coverage.json"
python3 evaluation/benchmark/heldout-fmt/test_score.py
python3 evaluation/benchmark/heldout-fmt/verify_results.py --index "$BENCH_ROOT/source/.gittrace/index.sqlite" --laya-dir evaluation/benchmark/results/fmt-heldout-v1/laya --gemini-dir evaluation/benchmark/results/fmt-heldout-v1/gemini --output "$BENCH_ROOT/verified"
```

Run the checksum command from the GitTrace root as shown; the saved uncompressed checksum contains the filename `index.sqlite`. The verifier recomputes results from saved normalized responses; it does not call a service. `cmp` its report and per-question CSV with the preserved files to verify reproduction.

For a new inference run, rebuild the index from the same source and corpus policy with a compatible binary and embedding model, then run the captured Laya CLI and replay the exact requests to Gemini. The original clean-build executable, model hash, Python package versions and hardware are described in `results/fmt-heldout-v1/run-config.json` and `results/expanded-v2-provenance/`. Its libraries and original absolute paths are platform-specific. The Jina model and Laya checkpoint must be installed separately. Use new output directories and separate local capture proxies, as in `expanded-v2/README.md`. Once the Laya proxy writes `laya/exchanges.jsonl`, execute:

```sh
python3 evaluation/benchmark/heldout-fmt/run_laya.py --repo "$BENCH_ROOT/source" --binary "$BENCH_ROOT/build/GitTrace" --url http://127.0.0.1:18817/rerank --output "$BENCH_ROOT/laya"
python3 evaluation/benchmark/expanded-v2/replay_pools.py --source "$BENCH_ROOT/laya/exchanges.jsonl" --capture "$BENCH_ROOT/gemini/exchanges.jsonl" --url http://127.0.0.1:18820/rerank --target 36
python3 evaluation/benchmark/heldout-fmt/verify_results.py --index "$BENCH_ROOT/source/.gittrace/index.sqlite" --laya-dir "$BENCH_ROOT/laya" --gemini-dir "$BENCH_ROOT/gemini" --output "$BENCH_ROOT/verified"
```

Gemini calls export public source snippets and may incur charges. A fresh hosted model call can produce different responses. Source labels are incomplete and human reviewed by agreement with an AI assessment; the scoring rule matches partial evidence rather than demonstrating complete answers.

To verify the preserved fmt artifacts and reports from the GitTrace root:

```sh
shasum -a 256 -c evaluation/benchmark/results/fmt-heldout-v1-artifacts.sha256
```
