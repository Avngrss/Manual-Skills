# Universal obligation and evidence audit

Perform this privately after candidate generation and before final selection. This is a generic consistency check for UI, API, data, workflows and integrations, not a feature-specific test catalog.

## Trace obligations

- Extract each material promise, rule, exception, actor condition, outcome, side effect and downstream consequence from all supplied sources. Include meaningful text in labels, helper copy, requirements, examples, API contracts and user descriptions, but distinguish a promise from a mere illustrative placeholder.
- Map each obligation to (a) a distinct selected test, (b) an existing test that genuinely proves it, or (c) a deferred question with a specific missing source, environment or policy. Do not silently drop an obligation because the next operation is on another screen or system.
- Avoid mechanically turning every visible label or speculative downstream possibility into a case. Prioritize material risk and independently verifiable behavior.

## Evidence discrimination

- For every claimed outcome, ask: could the same observation occur if the obligation were violated? If yes, replace or narrow the assertion. A failed follow-up action does not prove an earlier write did not occur; a changed display does not prove persistence; a record visible in one page does not prove full-set filtering.
- If a trusted state source is optional, do not embed `if available` as a test step. Use one definite oracle in the executable case; move optional stronger verification to prerequisites, a separate test or a clearly marked review note.
- Keep an unknown business policy in Draft clarification. Do not list alternative successful outcomes in the expected-result column.

## Automation portfolio and case structure

- Distinguish the manual TMS inventory from the automated **evidence portfolio**. Multiple independent TMS cases may be implemented by one shared, parameterized or stateful automated flow if each obligation remains observable and diagnosable. Do not recommend separate automation solely because there are separate TMS IDs.
- Conversely, do not mark a distinct failure branch Manual merely because another automated case touches the same control. Assess unique defect detection, frequency, setup, isolation, maintenance and human judgment.
- Split cases that mix independent obligations with different preconditions, failure causes or evidence routes; combine only a coherent end-to-end transition whose steps remain meaningful together.
- Review all selected `Automate` cases for marginal value and all `Manual` cases for important unprotected risks. `Conditional` means uncertain automation value/feasibility, not merely an unapproved expected result.

## Final suite integrity

- Confirm no material obligation was silently lost, no duplicated proof dominates the suite, and all expected results are evidence-grounded or labelled Draft proposals.
- Ensure `Ready` means a grounded rule, executable action and discriminating observable result, all three.
- Ensure the summary assigns every ID exactly once to an automation recommendation, without treating it as a Kit `/plan` decision or setting a Qase automation backlog flag.
