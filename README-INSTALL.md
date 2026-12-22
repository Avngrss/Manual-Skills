# Two Skills for Cursor: qa-case-design + qa-case-publisher

## Install

1. Copy `.cursor/skills/qa-case-design/` and `.cursor/skills/qa-case-publisher/` into the same place in your project. Replace only these two folders; keep other skills.
2. Python 3.9+ must be on PATH (`python --version`). The scripts use only the standard library.
3. Qase MCP must be connected in Cursor: see `qa-case-publisher/references/connection.md`. This bundle does not change `.cursor/mcp.json`.
4. Add the lines of `.gitignore` from this bundle to your project's `.gitignore`.

## Use

| Command to the agent | What happens |
|---|---|
| «Используй qa-case-design. Сгенерируй тест-кейсы по материалам» + screenshot / story | First the agent asks up to 12 questions with its guesses (answer by numbers: «1 да, 2 нет — …, 3 не знаю»), then writes cases in portions of 10. Questions found while writing are asked in one more short message. Cases are saved to `qa-artifacts/case-design/<feature>/cases.json` and `cases.md`; `latest.json` points to this generation. «Не знаю» keeps a question open for the product owner. |
| «Используй qa-case-design. Экраны: 1 главная, 2 результаты поиска, 3 объявление» + screenshots in this order | Each screen gets its own cases, plus the feature «Сквозные сценарии» (`<area>-flows`): 3–8 E2E cases that check the move between screens and that data arrives on the next one. Published with tag `e2e`. |
| «Используй qa-case-publisher. Опубликуй последние кейсы в NEDVIZSKA» | New cases are created in Qase (Draft → status Draft + tag `source_draft`), IDs are saved to `published.json`. A second run creates nothing new. |
| «Используй qa-case-design. Ответы: Q-003 — …, Q-007 — …» | Draft cases with all questions answered become Ready. The next publish asks ONE question: update these Qase IDs in place? |
| «Используй qa-case-publisher. Покажи лишнее в Qase по registration» | Lists suite cases this feature never published (old clutter). You decide: Deprecated, leave, or delete by named IDs. |

## Files

```text
qa-artifacts/case-design/
├── latest.json                 last generation (all its features)
└── <feature>/
    ├── cases.json              source of truth (generator)
    ├── cases.md                readable copy (generator)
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
- The validator refuses: made-up message texts, expected results that name nothing visible, results that only say what is absent, open questions the user was never asked.
- Parts of a split feature go into one parent suite («Главная / Фильтры поиска»); a suite is found by title in either language before a new one is created.
- No internal text (IDs, rationale, questions) goes into Qase: the publisher script builds the Qase fields.
