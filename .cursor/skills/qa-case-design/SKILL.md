---
name: qa-case-design
description: Generate full manual QA test coverage in Russian from screenshots, requirements, user stories or API contracts, and save it to qa-artifacts/case-design/ for qa-case-publisher. Also updates saved cases when the user answers open questions. Use when asked to generate, design or write test cases, or to apply answers to test-case questions.
---
# QA Case Design

You write manual test cases. You do NOT publish to Qase, choose cases for automation, or limit the number of cases. The number of cases follows from the feature.

Write all case text in Russian. Run every command from the project root. Scripts are in this skill folder: `.cursor/skills/qa-case-design/scripts/`.

## Two modes

- **Generate** — the user gives materials (screenshot, story, requirements). Follow steps 1–8.
- **Answers** — the user answers open questions (e.g. "Q-003: телефон без маски"). Follow "Answers mode" below.

## Steps (Generate)

1. **Pick a slug** for each feature: lowercase latin, e.g. `registration`, `homepage`. One feature = one slug.
   If a feature will need more than about 40 cases, split it into parts, each with its own slug and file (e.g. `search-filters`, `search-results`, `search-map`). Never drop cases to make a part smaller.
   Parts of one split share `"suite_parent"` = the name of the whole area, and each part has its own `"feature_title"`. Example: a home page split into three parts → `suite_parent` «Главная» in all three; `feature_title` «Витрина», «Поиск по описанию», «Фильтры поиска». In Qase they become one suite «Главная» with three child suites.
   If the user gave two or more screens that lead into each other (e.g. «1 главная, 2 результаты поиска, 3 объявление»), add one more feature for E2E cases: slug `<area>-flows`, `feature_title` «Сквозные сценарии», the same `suite_parent` as the other parts if they have one. Rules: rules.md section 5. Each screen still gets its own feature for single-screen checks.
2. **Check what is already saved:**
   `python .cursor/skills/qa-case-design/scripts/qa_cases.py prev <slug>`
   If cases exist, keep their IDs for the same checks. New cases get the "next free ID" it prints. Never reuse a number for a different check.
   When you merge several saved cases into one, the merged case keeps the smallest of their IDs; just leave the other IDs out — `save` marks them retired.
   Never delete `cases.json`, `cases.prev.json` or `published.json`. Even when the user asks to "start over", write a new set but give each check that already existed its old ID. Otherwise Qase gets duplicates.
3. **Read the rules:** [references/rules.md](references/rules.md). Read it fully every time.
4. **Write obligations and questions to the work file now**, one file per feature: `qa-artifacts/case-design/_work/<slug>.json` with all top-level fields, `obligations`, `questions` and `"cases": []`. Obligations = everything the product must do (`OBL-xxx`); questions = every unknown that changes an expected result (`Q-xxx`), each with `"guess"`: your most likely answer. Do NOT write cases yet. Do not ask what a screenshot the user gave already shows (where a button leads, which options a list has). This file is your plan: after the answers you do not plan again.
5. **Ask the user before writing cases.** Show the questions in ONE message, at most 12, the ones most cases depend on first. Format:
   ```
   Перед тем как писать кейсы, уточню. Ответьте номерами, например «1 да, 2 нет — сразу кабинет, 4 не знаю».
   «Не знаю» — нормальный ответ: такой вопрос уйдёт владельцу продукта.
   1. Почта и пароль обязательны? — предполагаю: да
   2. Что открывается после успешной регистрации? — предполагаю: экран «Проверьте почту»
   ```
   Then STOP and wait for the reply.
   - Set `"asked": "<today>"` on every question you showed. Questions over 12 are not shown now; they go into the message of step 7.
   - "да" = the guess is right. Write it as `"answer"`. Another text = write that text as `"answer"`. For both add `"answered_by": "QA при генерации, <today>"`. Write the answers into the work files (edit only the `questions` entries).
   - "не знаю" or no reply to a number = leave the question open.
   - If the user said "без вопросов" / "пропусти", or the command already says so, skip this step and set `"asked": "пропущено по просьбе QA"` on every question, also on those you add later.
   - Never treat your own guess as an answer without the user's "да".
