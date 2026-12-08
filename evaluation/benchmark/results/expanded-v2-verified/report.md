# Expanded corpus: verified retrieval results

The frozen 18 questions are the original pilot, not a held-out test. The llama.cpp snapshot contains 335 source and header files in one synthetic commit; only 179 have indexed chunks because the inherited models/ ignore rule excludes 156 files under src/models/. Qrels remain sparse and source-authored.

All three conditions use the same captured top-ten pool for each question and retrieval mode. The baseline scores its first five; both rerankers score accepted candidates in response order. Candidate requests and IDs were verified, and Laya capture scores were checked against its CLI logs. P@5 uses five as denominator, recall counts distinct designated spans, and MRR is at five.

| Repository | Mode | Condition | P@5 | Recall@5 | MRR@5 |
| --- | --- | --- | ---: | ---: | ---: |
| gittrace | vector | none | 0.022 | 0.111 | 0.111 |
| gittrace | vector | laya | 0.022 | 0.111 | 0.022 |
| gittrace | vector | gemini | 0.044 | 0.222 | 0.222 |
| gittrace | keyword | none | 0.089 | 0.444 | 0.231 |
| gittrace | keyword | laya | 0.044 | 0.222 | 0.111 |
| gittrace | keyword | gemini | 0.178 | 0.667 | 0.556 |
| gittrace | hybrid | none | 0.067 | 0.333 | 0.133 |
| gittrace | hybrid | laya | 0.044 | 0.111 | 0.056 |
| gittrace | hybrid | gemini | 0.156 | 0.556 | 0.556 |
| llama_cpp | vector | none | 0.000 | 0.000 | 0.000 |
| llama_cpp | vector | laya | 0.000 | 0.000 | 0.000 |
| llama_cpp | vector | gemini | 0.000 | 0.000 | 0.000 |
| llama_cpp | keyword | none | 0.156 | 0.389 | 0.222 |
| llama_cpp | keyword | laya | 0.111 | 0.500 | 0.165 |
| llama_cpp | keyword | gemini | 0.200 | 0.556 | 0.500 |
| llama_cpp | hybrid | none | 0.089 | 0.389 | 0.231 |
| llama_cpp | hybrid | laya | 0.089 | 0.278 | 0.111 |
| llama_cpp | hybrid | gemini | 0.178 | 0.500 | 0.556 |
| overall | vector | none | 0.011 | 0.056 | 0.056 |
| overall | vector | laya | 0.011 | 0.056 | 0.011 |
| overall | vector | gemini | 0.022 | 0.111 | 0.111 |
| overall | keyword | none | 0.122 | 0.417 | 0.227 |
| overall | keyword | laya | 0.078 | 0.361 | 0.138 |
| overall | keyword | gemini | 0.189 | 0.611 | 0.528 |
| overall | hybrid | none | 0.078 | 0.361 | 0.182 |
| overall | hybrid | laya | 0.067 | 0.194 | 0.083 |
| overall | hybrid | gemini | 0.167 | 0.528 | 0.556 |
