# Preservation and verification: work outline

- [x] Record the source revision, dirty changes, build inputs, executable and model hashes, machine and dependency versions.
- [x] Save snapshot manifests, exact commands, settings, raw outputs, service exchanges, indexes, metrics and failure records as available.
- [x] Recompute reported results from saved artifacts and validate matched candidate pools.
- [x] Document reproduction commands and outstanding limitations; update the final report only with verified findings.

A clean build from GitTrace revision `9d396948360ca09f0d90326ff770977beca94778` and llama.cpp revision `a6ea155d3d38b3f6f43d0c0dc29c2d592413ef44` passed both CTest tests. Build logs, source archives, binary, libraries, package list and hardware details are being preserved in [expanded-v2-provenance](../../evaluation/benchmark/results/expanded-v2-provenance/). Both SQLite indexes are backed up and their rows verified. The matched pools and results were verified; see [Results.md](Results.md) and the [reproduction guide](../../evaluation/benchmark/expanded-v2/README.md).

The expanded inputs and preserved outputs have a separate [SHA-256 manifest](../../evaluation/benchmark/results/expanded-v2-artifacts.sha256). The original pilot checksum manifest still records the previous consolidated report version; its remaining entries were verified separately. Source archives and the captured binary do not make the runtime dependencies or hosted Gemini implementation self-contained.
