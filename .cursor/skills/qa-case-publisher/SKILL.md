---
name: qa-case-publisher
description: publish all already generated qa test cases into qase via official mcp, preserving maximum coverage, original steps and expected results, assigning meaningful tags, choosing or creating suites, preventing duplicate reimports, and verifying every write. use when asked to push or publish generated cases to qase.
---
# QA Case Publisher: coverage-preserving publishing

**Two skills, two commands.** `qa-case-design` generates all meaningful cases; this skill publishes **all supplied generated cases**. Never edit, replace, re-run, or filter the generator or its outputs. Do not select a smaller TMS subset: a separate automation skill will make later selections. Do not impose numerical caps or positive/negative ratios.

## Publish in one run

1. Read `qa-artifacts/case-design/latest.json` first to locate the last successfully generated feature. For "publish them" use the most recent generation; for explicitly named features (e.g. Registration and Homepage), locate each corresponding `qa-artifacts/case-design/<feature>/cases.json` and publish all named features. Do not silently publish unrelated older folders. Read the canonical saved case sets in full. Do not rely on chat history if files exist. Validate that `cases.json` has `cases`, `obligations`, and `questions`, and that `cases.md` is present; use JSON as the source of truth. If no saved files exist, stop and request that the generator be run with persistence enabled; never silently use stale chat content. Read the latest explicitly supplied generated case sets in full. Preserve every unique case, including `Ready` and `Draft`. Preserve the actual scenario, required setup, meaningful test data, step order, actions and expected results. **Editorially normalize Qase presentation**: remove generator-only explanations, redundant prose, and fake test data, without changing test logic or omitting meaningful conditions. Keep unresolved decisions in source artifacts, not the Qase case body.
2. Confirm the named Qase project through official MCP. Read existing suites and all relevant existing cases (paginate) to prevent duplicate creation. Never touch another project. If MCP is unavailable, report a blocker, not a simulated publication.
3. Choose the most appropriate existing feature suite. If none exists, propose a clear feature-level suite name and parent, then **create the suite in this same Publish run** when the placement is unambiguous. Do not create one suite per test, rename old suites, or put unrelated features under Login. Ask only if the parent is genuinely ambiguous.
4. Check incoming cases for actual duplicates (same scenario, actions and oracle). Do not drop legitimate different boundaries, roles or defect signals. If an equivalent case already exists in Qase, **do not create a second copy**: report the existing Qase Case ID as matched. If an existing case differs materially, do not overwrite it; report the conflict and preserve the incoming case for explicit resolution. This is idempotent publishing, not coverage selection.
5. Map fields using [mapping.md](references/mapping.md). Every case MUST have meaningful tags: one feature tag (`registration`, `homepage`, etc.), one coverage tag (`smoke`, `regression`, `integration`, `boundary`, `negative`, etc.) and one provenance tag (`source_ready` or `source_draft`). A functional test can carry `regression`; do not mark every case `smoke`. Tags are lowercase snake_case, no spaces. Verify supported tag format/creation with MCP and use existing tags where equivalent. Do not hardcode obsolete enum IDs.
6. Publish **all nonduplicated incoming cases**, not just Ready. For Draft, use a supported Qase review/status field if available and the `source_draft` tag. **Never prepend `UNCONFIRMED / REQUIRES REVIEW` to title or description; never paste `D1/D2` questions or the generation rationale into Qase.** If no review field exists, keep only the provenance tag and preserve proposed expected results without claiming they are approved requirements. If Qase requires a field that cannot be mapped without inventing information, block only that case, explain why and continue with the rest.
7. The user's explicit Publish command authorizes ordinary creation of new cases, tags and necessary suites in the named project. No extra Audit/Prepare/Approve/Sync prompts. **Do not delete, move, or overwrite existing cases** without explicit approval of exact IDs and diffs.
8. Re-read every newly created case or verify via supported MCP responses; compare title, suite, steps, expected results, status note and tags. Do not retry a possibly successful create blindly after a timeout: re-query first. Report actual IDs, created/matched/blocked totals, suites and tags, and any partial failure.

## Qase case hygiene (mandatory)

- **Title:** human-readable feature and behavior, e.g. `[Регистрация] Отклонение некорректной почты`; no `LOCAL-001`, `D3`, status prefixes, or generator metadata. Qase assigns the real Case ID. Keep local IDs only in the source JSON and optional internal mapping/report.
- **Description:** optional, one short sentence only if it adds purpose not obvious from the title. Never paste `Причина выбора`, `Что доказывает успешное прохождение`, `Наблюдаемое подтверждение`, obligation links, source citations, status explanations or entire coverage reports.
- **Preconditions:** only necessary setup, not `открыт экран` if the first step opens it, not an abstract claim about known outcomes.
- **Test data:** only actual input values and fixtures required to execute. Never put `Эталонные подписи со скриншота` in Test data; visible labels belong in expected results. Omit the field when none is needed.
- **Steps:** concise `Action` and concrete `Expected result` per step. Avoid repeated prose or `Предполагаемый результат:` on every row. Keep all meaningful checks, including exact texts when the test is explicitly about copy.
- **Postconditions:** only if necessary for cleanup or durable final state; never repeat the last expected result.
- **Tags:** feature + coverage + `source_ready`/`source_draft` carry classification, not extra paragraphs in the case.
- Before write, review a sample of prepared cases for report-ready readability. After write, inspect saved Qase fields for leaked generator metadata and fix only newly created cases within the same approved publish operation.

## Quality checks

- Completeness: reconcile every input Local ID to one outcome: `created`, `matched_existing`, or `blocked` (with reason). No silent omissions. Report source file path and input case count for each feature.
- Semantics: concise editorial rewriting is allowed, but never change or omit test logic, data essential to execution, or expected outcomes. Preserve multi-step assertions.
- Tags: every created case has feature + coverage + provenance tags, and the saved Qase record confirms them.
- Safety: never touch `qa-case-design`, other Cursor skills or unrelated projects. No deletes or existing-case updates. Stop only affected writes on ambiguous matches, missing permissions, or unsupported required fields.

## Response

Answer in Russian. Briefly list target project, suite placements (existing/created), created Qase IDs, matched existing IDs, blocked cases with reasons, verification and tag examples. Do not produce a lengthy audit or request another command when publishing can proceed.

If asked only to audit or preview, perform read-only work. If asked to publish, actually use MCP write tools and verify results.
