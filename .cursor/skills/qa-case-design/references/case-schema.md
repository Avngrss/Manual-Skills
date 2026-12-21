# Intermediate JSON contract

Create one JSON object with `obligations` (non-empty array), `cases` (array) and `questions` (array of concise Russian strings). Each significant obligation has:

- `id`: OBL-001, OBL-002, ... unique
- `statement`: product behavior, stated promise, visible composition, or consequential inferred risk, in domain-neutral language
- `source`: identifiable user-supplied material or contract reference
- `evidence_text`: short exact source wording or faithful observation (never invented as a quote)
- `evidence_kind`: `explicit` (stated obligation), `observed` (visible/observed state), `inferred` (proposed risk)
- `coverage`: `Covered` (linked to Ready), `Covered conditionally` (linked to Draft), `Question` (unestablished hypothesis), or `Excluded` (genuine scope decision)
- `case_ids`: local IDs of cases proving this obligation, empty for Question/Excluded
- `reason`: required specific rationale for Question/Excluded; do not exclude explicit obligations merely because a fixture is missing

Keep significant promises even when the test needs a separate flow or fixture. One case may cover multiple obligations, and one obligation may need multiple cases. Do not create artificial cases for speculative hypotheses.

Each case has:

- `id`: LOCAL-001, LOCAL-002, ... sequential and unique
- `title`: includes a meaningful category and scenario
- `status`: Ready | Draft
- `priority`: High | Medium | Low
- `type`: Smoke | Functional | Negative | Boundary | Security | Integration | other descriptive type
- `tms`: Keep | Review
- `automation`: Automate | Manual | Conditional
- `reason`: why this case deserves a standalone TMS slot
- `goal`, `preconditions`, `data`: Russian text, with no invented confirmed requirements
- `steps`: array of objects `{ "action": "...", "expected": "..." }`; every expected must be concrete
- `blocking_decisions`: optional array of short identifiers (e.g. D1) for Draft, not a replacement for an expected result
- `review_reason`: mandatory for TMS Review, specific standalone-value concern
- `oracle_source` and `fixture_strategy`: mandatory for Automate; credible concrete strategy, not `unknown` or `TBD`. These are internal validation fields, not required to appear in the final Markdown.

Example (illustrative, not a product requirement):

```json
{
  "obligations": [{
    "id": "OBL-001", "statement": "Форма содержит поля почты и пароля",
    "source": "Предоставленный скриншот формы", "evidence_text": "Почта; Пароль",
    "evidence_kind": "observed", "coverage": "Covered", "case_ids": ["LOCAL-001"]
  }],
  "cases": [
    {
      "id": "LOCAL-001", "title": "[Форма] Видны поля и кнопка отправки",
      "status": "Ready", "priority": "High", "type": "Smoke",
      "tms": "Keep", "automation": "Automate",
      "reason": "Обнаруживает исчезновение обязательных элементов формы.",
      "goal": "Проверить состав формы.", "preconditions": "Форма открыта.",
      "data": "Эталонный скриншот.",
      "steps": [{"action": "Осмотреть форму.", "expected": "Видны поля почты, пароля и кнопка отправки."}],
      "oracle_source": "Подписи на эталонном скриншоте",
      "fixture_strategy": "Открыть форму без авторизации"
    }
  ],
  "questions": []
}
```

Do not put invented example values into a real suite. The scripts validate structure and some suspicious patterns, not truth of the product requirements.
