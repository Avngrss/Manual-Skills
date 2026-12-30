# Two Skills for Cursor: qa-case-design + qa-case-publisher

## Install

1. Copy `.cursor/skills/qa-case-design/` and `.cursor/skills/qa-case-publisher/` into the same place in your project. Replace only these two folders; keep other skills.
2. Python 3.9+ must be on PATH (`python --version`). The scripts use only the standard library.
3. Qase MCP must be connected in Cursor: see `qa-case-publisher/references/connection.md`. This bundle does not change `.cursor/mcp.json`.
4. Add the lines of `.gitignore` from this bundle to your project's `.gitignore`.

## Browser (optional)

With a stand address the agent looks at the product before it asks you. Node.js 20+ and Chrome are needed. Create `.cursor/mcp.json` in the project with this text, then reload MCP. If the file already has `mcpServers`, add only the `playwright` part to it:

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": [
        "-y",
        "@playwright/mcp@0.0.88",
        "--isolated",
        "--init-page",
        "${workspaceFolder}/.cursor/skills/qa-case-design/scripts/stand_guard.ts"
      ]
    }
  }
}
```

`stand_guard.ts` makes the browser read-only: it blocks POST, PUT, PATCH and DELETE until you allow an action. You sign in yourself in the browser window. It protects from an accident, not from everything: a product that changes data by a GET link or a WebSocket is not covered. Use a test stand and a test account, never production.

## Use

| Command to the agent | What happens |
|---|---|
| «Используй qa-case-design. Сгенерируй тест-кейсы по материалам» + screenshot / story | First the agent shows a short list of checks and up to 12 questions with its guesses. Answer in one line: «ок, убрать 1.2, Q1 да, Q2 нет — …, Q3 не знаю». Then it writes cases in portions of 10. Questions found while writing are asked in one more short message. Cases are saved to `qa-artifacts/case-design/<feature>/cases.json` and `cases.md`; `latest.json` points to this generation. «Не знаю» keeps a question open for the product owner. |
| «Используй qa-case-design. Экраны: 1 главная, 2 результаты поиска, 3 объявление» + screenshots in this order | Each screen gets its own cases, plus the feature «Сквозные сценарии» (`<area>-flows`): 3–8 E2E cases that check the move between screens and that data arrives on the next one. Published with tag `e2e`. |
| «Используй qa-case-design. Сгенерируй тест-кейсы по кабинету. Стенд: https://…» + materials | The agent looks at the screens of the feature, asks fewer questions and marks what it saw. Where the stand differs from the materials it asks you; `cases.md` lists it as a possible bug. |
| «Используй qa-case-publisher. Опубликуй последние кейсы в NEDVIZSKA» | New cases are created in Qase (Draft → status Draft + tag `source_draft`), IDs are saved to `published.json`. A second run creates nothing new. |
| «Используй qa-case-design. Ответы: Q-003 — …, Q-007 — …» | Draft cases with all questions answered become Ready. The next publish asks ONE question: update these Qase IDs in place? |
| «Используй qa-case-design. История изменилась, обнови кейсы по registration» + the new text | The agent shows which lines of the story changed, which rules and cases they touch (with Qase IDs), the new checks, and what may break on related screens. Only these cases are edited. |
| «Используй qa-case-publisher. Покажи лишнее в Qase по registration» | Lists suite cases this feature never published (old clutter). You decide: Deprecated, leave, or delete by named IDs. |

## Files

```text
qa-artifacts/case-design/
├── latest.json                 last generation (all its features)
└── <feature>/
    ├── cases.json              source of truth (generator)
    ├── cases.md                readable copy (generator)
    ├── materials/              copies of the text materials, to see what changed next time (generator)
    ├── cases.prev.json         previous version (generator)
    ├── published.json          LOCAL-ID → Qase ID + hash (publisher) — never delete by hand
    ├── published.prev.json     its previous version (publisher)
    └── publish/                plan and batches of the last publish (temporary)
```

## What is protected

- The same check keeps the same `LOCAL-` ID across regenerations; the script refuses a reused ID for a different check.
- A changed case is updated in place (same Qase ID, history kept); a case removed from the source is set to Deprecated, never deleted. Both after one approval of the listed IDs. A case that comes back is restored from Deprecated.
- Deleting in Qase happens only when the user names the IDs and asks to delete.
- If published cases are missing in Qase or `published.json` is gone, publishing stops and asks; it creates them anew only after «опубликуй заново».
- The script works out the checks from the requirements (limits, classes of values, combinations, roles, statuses) and refuses to save while one has no case. Only you can drop a check.
- The validator refuses: a Ready case that stands on a guess, a case that does not wait for a question where the sources disagree, a deadline check without a way to prepare the record, «валидная почта» instead of a value, made-up message texts, expected results that name nothing visible, results that only say what is absent, open questions the user was never asked.
- Parts of a split feature go into one parent suite («Главная / Фильтры поиска»); a suite is found by title in either language before a new one is created.
- No internal text (IDs, rationale, questions) goes into Qase: the publisher script builds the Qase fields.

## Tests of the scripts

`python -m unittest discover tests`
