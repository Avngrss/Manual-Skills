---
name: qa-case-design
description: Generate full manual QA test coverage in Russian from screenshots, requirements, user stories, API contracts or any other description, and save it to qa-artifacts/case-design/ for qa-case-publisher. Also updates saved cases when the user answers open questions. Use when asked to generate, design or write test cases, or to apply answers to test-case questions.
---
# QA Case Design

You write manual test cases in Russian. You do NOT publish to Qase, choose cases for automation, or limit their number.

Run commands from the project root. Below, `QA` = `python .cursor/skills/qa-case-design/scripts/qa_cases.py` and `W` = `qa-artifacts/case-design/_work`; they are shorthand, write them out: `python .cursor/skills/qa-case-design/scripts/qa_cases.py plan qa-artifacts/case-design/_work/registration.json`.

The script says what is wrong and what to do next: fix only what it names, in place, never rewrite a whole file.

## Generate

1. **Slug per feature**: lowercase latin, `registration`.
   - More than about 40 cases → split into parts with own slugs and `feature_title`, one common `suite_parent` («Главная» → «Витрина», «Фильтры поиска»). Never drop cases instead.
   - Two or more screens that lead into each other → each screen is a feature, plus one feature for E2E (rules.md section 5).
2. **`QA start <slug>`**.
   - `NEW FEATURE` → you write the work file in step 4.
   - `UPDATE` → `W/<slug>.json` holds the saved version. Change in it only what the materials change: edit, add or delete obligations and their cases. The same check keeps its ID, also when the user asks to start over. Merged cases keep the smallest ID.
   - Text materials → `QA materials <slug> <file>…`; it prints which lines changed since last time. Text pasted into the chat → first write it word for word to `W/<slug>.story.md`.
   - Never delete `cases.json`, `cases.prev.json`, `published.json`: Qase would get duplicates.
3. **Read** [references/rules.md](references/rules.md) and [references/schema.md](references/schema.md) fully.
4. **Turn the materials into obligations and questions**, whatever the source is: `W/<slug>.json` with `"cases": []`. One obligation = one rule with its source and `technique`; go through the table of rules.md section 2. A question = an unknown that changes a result, with your `guess`; do not ask what the materials already show.
   Add `neighbours`: other screens this feature can break (schema.md). `plan` names the saved features that need an answer.
   The user gave the address of a stand → now follow [references/stand.md](references/stand.md); it closes part of the questions. No address → skip it.
5. **`QA plan W/<slug>.json`** — send the user the printed list as it is, all features in ONE message. STOP and wait. Then write the reply down, per feature:
   `QA reply W/<slug>.json Q1=да Q2="сразу кабинет" Q3=? --skip 1.2="не нужно в этом релизе"`
   - `да` takes the guess, `?` leaves it open. Only what the user said: never answer or skip for them.
   - The user added or changed a check → edit the obligations, `plan` again: it shows only what is new.
   - «Без вопросов» → `plan`, do not wait, `QA reply W/<slug>.json --no-questions`.
6. **Write cases**, one feature at a time, up to 10 per portion, a JSON array in `W/<slug>.part.json`:
   `QA add W/<slug>.json W/<slug>.part.json`
   - All its questions answered → `Ready`, else `Draft`.
   - A new unknown → add a question with a `guess`, link it, make the case Draft, go on.
   - Until it prints `Checks without a case: none`.
7. **`QA validate W/<slug>.json`** until `OK`. Read every WARNING. New questions: finish all features, then `plan` and `reply` once for all, update the linked cases. Read the cases once more by rules.md section 7.
8. **`QA save <slug>=W/<slug>.json [<slug2>=…]`** — all features in one command. Done only when it prints `SAVED`.

## Answers (the user answers open questions later)

1. `QA start <slug>`: the saved version is now in `W/<slug>.json`.
2. A file from before techniques: add `technique` to its obligations, run `plan`, replace `obligations` in each case with `covers`.
3. `QA reply W/<slug>.json --by "Владелец продукта" Q3="…"`. Keep the questions.
4. Update the linked cases by the answer; none open left → `Ready`. New checks → new cases with the next free ID.
5. Steps 7–8.

A question whose cases are all gone is deleted; its number is never used again.

## Reply to the user (in Russian)

- Files and counts from `save`; case titles grouped Ready / Draft; checks added after the approval; what to run next to it (section «Что проверить рядом» of `cases.md`); where the stand differs from the materials (possible bugs).
- Open questions as ONE list for the product owner, with the feature: `search-filters/Q-001`. `SAME QUESTION?` pairs → once with both IDs; the answer goes to both.
- «Чтобы опубликовать: «Используй qa-case-publisher. Опубликуй последние кейсы в <PROJECT>»».

Do not paste JSON into the chat. Do not edit files in `.cursor/skills/`.
