# Matched retrieval comparisons: work outline

- [x] Freeze and document the questions, source-evidence matching rules, binary, models and all experiment settings.
- [x] Retrieve keyword, vector and hybrid candidate pools on both repositories using a consistent configuration.
- [x] Evaluate the same candidate pools without reranking and with Laya and Gemini, recording service failures and fallbacks separately.
- [x] Calculate P@5, recall@5 and MRR@5 per question, repository and overall; compare the broader corpus to the pilot with appropriate caveats.
- [x] Verify candidate identity and order across rerankers and retain requests, responses and logs.

The original 18 source-authored questions and evidence spans remain fixed; these are not held-out test questions. The clean-built executable uses instructed queries, no query expansion and a ten-candidate pool. Separate retrieval invocations returned different orderings, so the final design scores the baseline from each Laya-captured pool and replays that exact request to Gemini. This directly matches candidate identity and order. Initial separate-run captures and pilot baseline results are retained as exploratory artifacts and will not be used as the matched final comparison. A clean GitTrace index has been rebuilt; both indexes and all final service runs are complete. The verifier confirmed 54 matched pools and recomputed 162 scores. See [Results.md](Results.md).
