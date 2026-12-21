# Two Skills for Cursor: definitive bundle

Copy both directories from `.cursor/skills/` into the same location in your Cursor project, replacing only:
- `.cursor/skills/qa-case-design/`
- `.cursor/skills/qa-case-publisher/`

Do not delete other Skills. Keep the existing Qase MCP connection; this archive does not modify `.cursor/mcp.json`.

1. Run `qa-case-design` on the screenshot/requirements. It saves validated JSON/Markdown under `qa-artifacts/case-design/<feature>/` and updates `latest.json`.
2. Run `qa-case-publisher`: "Publish the latest generated cases to Qase NEDVIZSKA". It reads the files automatically, publishes all nonduplicated cases with tags and verifies them.

The Publisher does not filter for TMS/automation. Qase descriptions are cleaned of generator metadata; original JSON remains unchanged. Draft cases are marked with `source_draft`, not verbose banner text.

For already published clutter: do not run a second create. Request a review of exact existing Qase Case IDs before updating them in place. The Publisher does not automatically overwrite existing cases.
