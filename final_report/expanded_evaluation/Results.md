# Expanded benchmark: results and interpretation

The expanded llama.cpp snapshot contains 335 source and header files selected independently of the questions. The inherited `models/` ignore rule excludes `src/models/`, leaving 179 files with indexed chunks; the index contains 8,231 chunks. The corpus is broader than the original 15-file pilot, but it is not the full repository and has no history. The existing nine llama.cpp evidence questions remain answerable in the indexed corpus.

The comparison uses the original 18 questions and 19 source-authored evidence spans. It is exploratory, with incomplete judgments and no held-out questions. For each question and retrieval mode, the top ten captured for Laya were also sent unchanged to Gemini; the no-reranker score uses the first five of that same pool. The verifier checked 54 matching pools and recomputed 162 scores. Precision@5 divides by five even if fewer results are returned; recall counts distinct designated spans, and MRR is at five.

## Overall matched results

| Repository | Mode | Condition | P@5 | Recall@5 | MRR@5 |
| --- | --- | --- | ---: | ---: | ---: |
| overall | vector | none | 0.011 | 0.056 | 0.056 |
| overall | vector | laya | 0.011 | 0.056 | 0.011 |
| overall | vector | gemini | 0.022 | 0.111 | 0.111 |
| overall | keyword | none | 0.122 | 0.417 | 0.227 |
| overall | keyword | laya | 0.078 | 0.361 | 0.138 |
| overall | keyword | gemini | 0.189 | 0.611 | 0.528 |
| overall | hybrid | none | 0.078 | 0.361 | 0.182 |
| overall | hybrid | laya | 0.067 | 0.194 | 0.083 |
| overall | hybrid | gemini | 0.167 | 0.528 | 0.556 |

Gemini improves aggregate MRR over the no-reranker condition for each mode in this run, while Laya reduces aggregate MRR for each. On the expanded llama.cpp corpus, all three vector conditions have zero span-based P@5, Recall@5 and MRR@5 across these nine questions. These are outcomes on the designated, incomplete evidence labels; they do not establish that other retrieved code is irrelevant or that the pattern generalizes.

## Llama.cpp pilot versus expanded corpus, no reranker

| Mode | Pilot P@5 / Recall@5 / MRR@5 | Expanded P@5 / Recall@5 / MRR@5 |
| --- | --- | --- |
| vector | 0.044 / 0.222 / 0.056 | 0.000 / 0.000 / 0.000 |
| keyword | 0.178 / 0.500 / 0.300 | 0.156 / 0.389 / 0.222 |
| hybrid | 0.133 / 0.500 / 0.352 | 0.089 / 0.389 / 0.231 |

All three metrics declined for all three modes on this small set. Interpret this comparison cautiously: the pilot was run using a previously restored index from the earlier build, while the expanded index was freshly built, and separate retrieval invocations showed ordering differences. The result does not isolate corpus size as the cause.

## Run cost, failures, and preservation

The cold expanded index used CPU fallback on an Apple M3 with 8 GB of memory and four embedding threads. Its profile reports 958.3 seconds of chunk embedding, 8,231 embedding inputs, and zero embedding failures. It records 151 parsed and 29 unsupported or invalid file versions; fallback chunking can still index text. Both SQLite backups passed integrity checks and row-by-row comparison with their source indexes. The clean build passed both CTest tests.

All 54 Laya requests succeeded. Gemini had one HTTP 502 response following a provider 503 high-demand error; the retry succeeded, and only successful responses are scored. Exact captured service requests and normalized responses, retry records, profiles, binary, source archives, configurations, and model hashes are retained. The raw provider SDK transcript was not captured. Hosted Gemini behavior may change, and the binary and model dependencies are not a portable, self-contained environment.

See the [full per-repository table](../../evaluation/benchmark/results/expanded-v2-verified/report.md), [per-question CSV](../../evaluation/benchmark/results/expanded-v2-verified/per-question.csv), [pilot comparison data](../../evaluation/benchmark/results/expanded-v2-verified/pilot-comparison.json), and [reproduction guide](../../evaluation/benchmark/expanded-v2/README.md). The same small questions informed previous exploration; the labels were not independently adjudicated.
