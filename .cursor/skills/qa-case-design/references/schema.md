# Intermediate JSON schema

UTF-8 object with arrays `cases`, `obligations`, `questions`.

Each case: `id` (`LOCAL-001`...), `title`, `status` (`Ready` or `Draft`), `priority` (`High`, `Medium`, `Low`), `type`, `reason`, `goal`, `preconditions`, `data`, `steps` (array of `{ "action": "...", "expected": "..." }`), `proves`, `proof_observation`. Optional `blocking_decisions` array for Draft.

Each obligation: `id`, `statement`, `source`, `evidence_text`, `evidence_kind` (`explicit`, `observed`, `inferred`), `outcome`, `coverage` (`Covered`, `Covered conditionally`, `Question`, `Excluded`), `case_ids`, optional `reason`.

Questions are strings. Source-local IDs are internal only. Do not generate Qase field enums or automation selection.
