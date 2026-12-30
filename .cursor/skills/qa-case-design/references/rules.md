# Rules for writing cases

Goal: full useful coverage. Every case catches its own bug. No invented rules, no duplicates, no limit on the count. The script checks form and coverage and says what to fix; this page is about what it cannot see. Examples are from different products: apply the rule, do not copy the texts.

## 1. What counts as known

| In the materials | `evidence_kind` | Case |
|---|---|---|
| The result is written: text, hint, requirement, API contract | `explicit` | Ready |
| It is visible on the screen: a field, a label, a state | `observed` | Ready, only for what is visible |
| It was seen in the live product, and the materials do not contradict | `live` (stand.md) | Ready, only for what was seen |
| A control suggests it: an eye icon, «Сбросить», a sort arrow | `inferred` | Draft with your most likely result and a question |
| You would have to make it up: an error text, a limit, a format, a default, a sort order, who sees what | — | Draft with what is certain, and a question |
| Nothing suggests it | — | No case |

- The known part stays known: «минимум 8 знаков» is written and only the error text is not → the length rule is Ready, without the text.
- What a screenshot shows now is a current value, not a default. No case about the default: ask.
- A placeholder is an example, not a format: `you@mail.by`, `ДД.ММ.ГГГГ`.
- Two sources disagree → one obligation, a question with `versions`. Never choose yourself.

## 2. What to look for

Go through the list for every feature; skip what does not apply.

| Look for | Technique |
|---|---|
| Main path, each variant with its own result (delivery / pickup) | `variants` |
| Each required input left empty | `variants`, an item per input |
| Invalid input: wrong format, type, file | `variants`, an item per class, not per value |
| Written limits: length, amount, size, date | `boundary` |
| A deadline or an expiry | any + `"time": true` |
| Several conditions decide one result (promo code + discount) | `table` |
| Statuses: what may and may not be done in each | `table`, status × action |
| Roles: also open the page or call the endpoint directly | `table`, role × action |
| Optional input filled / empty, if the result changes | `variants` |
| Each control and link: toggle, sort, reset, pagination | `single`; many options → `variants` |
| Cancel, back, refresh, reset after apply | `variants` |
| A list the rule depends on: an item added, edited, removed after the rule worked | `variants` |
| The same action twice — only when it creates or changes data | `single` |
| Empty list, nothing found, server refuses. Not described → a question | `variants` |
| Where the data goes next, if the materials say so | `single` |
| Everything visible on the screen together: ONE smoke case | `single` |

A state that is hard to get (a passed date, a blocked account, a finished job) → `setup`: how the tester gets it. Not known → a question, never a reason to leave the check out.

Then look around: who else shows, counts or uses the data this feature changes? A list, a report, a letter, a total. Each goes into `neighbours`.

## 3. One case or two

Ask: "If case A passes, can case B still fail?"

- **Yes → two cases**: other input, rule, role, result, or direction (show / hide, ascending / descending). «Пустая почта» and «Пустой пароль» are two.
- **No → one case**: `abc`, `@mail`, `user@` are one class "not an email", all in the step data.
- **Options of one control → one case, a step per option**: tabs, chips, category cards, statuses in a filter. A separate case only for an option with its own logic: «Любой», a range «от 100», an option that opens another screen.

## 4. Expected results that prove something

The result must differ between "works" and "broken". Write what the tester SEES.

| Wrong | Right |
|---|---|
| «Список обновился» | «В списке только подготовленные товары категории «Обувь»» |
| «Заказ не создаётся» | «У поля «Почта» ошибка, пользователь остаётся на форме» |
| «Почта подтверждена» | «Открывается страница «Почта подтверждена»» |
| «Запрос выполнен» | «Ответ `201`, в теле `id` нового товара» |

- A message text only from the materials or an answer. Unknown text, known fact → «показано сообщение об ошибке»; the text itself matters → Draft and a question.
- Check only what the observation proves. A refused login does not prove that no account was created; the label «По цене» does not prove the sort: compare prices of prepared items.
- `defect` must be visible in the steps. «Создаются две записи» needs a step that shows the list of records.
- No live numbers, no "the first item": prepared data with known values.
- Security: a hidden button does not prove access control; call the page or endpoint itself.

## 5. E2E cases (two or more screens given)

Own feature: slug `<area>-flows`, `feature_title` «Сквозные сценарии», all screens in top-level `screens`; 3–8 cases, `"type": "E2E"`.

- Check only two things: the move happened (what the new screen shows) and the data arrived (price 120 000 in the cart → the same total at checkout).
- Each screen of the case has a step with its own check. Checks of one screen stay in that screen's feature.
- Do not ask where a button leads when the next screen is given.

## 6. Writing

- One concrete action and one result per step; the control in «», or the method and path for an API. No "или" in a result.
- The value goes into the step `data`; accounts, records and files into the case `data`: «Требуется подготовить: …».
- Every case runs alone. Preconditions = the starting state only. No steps the case does not check.
- A question is one line a product owner can answer: «Какой максимальный размер файла?». One question may serve many cases.

## 7. Before validate: read as a stranger

- Can a tester who never saw the feature run each case as written?
- Does every expected result follow from its source, not from habit?
