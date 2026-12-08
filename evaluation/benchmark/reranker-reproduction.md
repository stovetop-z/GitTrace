# Reproducing the reranker experiments

These commands create new results; they do not recreate the missing original Gemini SDK transcript or the overwritten CLI log. The original paired inputs and normalized responses are retained in `results/frozen-v1-laya/exchanges-main.jsonl` and `results/frozen-v1-gemini/exchanges-main.jsonl`, with model and package information in each `run-config.json` and service code in `service-used.py`. Exact original package builds, the dirty executable source state, GPU allocation, and Gemini's hosted model implementation cannot be guaranteed. Laya checkpoint revision `7b928d828b7b0e022f929d9bd2e44165aa270148` was used; downloading a newer checkpoint can change results. Preserve or restore that checkpoint separately.

Prepare the frozen snapshots and warm indexes using the commands in [the final report](../../final_report/final_report.md). These examples use `BENCH_ROOT=/private/tmp/gittrace-report-repro`. From the GitTrace root, create an environment with Python 3.12 and the required packages, and make sure the Jina GGUF specified in the project README is available:

```sh
PROJECT_ROOT="$PWD"
BENCH_ROOT=/private/tmp/gittrace-report-repro
python3.12 -m venv "$BENCH_ROOT/venv"
"$BENCH_ROOT/venv/bin/python" -m pip install -r requirements-laya.txt -r requirements-gemini.txt
```

The package requirement files specify minimum versions; for closer matching, inspect `run-config.json` and install the recorded versions where available. The preserved executable is macOS arm64 and depends on libraries at its original runtime paths; use a compatible executable and record its hash if the preserved binary cannot run. Rebuilding from the current checkout does not reconstruct the original dirty build.

For **Laya**, start the service and capture proxy in separate terminals, from the project root:

```sh
# Terminal 1: the first run may need to download the Laya checkpoint.
GITTRACE_RERANKER=laya "$BENCH_ROOT/venv/bin/python" -m uvicorn laya_service:app --host 127.0.0.1 --port 18788
```

```sh
# Terminal 2: save full service requests and normalized responses.
python3 evaluation/benchmark/capture_reranker.py --listen-port 18787 \
  --backend-url http://127.0.0.1:18788/rerank \
  --output "$BENCH_ROOT/laya-exchanges.jsonl" \
  --backend-name laya --model convaiinnovations/laya
```

```sh
# Terminal 3: run baseline and Laya conditions for both repositories.
python3 evaluation/benchmark/run_benchmark.py \
  --gittrace-snapshot "$BENCH_ROOT/gittrace" --llama-snapshot "$BENCH_ROOT/llama" \
  --binary evaluation/benchmark/results/frozen-v1-preserved/GitTrace-macos-arm64 \
  --laya-url http://127.0.0.1:18787/rerank --reranker-model convaiinnovations/laya \
  --output-dir "$BENCH_ROOT/laya-results"
```

For **Gemini**, start a paced copy of the service and a separate proxy. Set `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the service terminal without recording the key in a file. The service sends the candidate snippets and questions to Google, and API use may incur charges. The user previously approved this export for the recorded experiment; secure separate authorization for any different data or reviewer requirements.

```sh
# Terminal 1, from the project root: make the same eight-second pacing modification.
python3 evaluation/benchmark/prepare_rate_limited_reranker.py \
  --output "$BENCH_ROOT/service/laya_service.py" --gap-seconds 8
(cd "$BENCH_ROOT/service" && GITTRACE_RERANKER=gemini GITTRACE_GEMINI_MODEL=gemini-3.5-flash-lite \
  "$BENCH_ROOT/venv/bin/python" -m uvicorn laya_service:app --host 127.0.0.1 --port 18789)
```

```sh
# Terminal 2, from the project root.
python3 evaluation/benchmark/capture_reranker.py --listen-port 18790 \
  --backend-url http://127.0.0.1:18789/rerank \
  --output "$BENCH_ROOT/gemini-exchanges.jsonl" \
  --backend-name gemini --model gemini-3.5-flash-lite
```

```sh
# Terminal 3, from the project root.
python3 evaluation/benchmark/run_benchmark.py \
  --gittrace-snapshot "$BENCH_ROOT/gittrace" --llama-snapshot "$BENCH_ROOT/llama" \
  --binary evaluation/benchmark/results/frozen-v1-preserved/GitTrace-macos-arm64 \
  --laya-url http://127.0.0.1:18790/rerank --reranker-model gemini-3.5-flash-lite \
  --output-dir "$BENCH_ROOT/gemini-results"
```

Each terminal needs `BENCH_ROOT` defined or exported. The capture proxy appends to its JSONL, so use a new path for each run; it saves service exchanges and error responses. The runner uses instructed queries, disables expansion, retrieves ten candidates for both conditions, and scores the first five. It detects a fallback even if the CLI redirects its warning to `dev.log`, retries failed queries, and refuses to report an unrecovered fallback as a reranked result. Compare the captured candidate IDs, paths, line ranges, commits and ordering between conditions before interpreting paired differences. Save each run's output, profiles, capture, executable and model hashes, package versions, and device-allocation evidence.
