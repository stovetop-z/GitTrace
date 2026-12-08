# Broader llama.cpp corpus: work outline

- [x] Inspect the pinned upstream revision, parser support, existing snapshot, indexing cost and available disk space.
- [x] Define answer-independent file inclusion rules and preserve a reproducible snapshot, manifest and checksums.
- [x] Check that the original evidence files and labeled lines remain available; document remaining selection and history limitations.
- [x] Build and validate the index, recording commands, resources, timing and failures.
- [x] Compare corpus size and scope with the original pilot and document outcomes.

The expanded snapshot contains 335 `.c`, `.cpp`, `.h`, and `.hpp` files under `src/`, `common/`, and `tools/server/`, selected independently of the questions from upstream revision `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44`. Its deterministic commit is `e87b864202f4b8158392066364d6804f016e922a`. The selection still excludes other directories and history; it is not a full repository benchmark. All nine llama.cpp question evidence paths and line ranges exist in the snapshot. See the [construction script](../../evaluation/benchmark/expanded-v2/prepare_llama_snapshot.py) and [file manifest](../../evaluation/benchmark/expanded-v2/llama-manifest.json). The completed index has chunks from 179 of the 335 files: the inherited `models/` rule excludes all 156 files under `src/models/`. The index contains 8,231 chunks, with zero embedding failures; the profile records CPU fallback and 958 seconds of chunk embedding. It reports 151 parsed and 29 unsupported or invalid file versions; fallback chunking can still produce indexed text for those versions. The per-file coverage is preserved in the [coverage manifest](../../evaluation/benchmark/expanded-v2/llama-index-coverage.json).
