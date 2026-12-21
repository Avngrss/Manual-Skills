# Selection and evidence rules

- Identify each case's unique obligation, defect signal and practical failure impact. Merge input variants that test the same rule and lead to the same diagnosis; preserve distinct negative classes, boundary semantics, roles, authorization, meaningful state transitions and recovery. Do not delete for a target count.
- Treat an established rule with an unresolved minor UI detail differently from an unknown business rule. The former may be a usable case; the latter belongs in questions until a concrete oracle exists.
- A visible button is not evidence of its action. A visible statement such as "minimum 8 characters" is evidence of a stated product obligation, but successful execution remains unobserved.
- Distinguish a screenshot's current values from defaults. Do not use live counters as fixed expected values. Prefer independent data sources to merely comparing two UI surfaces.
- Avoid unnecessary chains: a registration case need not also test logout and login unless cross-flow integration is its unique purpose.
- TMS Keep means distinct and valuable manual regression coverage. TMS Review is for genuinely debatable standalone value, not a synonym for Draft or a substitute for agent selection.
- For security cases, identify a credible threat and meaningful observable evidence. Typing a SQL-looking string or HTML into a field alone does not prove injection or XSS resistance.
- Do not invent fixture IDs such as SALE-01 as if available; if proposed, clearly mark them as fixture requirements. Avoid demanding database access for ordinary UI checks when a simpler observable oracle suffices.
- Automation recommendations must account for fixture preparation, independent oracle, flakiness and maintenance. A conditional prerequisite is not already fulfilled merely because the agent wrote it down.
- Ask only product decisions that materially affect the retained cases. Consolidate common questions instead of repeating them under every case.
