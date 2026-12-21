# Test design selection

Choose a technique because the feature has the corresponding risk, not because a fixed checklist says to use it.

- **Equivalence partitioning:** behaviorally distinct valid/invalid input or actor classes.
- **Boundary value analysis:** known min/max and adjacent values; no fabricated thresholds.
- **Decision tables:** interacting rules, precedence and exceptions; representative combinations.
- **Pairwise:** reduce combinatorial input sets only when pair interactions are a reasonable risk model; don't assume pairwise is sufficient for higher-order business constraints.
- **State transitions:** allowed/forbidden transitions, retries, reversals and terminal states only when a lifecycle exists.
- **Error guessing:** credible defects suggested by data formats, integrations, user actions and prior incidents.
- **Permissions/security:** access enforcement, data isolation, sensitive information, misuse and trust boundaries as applicable; do not claim a narrow UI check proves broad security.
- **Reliability/recovery:** failures, partial operations, retry/idempotency and consistency when side effects exist.
- **Accessibility/usability:** keyboard, focus, error communication and assistive access when relevant to the interface; not mandatory for non-UI functions.

## Coverage selection

Select a sufficient suite with distinct business or technical evidence. Keep cases separate when they test different validation branches or outcomes. Merge true duplicates. For any proposed combination, identify what interaction-specific defect it detects. For an unknown product decision, write a Draft candidate and a precise question rather than a fake approved rule.
