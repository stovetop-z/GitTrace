# Frozen benchmark v1

The files in this directory define the main comparison's fixed dataset and snapshot construction. Create a new version for any change, rather than silently changing these files. The parent `questions.jsonl` is a convenience copy; the runner reads this directory's copy.

| Input | SHA-256 |
| --- | --- |
| `questions.jsonl` | `23eab664b8990cbbeec35a8671e7a23c45b018ad17f09f2c488c89136309b8a6` |
| `prepare_gittrace_snapshot.sh` | `c79804822087a8efd050616f9d064d2bfc022be207c01fecfd216fcd2a02aca5` |
| `prepare_llama_snapshot.sh` | `0a960d0cd48dfd4087edf03dff6af81bd7bbb93ddabdd3e3552ff0755335a46c` |

Run the scripts from the GitTrace root with available Git repositories containing the pinned objects and new destination paths:

```sh
bash evaluation/benchmark/frozen-v1/prepare_gittrace_snapshot.sh "$PWD" /private/tmp/gittrace-benchmark/gittrace
bash evaluation/benchmark/frozen-v1/prepare_llama_snapshot.sh "$PWD/llama.cpp" /private/tmp/gittrace-benchmark/llama.cpp
shasum -a 256 evaluation/benchmark/frozen-v1/{questions.jsonl,prepare_gittrace_snapshot.sh,prepare_llama_snapshot.sh}
git -C /private/tmp/gittrace-benchmark/gittrace rev-parse HEAD 'HEAD^{tree}'
git -C /private/tmp/gittrace-benchmark/llama.cpp rev-parse HEAD 'HEAD^{tree}'
```

Expected GitTrace source commit: `43a49a5ab34127612f7926a775636172467c401d`; synthetic snapshot commit: `55aa19664c71ab3f481ad680e4e4a0d255b9c7a6`; snapshot tree: `064e28b9862081f063e88baa31395725ae6b5a88`.

Expected llama.cpp source commit: `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44`; synthetic snapshot commit: `36724776ba535fea35412a51b8441287c8c31725`; snapshot tree: `9f64122a05d26ba548d23d197e52e9c8300bbc1a`.

The synthetic commits use fixed author and committer metadata and dates. Two independent local constructions produced these same IDs. The GitTrace clone shares object storage with the source repository; keep the source objects available or create a standalone copy for long-term archiving. The frozen inputs do not freeze the executable, embedding model, grammar revisions, or reranker: record their versions and configuration for every experiment. Existing results predate this freeze and must be rerun.
