# Canonical test case format (Russian)

**LOCAL-001. [Функция] Название конкретного проверяемого поведения**

- **Status:** Ready | Draft (design readiness, not native Qase status)
- **Priority:** High | Medium | Low
- **Type:** Functional | Negative | Boundary | Security | Regression | Smoke (choose primary relevant type)
- **TMS:** Keep | Review
- **Automation:** Automate | Manual | Conditional
- **Причина выбора:** Конкретная дополнительная регрессионная ценность относительно уже выбранного набора ИЛИ причина, почему ручное выполнение выгоднее; не писать только «легко автоматизировать».
- **Automation prerequisites:** Только если для рекомендованной автоматизации есть существенные подготовительные условия.
- **Цель:** Какое обязательство или риск проверяется.
- **Предусловия:** Только необходимые, без ссылки на выполнение другого кейса.
- **Тестовые данные:** Только значимые конкретные данные или описанная фикстура.

| № | Действие | Ожидаемый результат |
|---|---|---|
| 1 | Конкретное действие. | Проверяемый наблюдаемый результат. |
| 2 | Следующее действие. | Подтверждённый результат или `Предполагаемый результат: ...` в Draft. |

**Требует подтверждения (только Draft):** Одно или несколько *материальных* неизвестных условий/правил, без повторения в каждом шаге. Если возможны несколько равноправных продуктовых исходов, перечислить альтернативы **здесь**, а в шаге указать `Ожидаемый результат будет закреплён после выбора правила` (неисполняемый Draft).

**Примечание:** Только при необходимости.

## Quality gates

- A visible control is not evidence of its behavior. Ready requires grounded expected behavior and executable setup.
- Each step and expected result occupy the same row; no empty generic oracles for executable cases.
- Preconditions do not repeat first steps or depend on executing another case.
- Do not invent numeric thresholds, exact errors, API responses, permissions or business rules.
- Avoid conditional instructions within a case and duplicate checks that prove no new obligation.
- A UI-only check cannot prove server-side authorization, data persistence or a security property beyond what was observed.
- For changing data, use controlled fixtures and an independent expected value; avoid 'first visible item' unless the behavior itself concerns first position.
- A Draft with an unresolved core oracle is not approved coverage or ready for publication as an accepted test.

## Pre-delivery checks

- Proposed fixture values are **not** assumed to exist: distinguish `Требуется подготовить` from a confirmed fixture.
- Every exclusion assertion specifies the scope of the checked results; do not infer global absence from a paginated or partially loaded page.
- A non-executable Draft can remain in the design inventory, but never masquerades as an executable Ready case.
- Conditional actions and unconfirmed alternate expected outcomes are not valid executable steps.

- The automation recommendation answers **should we automate after approval?**, not **can we execute it today?** Missing routine data is a prerequisite, not a reason for Conditional.
- Never call a currently displayed selection a product default without a confirmed initial-state source.
- Keep different validation branches as separate cases when they can fail independently.

## Draft action and result discipline

- If a visible control plausibly triggers an action, specify that concrete interaction, e.g. `Нажать «Показать»`, and clarify that its application semantics are unconfirmed. Do not replace it with `Применить подтверждённым способом` or `Шаг неисполняем`.
- A Draft can include `Предполагаемый результат: ...` for a proposed rule, but do not pretend it is an approved oracle. When there is genuinely no defensible proposed result, list the scenario under open decisions rather than filling case steps with empty placeholders.
- Never infer a default state from a screenshot without proof of a fresh state. Never infer mandatory fields for all object types from a few visible records.
- At the end, every generated ID must appear exactly once in the Automate, Manual or Conditional summary.

- An expected result must discriminate correct and incorrect states. Do not infer absence of a newly created record from a login rejection that would happen regardless of record existence.
- Preserve a confirmed rule (such as a displayed numeric minimum) even when the overall scenario remains Draft for an unknown execution detail.
- When recommending automation for state-creating cases, mention necessary unique data/isolation/cleanup if material.

- `Automation` is a **recommendation**, not Qase `To be automated` and not the Kit `/plan` outcome. Keep a single TMS case repository; the Kit makes the final implementation decision.
