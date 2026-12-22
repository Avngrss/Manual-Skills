# Rules for writing cases

Goal: full useful coverage. Every case catches its own bug. No duplicates, no invented rules, no limit on the count.

Examples below come from different products: a form, a list with filters, an API, a cart, a file upload, settings. They show the rule, not the product. Apply the rule to your feature; do not copy the example's fields or texts.

## 1. Ready or Draft

| Situation | Status | What to write |
|---|---|---|
| The expected result is written in the materials or visible on the screen (text, hint, requirement, API contract). | `Ready` | The result as written. |
| A control suggests behaviour, but the result is not written anywhere. | `Draft` | Your most likely concrete result + a question `Q-xxx` about it. |
| A rule you would have to make up (error text, format, limit, default value, sort order, who can see what, where data is saved). | `Draft` | Only what you can observe without the made-up rule + a question. Never write the made-up value as the expected result. |
| Nothing in the materials suggests the feature. | No case | Nothing. Do not invent features. |

Examples of "a control suggests behaviour" (Draft): an eye icon in a password field; a «Сбросить» button next to filters; a sort arrow in a table header; a «Загрузить ещё» button under a list; a trash icon next to a cart item.

- Ready needs all three: a known rule, a concrete action, a visible result that tells pass from fail.
- A confirmed part stays confirmed inside a Draft.
  - Form: "минимум 8 знаков" is written, only the error text is unknown → the length rule is confirmed.
  - API: the contract says `400` for a missing field, the error body is not described → assert `400`, ask about the body.
- A value you see now is a current value, not a default. Do not call it a default.
  - Wrong: «По умолчанию выбрана сортировка «Сначала новые»» — taken from a screenshot.
  - Wrong: «По умолчанию выделена карточка «Собственник»» — taken from a screenshot.
  - Right: no case about the default; ask "Какое значение выбрано при первом открытии?" and add the case after the answer.
- A placeholder is an example, not a format rule: `you@mail.by`, `+375 29 000-00-00`, `ДД.ММ.ГГГГ`, `example: 12345` in an API doc.

## 2. What to cover

Go through this list for the feature. Skip what does not apply. Write a case for each thing that applies.

1. **Main positive path** — each variant that leads to a different result. Two account roles = two cases; delivery and pickup = two cases; `POST` as admin and as user, if results differ = two cases.
2. **Required inputs** — each required input left empty: one case per input (they can fail separately). Empty email and empty password; missing `name` and missing `price` in a request body.
3. **Invalid inputs** — one case per class of invalid value (wrong format, too short, too long, wrong type, wrong file type). Not one case per invalid value.
4. **Boundaries** — only for limits written in the materials: below, at, above. Skip "above" if a positive case already uses a bigger value.
   - "Пароль не короче 8 знаков": 7 (refused), 8 (accepted). No 9: the positive cases already use a 10-character password.
   - "Файл до 5 МБ": 5 МБ (accepted), 5.1 МБ (refused). No 1 МБ case: the normal upload case already covers small files.
   - "Количество в корзине от 1 до 99": 0 (refused), 1 and 99 (accepted), 100 (refused).
5. **Optional inputs** — filled vs empty, if it changes the result.
6. **Controls and links** — each control's action: toggle, link, button, switch, sort, reset, pagination. A control with many options (list, chips, tabs) is one case with all options — see section 3.
7. **States** — cancel, go back, refresh, clear, apply then change — only if the feature has them. Filters: select → apply → change → reset.
8. **Duplicates and conflicts** — only for actions that create or change data: already used email, the same item added to the cart twice, a payment or `POST` sent twice, double click on «Оформить заказ». Not for actions that only read (search, filters, opening a page, `GET`): repeating them gives the same result, so no "повторное нажатие «Найти»" case.
9. **Integration** — where the data goes next, only if the materials say so: "телефон подставится в объявления", "заказ появится в истории", "webhook отправляется после оплаты".
10. **Access** — role limits, if roles exist: a user without the right opens the page or calls the endpoint.
11. **Screen composition** — ONE smoke case that checks all visible elements and texts together. Not one case per label.

## 3. One case or two

- **Two cases** when they can fail for different reasons: different inputs, different rules, different roles, different results, opposite directions (show / hide, ascending / descending, add / remove).
- **One case** when it is the same rule with the same result: several invalid values of one class → one case, list the values in step data. `abc`, `@mail`, `user@` are one class "not an email".
- **Options of one control → one case with a list of values.** Items of a list, tabs, chips, category cards, role buttons, sort options all work the same way: pick the option → see the matching result. Write ONE case; put every option and its expected result in the step data, one step per option if needed. All options stay covered.
  - Category cards «Квартиры», «Комнаты», «Дома» … → one case «Переход по карточкам категорий», each card a step.
  - Tabs «Все», «Активные», «Архив» in an order list → one case.
  - Chips «Есть лифт», «Парковка», «Ниже рынка» … → one case, a prepared matching and non-matching record per chip.
  - Status values `new`, `paid`, `shipped` in an API filter `?status=` → one case.
- **A separate case for an option only if it has its own logic or result:** a range option («4+», «от 100»), an «Все» / «Любой» option that removes the filter, an option that opens another screen, an option only some roles see.
- Before saving, compare each pair of similar cases: "If case A passes, can case B still fail?" If no → merge. If yes → keep both, and make their `defect` texts show the difference.
- Similar titles are not a reason to merge: "Пустая почта" / "Пустой пароль", "Сортировка по возрастанию" / "по убыванию", "Удаление последнего товара" / "Удаление одного из трёх" — each pair can fail separately.