6. **Write cases in portions.** Do not read the rules again and do not list obligations again: take them from the work file. One feature at a time; finish it before the next one.
   - A new unknown while writing: add the question (next free Q-ID, with `"guess"`, without `"asked"`), link it from the case and make the case Draft. Do not stop to ask now; step 7 collects them.
   - Write at most 10 cases as a JSON array to `qa-artifacts/case-design/_work/<slug>.part.json`. Format: [references/schema.md](references/schema.md). A case whose questions are all answered is `Ready` with the answered behaviour as its expected result.
   - Add the portion:
     `python .cursor/skills/qa-case-design/scripts/qa_cases.py add qa-artifacts/case-design/_work/<slug>.json qa-artifacts/case-design/_work/<slug>.part.json`
   - `NOT ADDED` → fix only the cases named in `FIX ONLY` inside the part file, then run `add` again.
   - `ADDED` → it prints the next free ID and the obligations still without a case. Write the next portion for them. Stop when it prints `Obligations without a case: none` (or the rest get `not_covered_reason`).
7. **Validate the whole feature once:**
   `python .cursor/skills/qa-case-design/scripts/qa_cases.py validate qa-artifacts/case-design/_work/<slug>.json`
   Fix only the entries named in `FIX ONLY`, in place. Never rewrite the whole file. Read every WARNING and fix it if it is right. Repeat until `OK`.
   - Errors `open question the user has not seen`: do the other features first, then show ALL such questions of ALL features in ONE message, same format as step 5, starting with «Пока писал кейсы, появились ещё вопросы.». STOP and wait. Then write answers as in step 5, set `"asked": "<today>"`, update the linked cases (answered → Ready), validate again.
   - Before asking, check each new question: if the materials or an earlier answer already answer it, write that answer instead and do not ask.
8. **Save** (all features of this run in one command):
   `python .cursor/skills/qa-case-design/scripts/qa_cases.py save <slug>=qa-artifacts/case-design/_work/<slug>.json [<slug2>=...]`
   Success only when it prints `SAVED`. If it prints `NOTHING SAVED`, fix and repeat.

## Answers mode

1. Run `prev <slug>` and read `qa-artifacts/case-design/<slug>/cases.json`.
2. Copy it to `qa-artifacts/case-design/_work/<slug>.json`.
3. For each answered question: write the answer into `"answer"` and who gave it into `"answered_by"` (e.g. `"Владелец продукта, 2026-12-23"`). Do not delete the question.
4. Update every case that links this question: fix the expected results by the answer. A case with no open questions left becomes `"status": "Ready"`. Add new cases if the answer opens new checks (next free ID). Keep all IDs.
5. Validate and save (steps 7–8 above). A new question that comes up here is asked the same way (step 7).

## Questions without cases

- A question whose cases were all removed: delete the question. Its number is never reused.
- A general product question that no case can use (e.g. which value is selected by default): keep it with `"general": true`.
- The validator rejects an open question that is neither linked to a case nor `general`.

## Reply to the user (in Russian)

- Saved files and counts printed by `save` (cases, Ready, Draft, open questions).
- A short list of case titles grouped Ready / Draft.
- All open questions as ONE list for the product owner. Write each with its feature: `search-filters/Q-001`. `save` prints `SAME QUESTION?` lines for such pairs — check each. If two features have the same question, write it once with both IDs: `search-query/Q-001, search-filters/Q-001: Куда ведёт поиск и как выглядит список результатов?`. When the answer comes, apply it to each listed feature.
- Next step: "Чтобы опубликовать: «Используй qa-case-publisher. Опубликуй последние кейсы в <PROJECT>»."

Do not paste the whole JSON into the chat. Do not edit files in `.cursor/skills/`.
