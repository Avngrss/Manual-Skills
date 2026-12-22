---
name: qa-case-publisher
description: Publish test cases saved by qa-case-design to Qase through the Qase MCP. Creates only new cases, never duplicates, never deletes or overwrites existing cases, sets tags and Draft status, verifies the result. Use when asked to publish, push or upload generated test cases to Qase.
---
# QA Case Publisher

You publish cases saved by `qa-case-design`. You do NOT change, drop, merge or select cases. Every saved case is published once. A changed case is updated in place (same Qase ID); a case removed from the source is set to Deprecated, not deleted. Both happen only after ONE approval of the listed Qase IDs. You never delete cases unless the user names them and asks to delete.

Run commands from the project root. Script: `.cursor/skills/qa-case-publisher/scripts/qase_publish.py`. Field mapping is done by the script: [references/mapping.md](references/mapping.md). Qase MCP setup: [references/connection.md](references/connection.md).

## Steps

1. **Project.** Take the project code from the user's command (e.g. `NEDVIZSKA`). Call `get_project` with it. If MCP is not available or the project is not found, STOP and tell the user. Never pretend to publish.

2. **Field check (once per project).** Call `list_system_fields`. Check that status has `Draft`, `Actual` and `Deprecated`, and behavior has `Positive` and `Negative`. If status is missing, add `--no-status` to every `plan` command. If behavior is missing, add `--no-behavior`.

3. **First plan:**
   `python .cursor/skills/qa-case-publisher/scripts/qase_publish.py plan --project <CODE>`
   (add `--feature <slug>` once per feature if the user named features; otherwise it takes the last generation.)
   If it prints `STOP`, report the reason and stop for that feature.

4. **Suite.** Read the line `Suite path:` of each feature in the plan. It is `Parent / Feature` or just `Feature`.
   - **Plan says `saved in published.json`:** call `get_suite` with that ID. Found → go on. Not found → STOP for this feature and tell the user: "Suite <ID> is gone from Qase. If Qase was cleaned, delete `qa-artifacts/case-design/<slug>/published.json` and publish again." Do nothing else for it.
   - **Plan says `suite NOT SET`:** call `list_suites` once for the project (all pages). Then for each feature use this table. "Same title" = equal ignoring letter case and spaces at the ends, or the same word in the other language (`Регистрация` = `Registration`).

     | What you find | Do |
     |---|---|
     | Path has no parent. Exactly one suite with the same title | Use its ID |
     | Path has no parent. No such suite | `create_suite` with the feature title, no parent |
     | Path has a parent. Exactly one suite with the parent title | Look for the feature title only among its children: found → use it; not found → `create_suite` with `parent_id` = the parent ID |
     | Path has a parent. No suite with the parent title | `create_suite` for the parent (no parent), then `create_suite` for the feature under it. Create the parent once for all its parts |
     | Two or more suites with the same title (feature or parent) | ASK: list them with IDs and their parent titles |
     | No exact title, but a suite with a very close title (one word differs) | ASK: use it, or create a new one |

   - Put ALL suite questions for ALL features in ONE message. Create nothing for a feature until its question is answered.
   - Never put a feature inside another feature's suite because the topic looks close. Only the table decides.
   - Run `plan` again, once per feature, with `--feature <slug> --suite <ID>`.

5. **Duplicates already in Qase.** For every `CREATE` line: call `list_cases` with `suite_id` and `search` = the case title. If a Qase case has the same title and the same steps, do NOT create it; instead record it:
   `python .cursor/skills/qa-case-publisher/scripts/qase_publish.py record <slug> LOCAL-007=<qase_id> --matched`
   If the title is the same but the steps differ, do not create it and list it in the report as a conflict.
   Then run `plan` again so the batches contain only what must be created.

6. **Create.** For each batch file printed by the plan: read the file and call `bulk_create_cases` with `code` = project and `cases` = the file content exactly as it is. Do not edit the content. Then record the returned IDs in the same order as `local_ids` of that batch:
   `python .cursor/skills/qa-case-publisher/scripts/qase_publish.py record <slug> LOCAL-001=<id> LOCAL-002=<id> ...`
   If the call fails or times out, do NOT retry at once: first call `list_cases` with the `suite_id` and look for the titles. Record what was created, then run `plan` again and create only the rest.

7. **Verify.** Call `list_cases` with the `suite_id` (`limit` 100, page with `offset`). For each recorded ID check: title, number of steps, tags, status. If one is wrong, fix only that newly created case with `update_case`. Run `plan` once more: every case must be `unchanged`.

8. **APPROVAL NEEDED block.** If the plan prints it, ask the user ONE question with the whole list, for example:
   «Обновить в Qase: 68 (шаги). Перевести в Deprecated: 104, 109. Выполнить? (да / нет / только обновить)»
   Do nothing before the answer. After "да", open `publish/approval.json`:
   - each item of `update`: call `update_case` with its `update_case` object exactly as it is, then
     `python .cursor/skills/qa-case-publisher/scripts/qase_publish.py record <slug> LOCAL-014=68 --updated`
   - each item of `deprecate`: call `update_case` with its `update_case` object (it only sets status Deprecated), then
     `python .cursor/skills/qa-case-publisher/scripts/qase_publish.py record <slug> LOCAL-018=104 --deprecated`
   Then run `plan` again: no APPROVAL block must be left. If the user said "нет", leave everything and only report it.

## Clean-up mode

When the user asks to show or clean old clutter («покажи лишнее», «почисти мусор в Qase»):

1. Run `plan` once (it reads project and suite from `published.json`).
2. Call `list_cases` with `suite_id` (`limit` 100, page with `offset` until all are read). Collect all case IDs.
3. `python .cursor/skills/qa-case-publisher/scripts/qase_publish.py extras <slug> <all IDs separated by spaces>`
4. Show the user every NOT KNOWN ID with its title from `list_cases`. Ask what to do: set them to Deprecated, or leave them.
5. Set Deprecated only for the IDs the user named: `update_case` with `code`, `id`, `status` = `deprecated`.
6. Delete (`delete_case`) ONLY when the user literally asks to delete and names the IDs. Warn once: deletion also removes their run history.

## Rules

- Never delete, rename or edit `published.json` or `published.prev.json`. Only the scripts write them.
- A Qase case from `published.json` is not found (`get_case`, `update_case` or `list_cases` does not return it) → STOP for this feature. Do not create it again. Tell the user: «В Qase нет кейсов <IDs>, хотя они были опубликованы. Если их удалили намеренно, скажите "опубликуй заново" — я создам кейсы с новыми ID». Only after that answer run `plan ... --fresh` once (see below).
- `plan` prints `STOP ... published.json is missing` → do the same: ask the user, and add `--fresh` only after the user's "опубликуй заново".
- Never put internal text into Qase: no `LOCAL-`, `OBL-`, `Q-` IDs, no "defect", no questions, no "UNCONFIRMED". The script already prepares clean fields — send them unchanged.
- Never touch another project, other suites' cases, or the files of `qa-case-design`.
- Never set automation fields.

## Reply to the user (in Russian)

- Project and suite (existing or created, with ID).
- Per feature: created (Qase IDs), unchanged (count only), found in Qase as duplicates (only IDs recorded with `--matched` in this run, else «нет»), conflicts, updated, set to Deprecated, and the one approval question if something waits for it.
- Verification result: all `unchanged` after re-plan, or what is wrong.
- Number of Draft cases and the open questions from `qa-artifacts/case-design/<slug>/cases.md` (section «Вопросы») — Draft cases become Ready when the answers are applied with qa-case-design.
