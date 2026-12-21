# Final quality review (internal; mandatory)

Purpose: deliver a curated, executable-when-approved manual QA suite with minimal user editing. This is a **selection gate**, not another test-design technique or a target case count. Apply universally to any domain.

## 1. Select cases, not every idea

For each candidate identify the precise obligation, independent defect signal, risk and evidence. Compare it with the entire suite. Keep a distinct business rule, failure class, important boundary, role boundary or meaningful state transition. Merge true repetition when the same setup, oracle and defect are checked twice. Remove trivial cosmetic variations and speculative low-impact ideas with no established behavior. Never remove important negative, security, integration or recovery coverage solely to shorten output. Where an obligation is material but its policy is unknown, retain a useful Draft or a blocking question as appropriate.

## 2. Draft usefulness and executability

A full Draft case needs a meaningful test objective, a concrete proposed interaction and a defensible proposed result, even if unapproved. If all that can be written is `expected result to be decided`, and the scenario's existence/value is itself unclear, record a short product decision instead of a full case. For genuinely important but undecided behavior, keep a Draft with explicit alternatives **only in the clarification**, not as multiple passing outcomes. No `if available`, `by the confirmed method`, conditional steps, circular preconditions or unspecified test data masquerading as prepared fixtures. A `Ready` case must have a grounded rule, executable steps and a discriminating observable oracle.

## 3. Evidence and business impact

Ask whether the observation could occur even if the claim were false. If yes, narrow the assertion or identify a trusted independent evidence source. Separate UI appearance from persisted state, rejected submission from absence of a record, a visible page from a complete result set, and a selected sort label from correctly sorted values. Do not demand external data access when a narrower UI assertion is all the case actually promises. Do not overstate a screenshot as proof of default or universal data requirements.

## 4. Portfolio-level automation economics

Select automation for recurring, high-value **independent evidence**, considering frequency, severity, setup/isolation/cleanup, stability and maintenance. A distinct TMS case does not require a distinct Playwright test: shared fixtures, parameterization and coherent flows may cover multiple obligations, provided failures remain diagnosable. A separate branch is not redundant merely because it uses the same widget. Manual is for real human judgment, lower incremental automation value or disproportionately costly maintenance, not a quota or a visual label. Conditional means the *investment decision* depends on unresolved feasibility/value; a Draft with ordinary missing fixtures can still be Automate. Explain the marginal value or overlap briefly; do not produce long repetitive reasons.

## 5. Final delivery audit

- Trace every material source-backed promise to a selected case or one consolidated blocking decision; do not lose cross-feature effects.
- Remove duplicate cases and duplicate open questions; prefer one question that resolves multiple Drafts.
- Verify all steps have corresponding, meaningful expected results; no weak `may appear` or alternative passing assertions.
- Verify case IDs are unique and each appears in exactly one automation group; counts must match.
- Present cases, a short coverage/automation summary, and only **material product decisions required for approval**. Do not expose internal matrices, rejected candidates, repetitive prerequisites or a self-review essay unless requested.
- Preserve the Kit boundary: recommendations are advisory; do not publish Drafts or set Qase `To be automated` without separate explicit approval.