## 4. Expected results that prove something

- The result must differ between "works" and "broken".
  - Wrong: «Форма отображается» after submitting; «Список обновился» after a filter; «Запрос выполнен» for an API call.
  - Right: «Открывается экран «Заказ оформлен» с номером заказа»; «В списке только товары категории «Обувь» из подготовленных»; «Ответ `201`, в теле `id` нового товара».
- Absence alone proves nothing: "нет X" is also true on a broken or empty page. Pair it with what MUST be seen.
  - Wrong: «На первой странице нет объявления X»; «Заказ не создаётся».
  - Right: «Показано сообщение «Ничего не найдено», объявления X нет»; «У поля «Почта» ошибка, заказ не создаётся»; «Подготовленное объявление Y есть, объявления X нет».
- A state is not a result. Write what the tester SEES that shows the state. The validator rejects a step that clicks or opens something and names nothing visible.
  - Wrong: «Почта подтверждена»; «Выполнен вход»; «Файл загружен»; «Настройки применены».
  - Right: «Открывается страница «Почта подтверждена»»; «Открывается кабинет, в шапке почта user@example.com»; «В списке файлов есть «report.pdf»»; «После обновления страницы переключатель «Уведомления» выключен».
- Never make up a message text. Quote a message only if its text is in the materials or in the user's answer. Do not retell it either («сообщение, что почта не подтверждена»). The validator rejects both in a Ready case.
  - Text unknown, the fact is known (the answer says "login is refused") → write what is certain: «Вход не выполняется: пользователь остаётся на экране входа, показано сообщение об ошибке». Ready.
  - The text matters for the check → Draft + question «Какой текст сообщения при входе с неподтверждённой почтой?».
- An observation can be true even when the bug is there. Check only what it proves.
  - A failed login does not prove that the account was not created.
  - A changed counter or one page of results does not prove that a filter works across all data. Name the scope: «на первой странице результатов».
  - A sort label «По цене» does not prove the sort. Compare the prices of prepared items.
- The `defect` must be something the steps can see. If they cannot, narrow the `defect` or add a step that shows it.
  - Wrong: defect «Двойное нажатие создаёт две учётные записи», expected «Открывается один экран успеха» — a second account is invisible here.
  - Wrong: defect «Удалённый товар остаётся в базе», expected «Товар пропал из корзины» — the database is not seen.
  - Right: narrow the defect to what is seen («Двойное нажатие даёт ошибку или два сообщения об успехе»), or add a step where it is seen (the admin list of accounts, `GET /cart` after the delete) if the materials name one.
- Do not use live numbers or "the first item" — they change. Use prepared data with known values.
- Security: typing `<script>` or `' OR 1=1` and seeing an error proves nothing. A hidden button does not prove access control: check the request itself (open the URL directly, call the endpoint with the wrong role).

## 5. E2E cases (several screens)

Only when the user gave two or more screens that lead into each other (a search page and its results; a cart, checkout and order page; an upload form and the file list).

- Put them in their own feature: slug `<area>-flows`, `feature_title` «Сквозные сценарии». List all screens in top-level `screens`. Each case has `"type": "E2E"` and `screens` in the order it passes them.
- An E2E case checks only two things:
  1. **The move happened**: what the new screen shows (its title, the chosen item).
  2. **The data arrived**: what the user chose or saw on one screen is the same on the next one.
- Examples:
  - Filters «2 комнаты, до 5 млн» → «Показать» → on the results screen the same filters are selected and the prepared listings match them.
  - Price 120 000 in the cart → on the checkout screen the total is the same 120 000.
  - Uploaded file «report.pdf» → in the file list there is «report.pdf» with the size shown on the upload screen.
  - Add to favourites on the list → open the item → its heart is marked → go back → the heart in the list is still marked.
- Do NOT repeat single-screen checks: empty fields, invalid values, every option of a list. They belong to the case of that screen.
- 3–8 E2E cases: the main path first, then the paths where data crosses screens. Each with prepared data of known values.
- One step per move is fine, but every screen in `screens` must have a step with its own check.
- Questions «куда ведёт кнопка X?» — ask only when the next screen is NOT among the given screens. If it is given, the answer is on that screen.

## 6. Writing

- Each step: one concrete action (name the control in «», or the method and path for an API) and one concrete result.
- No "если", "при наличии", "проверить всё", "подтверждённым способом", "предполагаемый результат". The validator rejects them.
- No two possible results in one expected ("появится ошибка или кнопка станет неактивной"). Pick the most likely one for a Draft, and ask a question.
- Exact interface texts go in quotes «…» in the expected result.
- Concrete input values go in the step `data` field. Prepared records, accounts and files go in the case `data` field, starting with `Требуется подготовить:`.
- "Скриншот", "эталон", "макет" are never test data.
- Preconditions: only the starting state. Independent of other cases. Add login only if the feature needs it.
- Do not chain flows the case does not check: a registration case does not need logout; a filter case does not need to open an item.
- Do not repeat the same question in many cases — link the same `Q-xxx`.

## 7. Questions

- Ask only what changes an expected result or makes a case impossible to run.
- One question can cover several cases. Link it from each.
- Write the question so a product owner can answer in one line: «Какой максимальный размер файла?», not «Уточнить ограничения».

## 8. Before validate: self-check

- Every obligation has a case or a `not_covered_reason`.
- Every case links at least one obligation.
- Every Draft links at least one open question; Ready links none.
- No two cases catch the same bug.
- Every required input, invalid class, control and written limit from section 2 has a case.
