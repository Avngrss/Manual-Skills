# Qase: safe optional publication

Only after the user explicitly asks for Qase publication preparation:

1. Discover available Qase MCP tools and live project/suite schemas. Do not assume access, field names, project IDs or credentials. If unavailable, report the blocker and do not claim publication.
2. Read existing cases in the selected project/suites and compare scenario obligations, steps and expected results, not only titles. Produce a no-write preview with `Create / Update / Skip / Blocked`, existing IDs where known and target suite for each selected local ID.
3. Request explicit approval of that precise preview. Unresolved Draft cases remain Blocked unless the user explicitly approves their publication and assumptions. Ambiguous duplicate matches are Blocked, not automatically created.
4. After approval, recheck material conflicts and perform only authorized creates/updates. Never delete or silently relocate existing cases. Preserve existing automation ownership/status fields and other unrelated fields.
5. Report actual returned Qase IDs and counts of Created/Updated/Skipped/Blocked/Failed. Reconcile partial successes before retrying to avoid duplicates.

`Automate` is an advisory recommendation, not an automation backlog or implemented status. New cases remain Manual/not queued unless separately approved. Do not place tokens in the skill or in version control.
