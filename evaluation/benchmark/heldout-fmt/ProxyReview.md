# Proxy review of the fmt questions

At the project owner’s request, Codex acted as a proxy to review all 12 questions against the preserved source and history. Codex also drafted the questions and had seen the proposed evidence, so this is **not an independent human review or a blinded second assessment**. No model retrieval results were consulted in this review. The evidence records remain incomplete and may omit other valid answers.

Two questions were revised. Additional evidence was added for fmt-02, fmt-04, fmt-05 and fmt-09. The 12 reviewed questions and 24 source spans are saved separately from the original drafts; all span paths, line bounds and commits were validated. These checks establish that the spans exist, not that relevance judgments are exhaustive.

| Question | Verdict | Review finding |
| --- | --- | --- |
| fmt-01 | accept | The switch directly maps <, > and ^; other inputs return none. |
| fmt-02 | revise | The original wording could imply resolving runtime argument values; the implementation parses references and kinds. Add the helper and reference handler evidence. |
| fmt-03 | accept | The parser handles an empty field by requesting an automatic argument and handles the second opening brace as text. |
| fmt-04 | accept | The name is copied and the value is conditionally copied; need_copy supplies the conditions. |
| fmt-05 | accept | The string writer handles the surrounding quotes and calls escape helpers; add the decision and encoding helpers for details. |
| fmt-06 | accept | The dispatcher tries available platform functions and throws on failure; the function is marked deprecated. Correlated with fmt-07. |
| fmt-07 | accept | The dispatcher tries available UTC functions and throws on failure. Correlated with fmt-06. |
| fmt-08 | accept | The constructor retries fopen and throws a system_error if no file handle is obtained. |
| fmt-09 | revise | Narrow string-like to the implementation’s to_string_view trait, which need not cover every conceivable string-like type. |
| fmt-10 | accept | The helper writes pairs of digits using remainder and division, then handles the final one or two digits. |
| fmt-11 | accept | The close method returns early for an empty handle; otherwise it clears the pointer after fclose and throws if fclose fails. |
| fmt-12 | accept | The parent uses no_timezone_ and the child uses has_timezone_, with corresponding negated tests. Both revisions are necessary; this does not establish the full motivation or behavior of the entire commit. |

The revised fmt-02 asks how argument references are recorded, avoiding an implication that the parser resolves the runtime values. The revised fmt-09 refers to types recognized by `to_string_view`, avoiding a claim about every possible string-like type. fmt-06 and fmt-07 are correlated platform-fallback questions; they should not be treated as fully independent topics.

## Scoring implications

The multiple spans include supporting pieces of one answer as well as possible alternatives; their presence does not automatically make each span an independent relevant answer. Define and freeze answer units and their matching rule before calculating recall. In particular, fmt-12 compares a historical commit with its parent; snapshot-only matching would not measure that contrast. A commit-aware rule should define how each side is matched and whether both are required. The current snapshot scorer cannot be used unchanged for this question.

No search experiment has been run against these questions. They can serve as a **proxy-reviewed draft test set** after the scoring rule and corpus are fixed, but they cannot be described as independently human-labeled.

## Project owner review

The project owner reports reviewing this assessment and agreeing with its conclusions. The 12-question set and associated proxy evidence are therefore marked **human reviewed**, based on the owner’s overall agreement with the existing AI assessment. The owner did not provide separate per-question judgments or independently located evidence spans. Because the owner saw the assessment, this is not a blinded independent annotation and does not establish inter-rater agreement or exhaustive relevance judgments. The [review attestation](human-review-attestation.json) records the scope and input hashes.
