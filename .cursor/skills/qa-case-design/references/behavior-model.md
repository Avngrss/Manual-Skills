# Universal behavior model (internal)

Before generating cases, derive a compact feature model. For each dimension decide **applicable / not applicable / unknown**. Do not assume a UI, account, transaction, database or lifecycle exists. Avoid printing this checklist unless asked.

1. **Actors and obligations:** who initiates the behavior, intended outcome, business impact, scope and source of acceptance criteria.
2. **Inputs and equivalence classes:** types, required/optional, valid/invalid, missing/null/empty, normalization, encoding, precision and documented constraints. Include negative/zero/fractional/oversized values only when meaningful for the actual type. Do not invent min/max.
3. **Boundaries:** below/at/above *known* thresholds; time, count, money, size, capacity, length or cardinality when relevant. If unknown, propose a question rather than fake data.
4. **Conditions and interactions:** decision tables for rules that depend on multiple factors; use pairwise/representative combinations where appropriate, not all permutations. Consider incompatible conditions, precedence and conditional applicability.
5. **States and transitions:** initial, created, modified, submitted, accepted/rejected, cancelled/expired/retried or other states **only if present in the feature**. Consider repeat, rollback, cleanup, return and restoration as applicable. Do not assume a logout or reset exists.
6. **Roles and trust boundaries:** actor-specific permissions, ownership, separation of duties, cross-user/tenant access and authorization at the enforcing boundary when relevant. Do not infer security from hidden UI controls.
7. **Data and side effects:** persistence, uniqueness, integrity, consistency, idempotency, external effects, asynchronous processing and concurrency only if the feature entails them.
8. **Failures and recovery:** invalid input, service errors, timeouts, partial completion, retries, stale state and user recovery where consequential. Distinguish request rejection from unknown completion after lost response.
9. **Observability and oracle:** identify an independent basis for the expected result and what evidence the test can observe. UI text, API response, stored record, event, audit log or downstream effect prove different claims. Prefer controlled fixtures over live first results and volatile counts. Do not require equality between metrics with different semantics.
10. **Scope and value:** prioritize core behavior, important negative partitions, consequential boundaries and distinct interactions. Omit irrelevant categories and cosmetic variants. Document only material open decisions.

For every proposed case, privately answer: What obligation? Which risk/technique? Which source supports the oracle? What unique defect would it catch? How would manual execution and later automation observe it?
