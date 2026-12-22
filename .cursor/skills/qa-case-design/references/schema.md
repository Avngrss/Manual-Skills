# cases.json format (schema 2)

One JSON object. UTF-8. The validator checks every rule below.

```json
{
  "schema": 2,
  "feature": "registration",
  "feature_title": "Регистрация",
  "sources": ["Скриншот формы регистрации", "Описание от пользователя"],
  "obligations": [
    {
      "id": "OBL-001",
      "statement": "Пароль должен быть не короче 8 знаков",
      "source": "Подсказка под полем «Пароль» на скриншоте",
      "evidence_kind": "explicit"
    },
    {
      "id": "OBL-002",
      "statement": "Иконка глаза переключает показ пароля",
      "source": "Иконка в поле «Пароль» на скриншоте",
      "evidence_kind": "inferred"
    }
  ],
  "questions": [
    { "id": "Q-001", "text": "Скрыт ли пароль по умолчанию, и переключает ли иконка глаза показ и скрытие?" }
  ],
  "cases": [
    {
      "id": "LOCAL-001",
      "title": "[Регистрация] Пароль короче 8 знаков не принимается",
      "status": "Ready",
      "priority": "High",
      "type": "Negative",
      "defect": "Система принимает пароль короче заявленного минимума.",
      "obligations": ["OBL-001"],
      "questions": [],
      "preconditions": "Открыт экран регистрации.",
      "data": "Требуется подготовить: почта, которая ещё не зарегистрирована.",
      "steps": [
        { "action": "Ввести почту и пароль.", "data": "Пароль: Abcd123 (7 знаков)", "expected": "Значения введены в поля." },
        { "action": "Нажать «Зарегистрироваться».", "expected": "Регистрация не завершается, пользователь остаётся на экране регистрации." }
      ]
    },
    {
      "id": "LOCAL-002",
      "title": "[Регистрация] Показ и скрытие пароля",
      "status": "Draft",
      "priority": "Medium",
      "type": "Functional",
      "defect": "Иконка глаза не переключает видимость пароля.",
      "obligations": ["OBL-002"],
      "questions": ["Q-001"],
      "preconditions": "Открыт экран регистрации.",
      "data": "",
      "steps": [
        { "action": "Ввести пароль.", "data": "Abcd1234", "expected": "Пароль отображается точками." },
        { "action": "Нажать иконку глаза в поле «Пароль».", "expected": "Пароль отображается открытым текстом." },
        { "action": "Нажать иконку глаза ещё раз.", "expected": "Пароль снова отображается точками." }
      ]
    }
  ]
}
```

The example values are illustrations, not rules of a real product.

## Top level

| Field | Rule |
|---|---|
| `schema` | Always `2`. |
| `feature` | The slug: lowercase latin, digits, `-`. |
| `feature_title` | Human name in Russian. Used as `[Функция]` in titles and as the Qase suite name. |
| `suite_parent` | Optional. Only for parts of a split feature: the name of the whole area (e.g. «Главная»). Becomes the parent suite in Qase. Must differ from `feature_title`. |
| `sources` | What you read: screenshot, story, requirements, user notes. |
| `screens` | Only in a feature with E2E cases: the names of all screens the user gave, e.g. `["Главная", "Результаты поиска", "Страница объявления"]`. At least 2. |
| `obligations`, `questions`, `cases` | Arrays. Described below. |
| `retired`, `saved_at` | Written by the `save` script. Do not write them yourself; keep them if you copy a saved file. |

## Obligation

| Field | Rule |
|---|---|
| `id` | `OBL-001`, `OBL-002`, … unique. |
| `statement` | What the product must do. One sentence. |
| `source` | Where it comes from. |
| `evidence_kind` | `explicit` — written in the materials (text, requirement, hint). `observed` — visible on the screen (field, button, label). `inferred` — a reasonable guess from a control (eye icon, search button). |
| `not_covered_reason` | Only if no case covers it: why (at least one sentence). |

## Question

| Field | Rule |
|---|---|
| `id` | `Q-001`, `Q-002`, … unique. Never renumber; a deleted question's number is never reused. |
| `text` | One clear product question in Russian. One question can serve many cases. |
| `guess` | Your most likely answer. Shown to the user when asking; never used as an answer by itself. |
| `asked` | The date you showed the question to the user, e.g. `2026-12-22`. Or `пропущено по просьбе QA` if the user said "без вопросов". A new open question without it cannot be saved. |
| `answer` | Empty or absent while open. Filled only from the user's reply. |
| `answered_by` | Required with `answer`: who answered and when, e.g. `QA при генерации, 2026-12-22`. |
| `general` | `true` only for a product question that no case can use (e.g. a default value). |

## Case

| Field | Rule |
|---|---|
| `id` | `LOCAL-001`, … Same check keeps the same ID forever. New check = next free ID (`prev` prints it). |
| `title` | `[<feature_title>] <what behaviour is checked>`. No IDs, no status words. |
| `status` | `Ready` or `Draft` — see rules.md. |
| `priority` | `High` (core flow, money, data loss, access), `Medium` (important but has a workaround), `Low` (cosmetic, rare). |
| `type` | One of: `Smoke`, `Functional`, `Negative`, `Boundary`, `Integration`, `Security`, `Usability`, `Navigation`, `E2E`. |
| `screens` | Only for `E2E`: the screens the case passes, in order, from the top-level `screens`. At least 2 different ones; at least one step per screen. |
| `goal` | Optional. One sentence for the tester, only if the title is not enough. Published to Qase as description. |
| `defect` | Required. Which bug this case catches. Internal: never published. |
| `obligations` | At least one `OBL-xxx` this case checks. |
| `questions` | `Q-xxx` this case depends on. Draft: at least one open question. Ready: no open questions. |
| `preconditions` | State before step 1. `""` if none. Do not repeat step 1. Do not say "after case X". |
| `data` | Data to prepare before the test (accounts, records). Start with `Требуется подготовить:` if it does not exist yet. `""` if none. |
| `steps` | Array of `{ "action", "expected", "data"? }`. One action and its result per step. `data` = the concrete input of this step. |
