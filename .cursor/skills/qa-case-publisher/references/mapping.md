# Field mapping (done by qase_publish.py)

You do not map fields yourself. This page explains what the script sends.

| cases.json | Qase field | Rule |
|---|---|---|
| `title` | `title` | As is. |
| `goal` + `screens` | `description` | Only if present. Screens of an E2E case are added as `Экраны: A → B → C`. |
| `preconditions` + `data` | `preconditions` | Data is added as `Тестовые данные: …`. |
| `steps[].action` / `data` / `expected` | `steps[].action` / `data` / `expected_result` | Order kept. `steps_type` = `classic`. |
| `priority` | `priority` | High → `high`, Medium → `medium`, Low → `low`. |
| `status` | `status` | Ready → `actual`, Draft → `draft`. Off with `--no-status`. |
| `type` | `type`, `behavior`, coverage tags | Table below. Behavior off with `--no-behavior`. |
| `feature` | feature tag | `registration`, `user-profile` → `user_profile`. |
| `status` | provenance tag | `source_ready` / `source_draft`. |
| `defect`, `obligations`, `questions`, `id` | — | Never published. |

| Generator type | Qase type | Qase behavior | Coverage tags |
|---|---|---|---|
| Smoke | smoke | positive | smoke |
| Functional | functional | positive | regression |
| Negative | functional | negative | negative, regression |
| Boundary | functional | — | boundary, regression |
| Integration | functional | positive | integration, regression |
| E2E | functional | positive | e2e, regression |
| Security | security | negative | security, regression |
| Usability | usability | — | usability |
| Navigation | functional | positive | navigation, regression |

## Files written by the publisher

| File | Content |
|---|---|
| `qa-artifacts/case-design/<slug>/published.json` | Project, suite, and for each LOCAL-ID: Qase ID, content hash, how (created / matched / updated). The key to no duplicates. Never delete or edit it by hand; if Qase was cleaned, the publisher asks and starts anew only after «опубликуй заново». Teams that share one Qase project keep it in git (remove `qa-artifacts/` from `.gitignore`). |
| Suite path | `suite_parent / feature_title` from `cases.json`, or only `feature_title`. Parts of one split feature go under one parent suite. The plan prints it as `Suite path:`. |
| `qa-artifacts/case-design/<slug>/publish/plan.json` | Last plan. Can be deleted. |
| `qa-artifacts/case-design/<slug>/publish/batch-NN.json` | Ready `cases` arrays for `bulk_create_cases`, max 20 per file. |
| `qa-artifacts/case-design/<slug>/publish/approval.json` | Ready `update_case` calls for changed cases and for Deprecated, used only after the user's "да". |
