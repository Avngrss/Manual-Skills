# v7: final selection, uncertainty and automation gate

Apply to all candidates together before numbering. Keep the existing case template and Qase field semantics unchanged.

## 1. TMS selection, not test-data enumeration

For each candidate state: the independent obligation/risk, the unique defect it can reveal, and why an existing case cannot reveal it with a diagnosable outcome. Keep it as a separate TMS case only if the answer is concrete. Consolidate variations that exercise one rule into a parameterized data set or one case with explicit examples, **without** erasing distinct failure mechanisms, roles, permission boundaries, important boundary conditions or negative classes. Never enforce a numeric cap or a Manual/Automate ratio. Do not promote a low-value case to TMS merely because it is easy to automate. Mark a genuinely valuable but context-dependent case for review, not automatic deletion.

Examples: a price-range case can cover representative valid bounds; reversed bounds and nonnumeric input may remain separate if they have distinct validation behavior and failure impact. Empty email and empty password may remain separate if field-level validation differs; an additional both-empty case needs its own expected failure signal, not just the same generic login rejection. A single SQL-looking string submitted to a form does not by itself establish injection protection; include a security case only when its threat, execution path and observable evidence are meaningful.

## 2. Unknown behavior: three classes

- **Established obligation, known oracle:** Write a case; Ready only if its actions, outcome and basis are supported sufficiently to execute and judge. A screenshot establishes visible content, not hidden behavior.
- **Established obligation, unresolved detail:** Write a case with a concrete core expected result, Draft if the missing detail prevents reliable execution or pass/fail. Do not make every unknown cosmetic message, equal-price tie-break or navigation implementation detail a blocking question when the core can be judged. Never label unobserved behavior Ready solely because it seems obvious.
- **Unestablished hypothesis:** Do not generate a fully specified Draft case solely from a visible icon or plausible feature. Record one concise, grouped clarification if the risk matters; otherwise omit. Do not invent fixture availability, server contracts, product decisions or follow-up screens.

Keep the user-facing open questions only for decisions that change the expected outcome, feasibility or acceptance of selected cases. Group one product decision once rather than repeating it under dozens of cases. A case can refer to the shared decision identifier briefly if needed.

## 3. Automation portfolio review

Classify recommendations independently of TMS retention and Ready/Draft. **Automate** only if the case adds worthwhile regression protection and a stable controllable setup, reproducible action, trustworthy oracle and reasonable maintenance path are identified or realistically available. Use **Conditional** when material prerequisites such as fixtures, independent rate/calculation oracle, map coordinates, reliable clustering, third-party permissions or cross-system access remain unresolved. Use **Manual** when the human signal or setup economics dominates. Draft does not mechanically imply Manual, but do not label speculative map/geo/AI behavior Automate without a plausible deterministic route.

Consolidate implementation suggestions at suite level: multiple TMS cases may be covered by one data-driven Playwright test; do not promise one automation script per case. Automation recommendation never sets Qase automation backlog/status fields.

## 4. Final internal check

Audit retained cases for nonduplicated regression value, supported evidence, independent execution, meaningful expected outcomes, justified automation economics, and consolidated blocking decisions. Remove candidates that fail. Recompute all counts/IDs after edits. Return the selected cases, not the rejected candidate inventory or a long self-review log.
