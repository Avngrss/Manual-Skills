---
name: qa-case-design
description: generate maximum meaningful manual qa test coverage from screenshots, requirements and feature descriptions, with evidence-aware ready and draft scenarios, no duplicates or invented business rules, and persist validated cases for qase publishing.
---
# QA Case Design

Generate comprehensive, nonduplicated manual QA coverage in Russian from all supplied sources. Never select for TMS/automation or publish to Qase. Remain domain-neutral. Do not set a case-count cap.

## Evidence model

- `Ready`: observed screen text or explicitly established requirement supports the entire expected result.
- `Draft`: reasonable, testable functional hypothesis suggested by controls or workflow but not observed. Examples: role selection, eye toggle, search button, filters, category navigation. Keep concrete proposed expected results and concise blocking questions; do not eliminate functional coverage just because the source is a screenshot.
- Never invent exact errors, default selections, format thresholds, hidden permissions, persistence or other business rules. A placeholder is not a format specification. Unsupported alternatives belong in questions, not arbitrary assertions.

## Design

1. Extract observed elements, explicit promises and meaningful interaction opportunities. Explore relevant positive, negative, boundary, state, role, navigation and integration paths.
2. For each candidate identify its distinct defect signal, expected outcome, proof observation and source or defensible hypothesis. Avoid observation-only cases and standalone checks of each label.
3. Consolidate related screen composition into one representative Smoke; parameterize repetitive cases testing the same obligation, but preserve distinct business outcomes, boundaries and failure modes. No arbitrary reduction of broad coverage.
4. Write concise, independent steps with one expected result per action. Use only necessary preconditions and actual test data. Do not append login to each validation case or demand a full-catalog scan to prove absence.
5. Internally retain source traceability (`obligations`) and material unknowns (`questions`). `reason`, `proves`, and `proof_observation` are internal generation metadata, **not Qase descriptions**.
6. Prepare JSON following [schema.md](references/schema.md). Validate and render with scripts. Fix errors and manually review duplication/coverage before saving.

## Persistent handoff (mandatory)

For each requested feature, choose a stable lowercase slug, e.g. `registration`, `homepage`. Write both canonical files in the project workspace:

- `qa-artifacts/case-design/<slug>/cases.json`
- `qa-artifacts/case-design/<slug>/cases.md`

JSON must include all cases, obligations and questions. Markdown is a readable rendering of exactly that JSON. Do not write inside `.cursor/skills/`. Use `python scripts/save_bundle.py <input-json> <slug> --workspace <project-root>` after successful validation; it writes both outputs and updates `qa-artifacts/case-design/latest.json` with the most recent successful feature and file paths. For multiple features, save each separately. Do not report success unless saved files exist and validate. The Publisher automatically consumes these files; the user never transfers them manually.

Return the generated cases in chat plus saved paths and count. Do not use the chat as the sole persistent store.
