# Final quality gate: scenario, execution, evidence, automation, suite

Apply after candidate generation and before user output. This is an **internal review**, not an additional verbose section in the response. Work across any domain or interface.

## A. Scenario selection: does this case deserve its own place?

- State the unique obligation, risk, decision branch, partition, boundary, role or state transition it protects. If another case already proves the same behavior with the same failure diagnosis, merge/remove unless a separate manual variation has real value. Do not merge distinct invalid input classes, separate operations, or different error handling merely because the controls are adjacent. Different input classes can share a case only if they exercise the same rule and remain individually diagnosable.
- Distinguish different *values of the same mechanism* from different *rules/mechanisms*. Keep representative cases plus important exceptions; do not mechanically create one case for each visible option.
- Do not remove distinct negative partitions, consequential edge cases, permission boundaries or recovery states just to shorten the suite. There is no target number of cases.
- A proposed test with no plausible failure impact or useful evidence should not be TMS: Keep merely because a control is visible.

## B. Execution: can manual QA follow the case?

- Each step names a concrete action and its result. No 'apply by the accepted method', 'if it did not update, click', or vague 'check everything'. If a plausible action is visible, write that concrete action as a clearly labelled Draft proposal, with the unknown trigger identified once below the case. Do not write `Шаг неисполняем`, `применить подтверждённым способом` or `проверить всё` as a case step. If no concrete interaction can be proposed, list a design question instead of an artificial case.
- Preconditions are independent, do not cite completion of other cases and do not repeat the first action.
- Distinguish **available** test data from **proposed fixtures**. Write 'Требуется подготовить...' for unprovisioned data; never claim example records, users, amounts, dates or states already exist. Suggested values are examples until confirmed.
- Prefer stable identifiers and controlled fixtures over a volatile first item or live totals. If complete execution depends on a missing fixture or rule, preserve the Draft with its exact prerequisite. Do not conceal an unknown action behind phrases such as "apply by the accepted method"; mark the exact step as awaiting interaction details.

## C. Evidence: does the assertion prove the objective?

- For each case identify the exact claim and observable evidence. A changed label, selected option, updated count or absence from the current page may not prove business correctness across the full data set.
- For exclusion or ordering claims, establish the scope of the examined set (entire result, controlled subset, page, batch, time window, etc.). Absence from one page is **not** proof of exclusion from all results when pagination/virtualization is possible.
- For computed, aggregated or externally supplied results, require an independent expected value or trusted contract/fixture. Do not compare two views whose semantics may differ without confirming their meanings.
- For security, verify the actual enforcement boundary. A UI-only check cannot prove server-side authorization, data isolation or injection resistance.
- For `Ready`, the essential expected result must be grounded and executable. For `Draft`, proposed results are clearly labelled; unresolved alternative product policies belong only in the clarification, never as a passing assertion.

## D. Automation: does Playwright add sufficient incremental value?

- Evaluate expected regression frequency/impact, independent oracle, controllable data/state, repeatability, external dependencies, timing, implementation and maintenance cost, and **incremental** signal compared with already selected automated cases.
- Recommend `Automate` for worthwhile repeatable cases; list ordinary missing fixtures as prerequisites, not as proof automation is impossible.
- Recommend `Conditional` only when a material decision changes **whether automation is worthwhile/feasible**, not merely because a good automation candidate is currently Draft or requires ordinary fixtures, a route, or approved expected behavior.
- Recommend `Manual` when exploratory or subjective human judgment dominates, or when a useful TMS variant adds no incremental automated evidence. Name the reason and overlapping case when relevant.
- Do not infer that every high-priority case must be automated, nor force a Manual quota. Do not mark planned automation as already implemented.

## E. Suite consistency and final decision

- Check for contradictory oracles, duplicated obligations, missing core positive/negative paths, relevant boundary and interaction gaps, and excessive speculative cases.
- Confirm the selected automated subset is a defensible regression portfolio, not simply every case that can be clicked.
- Ensure `TMS: Keep` means worth preserving after review, `TMS: Review` means value or product rule unresolved; neither makes a Draft approved.
- Output only the selected cases, brief coverage, automation summary and material questions. Do not expose this checklist unless asked.

## Consistency rules

- `Ready` means approved/executable expected behavior, **not** that a screenshot happened to show a state. A visible sample does not establish mandatory attributes across every record type. Do not assert a displayed selection is the default without evidence of a fresh initial state. Do not generalize a few visible records to every possible record type.
- `Draft` can be `Automation: Automate`: its design needs approval, while automation investment can already be recommended.
- Keep different failure classes separate when their validation paths differ, even if both involve the same input field.
- Do not omit a high-value navigation/return/recovery scenario solely because the screenshot does not show its mechanism; include a carefully labelled Draft if justified.

## Report integrity

- Verify that each case ID appears once in exactly one automation category; summary counts equal the number of case definitions.
- Do not silently classify an entire Draft suite as `Conditional` because the business rule or fixtures have not yet been supplied.
- The final response should be a usable case set, not a catalogue of non-executable placeholder steps.

## Final evidence and portfolio checks

- **Discriminating evidence:** ask whether the observed result would also be possible if the claimed obligation were violated. If yes, the check does not prove the claim. A failed login with an invalid identifier does not prove a registration record was never created. To claim non-creation, use a trusted state source; otherwise assert only the visible rejection.
- **Partial authority:** use explicit rules visible in supplied material as confirmed premises (e.g. minimum length), while keeping unknown presentation or persistence details separate. Do not discard a confirmed rule merely because the full case remains Draft.
- **Data-mutating suites:** assess shared provisioning of unique identities/records, test isolation, repeatability, teardown and cleanup, and the aggregate cost of a suite. Distinct TMS cases may be covered by a shared automated workflow or parameterized implementation without prescribing its code. Avoid claiming each TMS case requires its own automated file.
- **Report audit:** enumerate the actual case IDs, assign each to exactly one automation category, and calculate totals from those lists. If counts cannot be verified, omit numbers instead of guessing.

## Automation selection audit: reject automatic 'Automate'

For each Automate recommendation, require a one-sentence **marginal value argument**: what distinct defect or rule is protected that the chosen automation portfolio would otherwise miss, and why is recurring automation worth its maintenance? 'Easy to automate', 'stable UI', and 'separate control' alone are insufficient. Compare related cases before selecting. Keep useful low-ROI variants as Manual rather than treating Manual as a failure. Do not invent a target ratio; if most are Automate, the justification must still hold case by case.

## Five final consistency constraints

1. Similar actions are not duplicate evidence: opposite sort directions, open-ended buckets, and inverse state transitions may catch independent defects. Claim overlap only when an already selected automated case would fail on the same defect.
2. Do not assign Manual just because a case is visual or involves a mouse. Stable machine-observable UI state can be cheap, valuable automation. Manual requires concrete human-judgment or marginal-ROI justification.
3. Separate independent business obligations when they require different setup, oracle or diagnosis; do not merge data persistence with downstream reuse solely because they involve the same field.
4. Ready requires all three: grounded expected rule, concrete executable action, and discriminating observable evidence. A confirmed rule alone is insufficient if the result cannot be observed.
5. Draft is requirement/execution readiness; Conditional is uncertain **automation value or feasibility**. They are independent.

Also reject conditional steps, alternative passing oracles and circular preconditions.
