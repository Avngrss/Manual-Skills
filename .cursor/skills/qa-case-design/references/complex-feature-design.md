# Complex feature test-design pass (internal, before cases)

The goal is **behavioral coverage**, not one test per visible widget. Do not print this entire inventory by default. Select only scenarios with distinct product risk, decision branch, failure mode or evidence value. Preserve enough cases for TMS even when automation ROI is low.

## 1. Inputs and partitions

For each meaningful input, identify valid/invalid classes and whether it is optional, required, single/multi-select, free-text, numeric or range. For price ranges, consider lower-only, upper-only, both, equal limits, inverted limits, negative, zero, nonnumeric and fractional inputs **where applicable**. If the UI prevents entry, test that control behavior rather than inventing a server error. Numeric thresholds (min/max/step) require a source; mark unknown thresholds as questions, not fabricated cases. For text search, consider no matches, empty input, clearing, special characters and long strings based on plausible risk; do not treat a rejected string as proof of injection resistance.

## 2. Interactions and decisions

Construct a small internal decision table for conditions whose combinations change behavior. For real-estate search examples: property type x room count, city x metro, price x currency, transaction type x available filters, chip x main filter. Consider incompatible combinations and transitions from previously selected values. Select representative interactions or pairwise combinations only when a failure mode differs. Do not blindly create a Cartesian product or assume all filters use AND until supported. If a business rule is unknown, draft the scenario and ask the exact question.

## 3. State transitions

For each stateful control, consider initial -> selected -> applied -> changed -> removed/reset -> restored; navigation away/back; refresh only if persistence matters; list/map mode and map movement if relevant. Distinguish filter selection from filter application. Avoid conditional actions such as 'if results did not update, click Apply' inside a single executable case: confirm the application trigger or propose separate Draft branches.

## 4. Failure, recovery and empty states

Consider empty results, invalid range, failed request, retry, stale loading, inconsistent views, and permission failures when material. A zero-results fixture must be controlled; a live catalog may change. For voice input, permission denied/unavailable microphone can be more valuable than a single happy utterance. Avoid adding unsupported tests for every speculative failure.

## 5. Evidence routes and oracles

- Filtering: prove returned records satisfy the rule using trusted fixture metadata or independently verified fields; a changed count alone does not prove correctness.
- Sorting: verify ordering across several known records using a stable comparison key and currency; sorting by price/m2 needs a trustworthy area and price source, not merely a selected sort label.
- Pagination/counts: distinguish total results, loaded page size, map viewport count and cluster count. Do not require equality without confirmed semantics.
- Cards/details: use stable listing ID or controlled fixture, not 'first card' in a live changing feed.
- Map: distinguish visual clusters from list membership, zoom behavior and viewport search; use controlled geo data if automated.
- Currency: distinguish currency selector for filtering from card display currency and exchange conversion; never infer conversion from symbol changes.
- Security: only assert the specific observed boundary, not a broader protection claim.

## 6. Select and review

For every proposed case, record internally: risk, technique, confirmed/proposed oracle, distinct failure signal, test data, and incremental automation value. Remove cosmetic trivia and duplicate evidence. Keep manual cases when human judgment genuinely adds value. Assign `Conditional` for uncertain business rules or inaccessible independent oracles; missing routine fixtures alone are automation prerequisites, not a reason to downgrade.

Before finalizing, ask: Did I cover input classes, meaningful boundaries, interacting conditions, apply/change/clear state, empty/error recovery, and evidence strength? If a dimension is irrelevant, omit it. The output should be **better selected cases**, not necessarily more cases.
