# Qase mapping: lossless, coverage-first

Official API: https://developers.qase.io/reference/create-case

- `title` -> Qase `title`.
- `goal` -> `description`; use only if it adds value; do not append status, rationale, proof notes or unresolved questions.
- `preconditions` -> `preconditions`.
- `data` -> include only real input values needed to execute; omit screenshot reference labels and illustrative metadata.
- ordered `steps[].action` -> `steps[].action`; `steps[].expected` -> `steps[].expected_result`.
- `postconditions`: only when provided/supported, never invent.
- `priority`, `type`, `behavior`, `severity`, `layer`: map only when justified and after checking current Qase field options; do not force old agent enum values. `automation` is deprecated in API; never select automation here.

## Required tags

Each published case has at least three tags:

1. **Feature**: e.g. `registration`, `homepage`, `search`, `listing` (choose one stable primary feature from the case and suite).
2. **Coverage**: e.g. `smoke`, `regression`, `negative`, `boundary`, `integration`, `navigation` (at least one meaningful label; multiple are allowed). Use `regression` for repeatable behavior checks, `smoke` for representative critical-path/basic availability checks; never indiscriminately tag everything as smoke.
3. **Provenance**: `source_ready` or `source_draft`.

Do not treat tags as selection decisions for future automation. Mark Draft via `source_draft` and supported Qase review/status metadata, not banner text or pasted open questions. If Qase does not support tagging through the connected MCP, report that specific limitation and do not claim a tagged publication.

Old Curator JSON is a useful field-shape reference, not a source for fixed case limits, forced priorities or enum values.
