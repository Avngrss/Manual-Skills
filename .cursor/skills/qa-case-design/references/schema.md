# cases.json format (schema 2)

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
      "evidence_kind": "explicit",
      "technique": "boundary", "min": 8, "unit": "знаков"
    },
    {
      "id": "OBL-002",
      "statement": "Иконка глаза переключает показ пароля",
      "source": "Иконка в поле «Пароль» на скриншоте",
      "evidence_kind": "inferred",
      "technique": "single"
    }
  ],
  "questions": [
    { "id": "Q-001", "text": "Переключает ли иконка глаза показ пароля?", "guess": "да, сначала он скрыт" }
  ],
  "cases": [
    {
      "id": "LOCAL-001",
      "title": "[Регистрация] Пароль короче 8 знаков не принимается",
      "status": "Ready",
      "priority": "High",
      "type": "Boundary",
      "defect": "Система принимает пароль короче заявленного минимума.",
      "covers": ["OBL-001.1"],
      "questions": [],
      "preconditions": "Открыт экран регистрации.",
      "data": "Требуется подготовить: почта, которая ещё не зарегистрирована.",
      "steps": [
        { "action": "Ввести почту и пароль.", "data": "Пароль: Abcd123 (7 знаков)", "expected": "Значения введены в поля." },
        { "action": "Нажать «Зарегистрироваться».", "expected": "Пользователь остаётся на экране регистрации, у поля «Пароль» ошибка." }
      ]
    },
    {
      "id": "LOCAL-002",
      "title": "[Регистрация] Показ и скрытие пароля",
      "status": "Draft",
      "priority": "Medium",
      "type": "Functional",
      "defect": "Иконка глаза не переключает видимость пароля.",
      "covers": ["OBL-002.1"],
      "questions": ["Q-001"],
      "preconditions": "Открыт экран регистрации.",
      "data": "",
      "steps": [
        { "action": "Ввести пароль.", "data": "Abcd1234", "expected": "Пароль отображается точками." },
        { "action": "Нажать иконку глаза в поле «Пароль».", "expected": "Пароль отображается открытым текстом." }
      ]
    }
  ]
}
```

The values are illustrations. A real file also has a case for `OBL-001.2` (8 знаков).

## Written by the script, never by you

`checks`, `approved`, `skipped_checks`, `shown`, `asked`, `answer`, `answered_by`, `retired`, `retired_questions`, `saved_at`.

## Top level, optional

- `suite_parent` — parts of a split feature: the name of the whole area (parent suite in Qase), not equal to `feature_title`.
- `screens` — only with E2E cases: all screens the user gave.

## Obligation

One rule per obligation. `source` names where it is written.

| `technique` | Fields | Checks it gives |
|---|---|---|
| `single` | — | the statement |
| `variants` | `"items": ["без @", "без домена"]` | one per item |
| `boundary` | `min` and/or `max` = the smallest / largest value still accepted, a number or `"2026-12-31"`; optional `unit`, `step` (`0.1` for 5 / 5.1 МБ) | at the limit and one step beyond |
| `table` | `conditions`, `rules` | one per rule |

```json
"conditions": { "Роль": ["гость", "автор", "админ"], "Действие": ["открыть", "удалить"] },
"rules": [
  { "when": { "Действие": "открыть" }, "then": "страница открывается" },
  { "when": { "Роль": ["автор", "админ"], "Действие": "удалить" }, "then": "запись удалена" },
  { "when": { "Роль": "гость", "Действие": "удалить" }, "then": "отказ", "question": "Q-004" }
]
```

A condition left out of `when` = any value. Every combination needs one outcome; unknown → your guess in `then` and a `question`.

Optional fields:

| Field | Meaning |
|---|---|
| `question` | The whole rule waits for this question (e.g. the sources disagree). |
| `setup` | How the tester gets a state a plain session does not give. Its cases must fill `data`. |
| `setup_question` | Instead of `setup`, when nobody said how. |
| `time` | `true` for a deadline or an expiry: adds "created before, acted on after". Needs `setup` or `setup_question`. |
| `not_covered_reason` | The whole rule is out of scope: why. |

## Neighbours

Top level, optional until `plan` asks. What an existing screen can lose because of this feature or change:

```json
"neighbours": [
  { "feature": "orders-list", "risk": "в списке старый статус заказа", "run": ["LOCAL-004"] },
  { "screen": "Письмо о заказе", "risk": "в письме старая сумма", "obligation": "OBL-007" },
  { "feature": "profile", "skip": "не показывает заказы" }
]
```

`feature` = a saved slug, `run` = its saved cases to repeat. A screen without saved cases → an obligation here that checks it. A link you only suspect → a question.

## Question

`text`, `guess` (your most likely answer; never an answer by itself).

- Sources disagree → `"versions": [{ "source": "История", "says": "от 8 знаков" }, { "source": "Скриншот", "says": "от 6" }]`, and the obligation gets `"question"`.
- No case can use it (a default value) → `"general": true`.

## Case

| Field | Rule |
|---|---|
| `id` | Same check = same ID forever. |
| `title` | `[<feature_title>] <behaviour checked>` |
| `priority` | `High` core flow, money, data loss, access · `Medium` has a workaround · `Low` cosmetic, rare |
| `type` | `Smoke` `Functional` `Negative` `Boundary` `Integration` `Security` `Usability` `Navigation` `E2E` |
| `covers` | Check IDs printed by `plan`. |
| `questions` | All questions it depends on, answered ones too. |
| `defect` | The bug this case catches. Not published. |
| `goal` | Optional sentence for the tester. |
| `screens` | Only E2E: the screens it passes, in order. |
