# Universal TMS and automation selection

## Two independent decisions

- `TMS: Keep`: a distinct, worthwhile scenario for regression/manual execution **after approval**. `TMS: Review`: case value or rule needs a product decision. Draft + Keep is not permission to publish as accepted.
- `Automation: Automate`: repeatable, high-value regression with controllable setup, stable observable oracle and reasonable implementation/maintenance cost. Missing ordinary fixtures or endpoints are **prerequisites**, not grounds for Manual.
- `Automation: Manual`: human exploration, subjective judgment, volatile environment or poor marginal automation ROI makes manual execution preferable. Give a specific reason.
- `Automation: Conditional`: a product/technical decision genuinely changes whether automation is worthwhile, or an independent oracle/controllable setup remains infeasible or disproportionately costly even after normal preparation. Name the decision. An unknown expected result can make the **case Draft** without automatically making its automation recommendation Conditional.

## Whole-suite selection

1. Choose automated tests for core obligations and distinct failure modes first.
2. For each additional candidate, identify its **incremental regression signal** relative to already chosen automated cases. If it adds none, retain in TMS as Manual if useful and cite the overlapping local ID; otherwise merge/drop a genuinely redundant case.
3. Keep separate automated cases when different partitions, conditions, transitions, permissions or recovery behaviors justify them. Do not downgrade solely to meet a Manual quota.
4. Compare cost of stable data, external dependencies, timing, environment control, flaky behavior, evidence strength and maintenance against repeated manual effort.
5. Distinguish technical ease from proof: a selected UI option, changed count or sorted-looking first row may not verify the actual rule. If an independent oracle is feasible with ordinary fixtures, recommend Automate with prerequisites even while the case is Draft. Use Conditional only when the oracle itself may be unavailable, disproportionately costly or product-dependent.
6. Recommendation is **not** implementation status. A not-yet-automated case remains `Automation Status: Manual` in Qase; use `To be automated` for approved automation candidates if supported.

## Testability notes

State only essential prerequisites (known records, roles, fixtures, controllable faults, stable identifiers, trusted expected values). Do not write Playwright code, locators or test architecture.

## Portfolio gate

After individual recommendations, revisit the **entire** selected automation portfolio. For every `Automate` case, name a unique regression signal, trustworthy oracle, feasible controlled setup, and plausible long-term ROI. Change to `Conditional` if obtaining an independent oracle or controlling a dependency is genuinely uncertain or disproportionately costly. An ordinary missing test account, controlled record, endpoint, or approval of an otherwise well-defined behavior is a prerequisite, not automatically Conditional. Keep valuable non-automated cases in TMS.

## Explicit decision examples (illustrative, not domain rules)

- A deterministic filtering or sorting regression using controllable records is generally `Automate` even when those records have not yet been provisioned. Mark the case Draft until its expected rule is approved.
- A calculated result with no accessible independent basis may be `Conditional` until a feasible oracle is identified.
- A browser interaction requiring subjective evaluation may be `Manual`; do not assume all permission dialogs are impossible to automate.
- A valuable scenario absent from the screenshot may be retained as a Draft candidate if the feature's lifecycle implies a material risk; do not claim the operation exists.

## Data lifecycle and implementation grouping

When recommended cases create or change state, evaluate the automation **portfolio**: unique test data, isolation, repeatability, cleanup, and shared setup cost. A high-value scenario may remain `Automate` with those prerequisites. Separate TMS case IDs do not require separate Playwright files: a common fixture, parameterized implementation, or a coherent state-transition flow may cover multiple approved obligations if each remains observable and diagnosable. This is a selection note, not an instruction to implement automation.

## Explicit selection policy (mandatory)

Automation is an **investment decision**, not a synonym for executable. Assess each case on four qualitative axes: (1) consequence and likelihood of regression; (2) unique evidence beyond selected automated cases; (3) run frequency and manual repetition saved; (4) setup, flakiness, external dependencies and maintenance burden. Avoid fabricated numerical scores.

Select `Automate` when the net recurring value is convincingly positive. Select `Manual` when the scenario remains worth storing/executing in Qase but its **marginal** automated signal is weak or its human assessment is more effective. Select `Conditional` only when a specific unresolved decision or unusually hard oracle/control could reverse the investment decision. Ordinary missing fixtures or pending approval keep the case Draft, not automatically Conditional.

Examples of deliberate selection, **not domain-specific rules**:
- Multiple equivalent invalid inputs in one validation class: retain meaningful variants for manual/targeted runs, automate representative boundary/partition checks.
- Two independent validation branches or business constraints: usually both deserve automation.
- Repeated cosmetic smoke checks already exercised by an end-to-end core path: retain one targeted smoke if valuable, avoid duplicating all UI assertions in multiple automated tests.
- Visual usability, human interpretation of complex graphics, occasional browser/device-specific behavior: often Manual. But stable UI structure can still be cheap Automate; visual does not automatically mean Manual.
- High-impact, deterministic state changes with independently observable results: usually Automate.
- Third-party map, voice, volatile data or multi-system workflows: decide from actual control and maintenance cost; not automatically Automate or Manual.

## Required portfolio review

After all cases exist, compare every Automate candidate with the already chosen portfolio. If the same defect would be caught with the same evidence, explain the new value or reclassify it Manual (when useful in TMS), or remove a true duplicate. Explicitly consider the value of separate automated tests versus a shared parameterized run; do not prescribe code. Reassess Manual cases for missed high-impact coverage. The output summary must show **why** representative cases were automated and why others remain manual, not merely their counts. A suite with nearly every case Automate is acceptable **only if** this challenge finds distinct, recurring regression value for almost every one.

## Handoff to the existing Playwright Kit

The recommendation is **preliminary QA portfolio advice**, not the Kit's implementation decision. Keep one manual TMS repository. Do not split suites or rewrite cases in Playwright syntax. Do not select API/UI/E2E routes, mark cases already automated, or assume the Kit `/plan` will filter an entire Qase folder by recommendation. The Kit processes the supplied cases and can assign Not now, Postponed, Blocked or Cannot be automated according to its own rules. The user approves the final implementation plan.

Do not set Qase `To be automated` solely from this skill's `Automate` recommendation. Only an explicit approved automation backlog selection may change that flag.

## Anti-overcorrection

Do not artificially increase Manual counts. A cheap deterministic visibility toggle can merit Automate; an opposite sorting direction may protect an independent regression; a distinct recovery transition can warrant automation even when the normal happy path is already automated. Conversely, an expensive external map or subjective document-content review may remain Manual. Use concrete incremental defect coverage and actual cost, not superficial resemblance or category labels.
