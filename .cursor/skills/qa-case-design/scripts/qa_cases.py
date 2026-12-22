#!/usr/bin/env python3
"""qa-case-design helper. Standard library only (Python 3.9+).

  python qa_cases.py prev <slug> [--workspace DIR]
      Show the saved cases of a feature: IDs, titles, open questions, next free ID.
  python qa_cases.py validate <draft.json> [--workspace DIR]
      Check a draft. Exit 1 on errors. Also compares IDs with the saved version.
  python qa_cases.py add <draft.json> <part.json> [--workspace DIR]
      Check a portion of cases (a JSON array) and append it to the draft only if it has no errors.
      On success the part file is deleted.
  python qa_cases.py save <slug>=<draft.json> [<slug>=<draft.json> ...] [--workspace DIR]
      Validate and save each feature: cases.json, cases.md, cases.prev.json, latest.json.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

SCHEMA = 2
STATUS = {'Ready', 'Draft'}
PRIORITY = {'High', 'Medium', 'Low'}
TYPES = {'Smoke', 'Functional', 'Negative', 'Boundary', 'Integration', 'Security', 'Usability', 'Navigation', 'E2E'}
MAX_E2E = 8
EVIDENCE = {'explicit', 'observed', 'inferred'}
SLUG = re.compile(r'[a-z][a-z0-9-]{0,63}')
CASE_ID = re.compile(r'LOCAL-(\d{3,})')
OBL_ID = re.compile(r'OBL-\d{3,}')
Q_ID = re.compile(r'Q-\d{3,}')
QUOTED = re.compile(r'«[^»]*»|"[^"]*"|“[^”]*”')

# Wording that must not appear in titles, preconditions, data, actions or expected results.
TEXT_RULES = [
    (re.compile(r'\bесли\b|\bif\b', re.I),
     'conditional wording ("если"): write one definite action and one definite result; '
     'put the unknown into a question'),
    (re.compile(r'при наличии|если есть|if available|при необходимости', re.I),
     'optional wording: the case must be executable as written'),
    (re.compile(r'\btbd\b|\btodo\b|будет закрепл|требует подтвержд|уточнить|неизвестно\b|to be determined', re.I),
     'unresolved result: write the proposed result; the open point goes into questions'),
    (re.compile(r'предполагаем', re.I),
     'do not write "Предполагаемый результат": status Draft already marks it'),
    (re.compile(r'подтвержд[её]нным способом|принятым способом|неисполняем|проверить вс[её]\b', re.I),
     'vague action: name the concrete control and the concrete result'),
    (re.compile(r'LOCAL-\d|OBL-\d|\bQ-\d|\bD\d{1,2}\b'),
     'internal IDs must not appear in case text'),
]
DATA_RULE = (re.compile(r'скриншот|эталон|макет|screenshot', re.I),
             'test data must be real input values; visible texts belong in the expected result')
TITLE_RULES = [
    (re.compile(r'^\[[^\]]+\] \S'), 'title must look like "[Функция] Проверяемое поведение"', True),
    (re.compile(r'LOCAL-|UNCONFIRMED|REQUIRES REVIEW|\bdraft\b|\bready\b|\bD\d{1,2}\b|\bQ-\d', re.I),
     'title must not carry IDs or status words', False),
]


def strip_quotes(text):
    return QUOTED.sub('«»', text)


NEGATION = re.compile(r'\bнет\b|\bне\s', re.I)
NEGATED_PART = re.compile(r'\bнет\b[^,.;:]*|\bне\s+\w+', re.I)
SEEN = re.compile(r'\bесть\b|видн|отображ|появля|открыва|оста[её]тся|показ|выдел|сообщени|ошибк|подсвеч|'
                  r'подсказк|остаются|содерж|\b(?:статус|код|ответ)\b|\b\d{3}\b', re.I)


def absence_only(expected):
    """True when the expected result only says what is absent, so it would also pass on a broken page."""
    plain = strip_quotes(expected)
    if not NEGATION.search(plain):
        return False
    return not SEEN.search(NEGATED_PART.sub(' ', plain))


# A step that only types values may say "Значения введены"; any other step must name something you can see.
INPUT_ACTION = re.compile(r'^\s*(ввести|заполнить|оставить|очистить|стереть|вставить)\b', re.I)
OTHER_ACTION = re.compile(r'нажать|открыть|отправить|перейти|войти|выбрать|кликнуть|обновить|загрузить|'
                          r'вызвать|запрос|\b(?:GET|POST|PUT|PATCH|DELETE)\b', re.I)
VISIBLE = re.compile(SEEN.pattern + r'|указан|в пол[еяю]|в списке|на экране|экран|страниц|заголов|кнопк|'
                     r'иконк|значок|карточк|отмеч|активн|в шапке|в таблице|в корзине|счётчик|счетчик|'
                     r'загруж|скачива|письм|тело|body|введен|заполнен|пуст|«|"|`', re.I)
MESSAGE_QUOTE = re.compile(r'(?:сообщени|ошибк|уведомлени|предупреждени|алерт|тост)\w*[^«.;]{0,25}«([^»]+)»', re.I)
TOLD_MESSAGE = re.compile(r'(сообщени\w*|ошибк\w*|уведомлени\w*|текст\w*)\s*,?\s*(?:о том\s*,?\s*)?что\b', re.I)


def vague_expected(action, expected):
    """True when a step that does something reports only a state ("Почта подтверждена"), not what is seen."""
    if INPUT_ACTION.search(action) and not OTHER_ACTION.search(action):
        return False
    return not VISIBLE.search(expected)


def known_texts(d, case):
    """Everything a Ready case may quote: the materials as listed, the answers and the case's own inputs."""
    parts = list(d.get('sources') or [])
    for o in d.get('obligations') or []:
        if isinstance(o, dict):
            parts += [str(o.get('statement', '')), str(o.get('source', ''))]
    for q in d.get('questions') or []:
        if isinstance(q, dict) and is_text(q.get('answer')):
            parts += [str(q.get('text', '')), str(q['answer'])]
    parts += [str(case.get(k, '')) for k in ('title', 'data', 'preconditions')]
    for s in case.get('steps') or []:
        if isinstance(s, dict):
            parts += [str(s.get('action', '')), str(s.get('data', ''))]
    return ' '.join(parts).lower().replace('ё', 'е')


def is_text(value):
    return isinstance(value, str) and value.strip() != ''


def num(case_id):
    m = CASE_ID.fullmatch(case_id or '')
    return int(m.group(1)) if m else 0


def fmt_id(n):
    return f'LOCAL-{n:03d}'


def similar(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def stems(text):
    """Rough word stems: two texts with the same stems say the same thing ("Пустая почта" == "пустой почты")."""
    return {w[:5] for w in re.findall(r'\w+', text.lower()) if len(w) > 2}


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def feature_dir(workspace, slug):
    return Path(workspace) / 'qa-artifacts' / 'case-design' / slug


def load_saved(workspace, slug):
    """The last saved version. Falls back to cases.prev.json, and always adds the IDs already in Qase
    (published.json, written by the publisher), so deleting cases.json cannot reset the numbering."""
    folder = feature_dir(workspace, slug)
    data = None
    for name in ('cases.json', 'cases.prev.json'):
        path = folder / name
        if path.exists():
            candidate = load_json(path)
            if isinstance(candidate, dict) and candidate.get('schema') == SCHEMA:
                data = candidate
                break
    pub_path = folder / 'published.json'
    if pub_path.exists():
        pub = load_json(pub_path)
        titles = {lid: e.get('title', '') for lid, e in pub.get('cases', {}).items()}
        if titles:
            if data is None:
                data = {'schema': SCHEMA, 'cases': [], 'retired': [], 'obligations': [], 'questions': []}
            data['_published'] = titles
    return data


def check_text(where, text, errors, data_field=False):
    plain = strip_quotes(text)
    for rule, message in TEXT_RULES:
        if rule.search(plain):
            errors.append(f'{where}: {message}')
    if data_field and DATA_RULE[0].search(plain):
        errors.append(f'{where}: {DATA_RULE[1]}')


def validate(d, saved=None):
    """Return (errors, warnings). `saved` is the previously saved version of the same feature."""
    errors, warnings = [], []
    if not isinstance(d, dict):
        return ['top level must be a JSON object'], []
    if d.get('schema') != SCHEMA:
        errors.append(f'"schema" must be {SCHEMA}')
    if not isinstance(d.get('feature'), str) or not SLUG.fullmatch(d['feature']):
        errors.append('"feature" must be a lowercase slug, e.g. "registration"')
    if not is_text(d.get('feature_title')):
        errors.append('"feature_title" is required, e.g. "Регистрация"')
    if 'suite_parent' in d and not is_text(d['suite_parent']):
        errors.append('"suite_parent" must be the parent suite title, e.g. "Главная", or be left out')
    if is_text(d.get('suite_parent')) and is_text(d.get('feature_title')) \
            and d['suite_parent'].strip().lower() == d['feature_title'].strip().lower():
        errors.append('"suite_parent" equals "feature_title": give the part its own title, e.g. "Фильтры поиска"')
    if not isinstance(d.get('sources'), list) or not all(is_text(s) for s in d['sources']) or not d['sources']:
        errors.append('"sources" must list the materials used (non-empty strings)')
    for key in ('obligations', 'questions', 'cases'):
        if not isinstance(d.get(key), list):
            errors.append(f'"{key}" must be an array')
    screens = d.get('screens')
    if screens is not None and (not isinstance(screens, list) or len(screens) < 2
                                or not all(is_text(s) for s in screens)
                                or len({s.strip().lower() for s in screens}) != len(screens)):
        errors.append('"screens" must list at least 2 different screen names, e.g. ["Главная", "Результаты поиска", '
                      '"Страница объявления"], or be left out')
        screens = None
    if errors:
        return errors, warnings
    known_screens = {s.strip().lower() for s in screens} if screens else set()

    # Questions
    questions = {}
    for i, q in enumerate(d['questions'], 1):
        if not isinstance(q, dict) or not isinstance(q.get('id'), str) or not Q_ID.fullmatch(q['id']):
            errors.append(f'question {i}: needs "id" like Q-001'); continue
        if q['id'] in questions:
            errors.append(f'{q["id"]}: duplicate question ID')
        if not is_text(q.get('text')):
            errors.append(f'{q["id"]}: "text" is required')
        if 'answer' in q and not isinstance(q['answer'], str):
            errors.append(f'{q["id"]}: "answer" must be text')
        if is_text(q.get('answer')) and not is_text(q.get('answered_by')):
            errors.append(f'{q["id"]}: an answer needs "answered_by", e.g. "QA при генерации, 2026-12-22" '
                          f'or "Владелец продукта, 2026-12-23"')
        for key in ('guess', 'answered_by', 'asked'):
            if key in q and not isinstance(q[key], str):
                errors.append(f'{q["id"]}: "{key}" must be text')
        if 'general' in q and not isinstance(q['general'], bool):
            errors.append(f'{q["id"]}: "general" must be true or false')
        questions[q['id']] = q
    open_q = {qid for qid, q in questions.items() if not is_text(q.get('answer'))}
    # A question first seen in this draft must have been shown to the user before it is saved.
    saved_q = {q.get('id') for q in (saved or {}).get('questions', []) if isinstance(q, dict)}
    not_asked = sorted(qid for qid in open_q if qid not in saved_q and not is_text(questions[qid].get('asked')))
    for qid in not_asked:
        errors.append(f'{qid}: open question the user has not seen. Ask ALL such questions in ONE message '
                      f'(SKILL.md step 7), write the answers, and set "asked": "<today>" on each question you showed. '
                      f'If the user said "без вопросов", set "asked": "пропущено по просьбе QA"')

    # Obligations
    obligations = {}
    for i, o in enumerate(d['obligations'], 1):
        if not isinstance(o, dict) or not isinstance(o.get('id'), str) or not OBL_ID.fullmatch(o['id']):
            errors.append(f'obligation {i}: needs "id" like OBL-001'); continue
        oid = o['id']
        if oid in obligations:
            errors.append(f'{oid}: duplicate obligation ID')
        for key in ('statement', 'source'):
            if not is_text(o.get(key)):
                errors.append(f'{oid}: "{key}" is required')
        if o.get('evidence_kind') not in EVIDENCE:
            errors.append(f'{oid}: "evidence_kind" must be explicit, observed or inferred')
        obligations[oid] = o
    if not obligations:
        errors.append('"obligations" is empty: list what the product must do before writing cases')

    # Cases
    ids, linked_obl, used_q, step_keys = set(), set(), set(), {}
    for i, c in enumerate(d['cases'], 1):
        if not isinstance(c, dict):
            errors.append(f'case {i}: must be an object'); continue
        cid = c.get('id')
        tag = cid if isinstance(cid, str) else f'case {i}'
        if not isinstance(cid, str) or not CASE_ID.fullmatch(cid):
            errors.append(f'{tag}: "id" must look like LOCAL-001')
        elif cid in ids:
            errors.append(f'{tag}: duplicate case ID')
        ids.add(cid)
        title = c.get('title')
        if not is_text(title):
            errors.append(f'{tag}: "title" is required')
        else:
            for rule, message, must_match in TITLE_RULES:
                if bool(rule.search(title)) != must_match:
                    errors.append(f'{tag}: {message}')
        if c.get('status') not in STATUS:
            errors.append(f'{tag}: "status" must be Ready or Draft')
        if c.get('priority') not in PRIORITY:
            errors.append(f'{tag}: "priority" must be High, Medium or Low')
        if c.get('type') not in TYPES:
            errors.append(f'{tag}: "type" must be one of {", ".join(sorted(TYPES))}')
        if not is_text(c.get('defect')):
            errors.append(f'{tag}: "defect" is required: which bug this case catches')
        cs = c.get('screens')
        if c.get('type') == 'E2E':
            if not known_screens:
                errors.append(f'{tag}: an E2E case needs the top-level "screens" list (every screen the user gave)')
            elif not isinstance(cs, list) or len(cs) < 2 or not all(is_text(s) for s in cs):
                errors.append(f'{tag}: an E2E case needs "screens": the screens it passes, in order, at least 2')
            else:
                unknown = [s for s in cs if s.strip().lower() not in known_screens]
                if unknown:
                    errors.append(f'{tag}: screens {unknown} are not in the top-level "screens" list')
                if len({s.strip().lower() for s in cs}) < 2:
                    errors.append(f'{tag}: an E2E case must pass at least 2 DIFFERENT screens')
                if isinstance(c.get('steps'), list) and len(c['steps']) < len(cs):
                    errors.append(f'{tag}: fewer steps than screens: each screen needs at least one step with its check')
        elif cs is not None:
            errors.append(f'{tag}: "screens" is only for "type": "E2E"; remove it or make the case E2E')
        if 'goal' in c and not isinstance(c['goal'], str):
            errors.append(f'{tag}: "goal" must be text')
        for key in ('preconditions', 'data'):
            if not isinstance(c.get(key, ''), str):
                errors.append(f'{tag}: "{key}" must be text ("" when not needed)')
        check_text(f'{tag} title', c.get('title') or '', errors)
        check_text(f'{tag} preconditions', c.get('preconditions') or '', errors)
        check_text(f'{tag} data', c.get('data') or '', errors, data_field=True)

        obl = c.get('obligations')
        if not isinstance(obl, list) or not obl:
            errors.append(f'{tag}: "obligations" must list at least one OBL-ID')
        else:
            for oid in obl:
                if oid not in obligations:
                    errors.append(f'{tag}: unknown obligation {oid}')
                linked_obl.add(oid)

        qs = c.get('questions', [])
        if not isinstance(qs, list):
            errors.append(f'{tag}: "questions" must be an array'); qs = []
        for qid in qs:
            if qid not in questions:
                errors.append(f'{tag}: unknown question {qid}')
            used_q.add(qid)
        open_refs = [q for q in qs if q in open_q]
        if c.get('status') == 'Draft' and not open_refs:
            errors.append(f'{tag}: Draft must link at least one open question (Q-ID without answer); '
                          f'if every question is answered, update the case and make it Ready')
        if c.get('status') == 'Ready' and open_refs:
            errors.append(f'{tag}: Ready cannot depend on open questions {", ".join(open_refs)}; make it Draft')

        steps = c.get('steps')
        if not isinstance(steps, list) or not steps:
            errors.append(f'{tag}: "steps" must be a non-empty array'); continue
        if len(steps) > 12:
            warnings.append(f'{tag}: {len(steps)} steps; consider splitting into separate checks')
        for j, s in enumerate(steps, 1):
            if not isinstance(s, dict) or not is_text(s.get('action')) or not is_text(s.get('expected')):
                errors.append(f'{tag} step {j}: needs "action" and "expected"'); continue
            if 'data' in s and not isinstance(s['data'], str):
                errors.append(f'{tag} step {j}: "data" must be text')
            check_text(f'{tag} step {j} action', s['action'], errors)
            check_text(f'{tag} step {j} expected', s['expected'], errors)
            if absence_only(s['expected']):
                errors.append(f'{tag} step {j} expected: only says what is NOT there («{s["expected"][:80]}»). '
                              f'This also passes when the page is broken or empty. Add what MUST be seen: a message, '
                              f'an error at the field, or a prepared record that must stay')
            check_text(f'{tag} step {j} data', s.get('data', ''), errors, data_field=True)
            if vague_expected(s['action'], s['expected']):
                errors.append(f'{tag} step {j} expected: says a state, not what is seen («{s["expected"][:80]}»). '
                              f'Write what appears: a screen and its title, a text in «», a field value, '
                              f'a record in a list. Example: «Открывается кабинет, в шапке почта user@example.com»')
            if c.get('status') == 'Ready':
                if TOLD_MESSAGE.search(s['expected']):
                    errors.append(f'{tag} step {j} expected: retells a message («{s["expected"][:80]}»). Its text '
                                  f'is not known. Write only what is certain (an error at the field, the user stays '
                                  f'on the screen) or make the case Draft with a question about the text')
                corpus = known_texts(d, c)
                for quote in MESSAGE_QUOTE.findall(s['expected']):
                    if quote.strip().lower().replace('ё', 'е') not in corpus:
                        errors.append(f'{tag} step {j} expected: text «{quote[:60]}» is not in the materials. If it '
                                      f'is on the screenshot, add it to an obligation ("statement" or "source"). If '
                                      f'you made it up, make the case Draft with a question about the text')
        pre = (c.get('preconditions') or '').strip().lower()
        if pre and is_text(steps[0].get('action') if isinstance(steps[0], dict) else '') \
                and similar(pre, steps[0]['action']) > 0.93:
            warnings.append(f'{tag}: preconditions repeat step 1')
        key = tuple((s.get('action', '').strip().lower(), s.get('expected', '').strip().lower())
                    for s in steps if isinstance(s, dict))
        if key in step_keys:
            errors.append(f'{tag}: same steps as {step_keys[key]}: merge them or make them check different things')
        else:
            step_keys[key] = tag

    for oid, o in obligations.items():
        if oid not in linked_obl:
            reason = o.get('not_covered_reason', '')
            if not is_text(reason) or len(reason.strip()) < 15:
                errors.append(f'{oid}: no case covers it; add a case or write "not_covered_reason" (why not)')
            elif o.get('evidence_kind') == 'explicit':
                warnings.append(f'{oid}: an explicit requirement is not covered; make sure this is a real scope decision')
    for qid in sorted(open_q - used_q):
        if questions[qid].get('general') is not True:
            errors.append(f'{qid}: open question that no case uses. If its cases were removed, delete the question. '
                          f'If it is a general product question without a case (e.g. a default value), '
                          f'add "general": true')

    cases = [c for c in d['cases'] if isinstance(c, dict) and is_text(c.get('title')) and is_text(c.get('defect'))]
    for a_i, a in enumerate(cases):
        for b in cases[a_i + 1:]:
            if stems(a['title']) == stems(b['title']) or (
                    similar(a['title'], b['title']) >= 0.85 and stems(a['defect']) == stems(b['defect'])):
                warnings.append(f'{a.get("id")} / {b.get("id")}: same title and same "defect". Merge them ONLY if it is '
                                f'really one bug. If the bugs differ (other field, role, rule, result), keep both and '
                                f'rewrite "defect" of each so the difference is clear')
    groups = {}
    for c in cases:
        shape = QUOTED.sub('«»', c['title']).strip()
        if '«»' in shape:
            groups.setdefault(shape, []).append(c.get('id'))
    for shape, ids in groups.items():
        if len(ids) >= 3:
            warnings.append(f'{", ".join(ids)}: titles differ only by the value in «» ({shape}). If these are options '
                            f'of one control (list, chips, tabs, categories), write ONE case with all options in the '
                            f'steps (rules.md section 3). Keep separate only the options with their own logic')
    e2e = [c for c in d['cases'] if isinstance(c, dict) and c.get('type') == 'E2E']
    if e2e and len(e2e) < len(d['cases']):
        warnings.append('E2E cases are mixed with single-screen cases. Put E2E cases in their own feature, '
                        'e.g. "<area>-flows" with "feature_title": "Сквозные сценарии"')
    if len(e2e) > MAX_E2E:
        warnings.append(f'{len(e2e)} E2E cases. Keep only the key user paths (about 3–{MAX_E2E}); a check of one '
                        f'screen belongs to that screen\'s feature')
    if len(d['cases']) > 40:
        warnings.append(f'{len(d["cases"])} cases in one feature. Split the feature into parts with their own slugs '
                        f'(e.g. search-filters, search-results). Do not delete cases to get under 40')

    if saved:
        errors.extend(check_ids_against_saved(d, saved))
    return errors, warnings


def saved_titles(saved):
    titles = {}
    for c in saved.get('cases', []):
        titles[c['id']] = c['title']
    for r in saved.get('retired', []):
        titles.setdefault(r['id'], r['title'])
    for lid, title in saved.get('_published', {}).items():
        titles.setdefault(lid, title)
    return titles


def check_ids_against_saved(d, saved):
    errors = []
    titles = saved_titles(saved)
    max_used = max([num(i) for i in titles] + [0])
    next_free = max_used + 1
    for c in d['cases']:
        if not isinstance(c, dict) or not isinstance(c.get('id'), str) or not is_text(c.get('title')):
            continue
        cid = c['id']
        if cid in titles:
            bare = lambda t: re.sub(r'^\[[^\]]*\]\s*', '', t)
            if similar(bare(c['title']), bare(titles[cid])) < 0.5:
                errors.append(f'{cid} was «{titles[cid]}» in the saved version, now «{c["title"]}». '
                              f'Same ID = same check. If this is a different check, give it a new ID '
                              f'(next free: {fmt_id(next_free)})')
        elif num(cid) <= max_used:
            errors.append(f'{cid}: this number was already used in a saved version; new cases start at {fmt_id(next_free)}')
    q_texts = {q['id']: q['text'] for q in saved.get('retired_questions', [])}
    q_texts.update({q['id']: q['text'] for q in saved.get('questions', [])})
    q_max = max([qnum(i) for i in q_texts] + [0])
    for q in d['questions']:
        if not isinstance(q, dict) or not isinstance(q.get('id'), str) or not is_text(q.get('text')):
            continue
        qid = q['id']
        if qid in q_texts:
            if similar(q['text'], q_texts[qid]) < 0.5:
                errors.append(f'{qid} was «{q_texts[qid]}» in the saved version, now «{q["text"]}». Same ID = same '
                              f'question. A new question gets a new ID (next free: Q-{q_max + 1:03d})')
        elif qnum(qid) <= q_max:
            errors.append(f'{qid}: this number was already used; new questions start at Q-{q_max + 1:03d}')
    return errors


def qnum(qid):
    m = re.fullmatch(r'Q-(\d{3,})', qid or '')
    return int(m.group(1)) if m else 0


def retired_questions(d, saved):
    if not saved:
        return []
    current = {q['id'] for q in d['questions']}
    gone = {q['id']: q for q in saved.get('retired_questions', []) if q['id'] not in current}
    for q in saved.get('questions', []):
        if q['id'] not in current:
            gone[q['id']] = {'id': q['id'], 'text': q['text']}
    return [gone[k] for k in sorted(gone, key=qnum)]


def retired_list(d, saved):
    if not saved:
        return d.get('retired', []) if isinstance(d.get('retired'), list) else []
    now = datetime.now(timezone.utc).date().isoformat()
    current = {c['id'] for c in d['cases']}
    retired = {r['id']: r for r in saved.get('retired', []) if r['id'] not in current}
    for c in saved.get('cases', []):
        if c['id'] not in current:
            retired[c['id']] = {'id': c['id'], 'title': c['title'], 'retired_at': now}
    for lid, title in saved.get('_published', {}).items():
        if lid not in current and lid not in retired:
            retired[lid] = {'id': lid, 'title': title, 'retired_at': now}
    return [retired[k] for k in sorted(retired, key=num)]


# ---------- Markdown ----------

def esc(text):
    return (text or '').replace('|', '\\|').replace('\n', '<br>')


def render(d):
    q_by_id = {q['id']: q for q in d['questions']}
    out = [f'# {d["feature_title"]}: тест-кейсы', '',
           'Источники: ' + '; '.join(d['sources']), '']
    if d.get('screens'):
        out += ['Экраны: ' + '; '.join(d['screens']), '']
    ready = sum(c['status'] == 'Ready' for c in d['cases'])
    draft = len(d['cases']) - ready
    open_q = [q for q in d['questions'] if not is_text(q.get('answer'))]
    out += [f'Всего кейсов: {len(d["cases"])} (Ready {ready}, Draft {draft}). Открытых вопросов: {len(open_q)}.', '']
    for status in ('Ready', 'Draft'):
        selected = [c for c in d['cases'] if c['status'] == status]
        if not selected:
            continue
        out += [f'## {status}', '']
        for c in selected:
            out += [f'### {c["id"]}. {c["title"]}', '',
                    f'- **Priority:** {c["priority"]} · **Type:** {c["type"]}']
            if is_text(c.get('goal')):
                out.append(f'- **Цель:** {c["goal"]}')
            if c.get('screens'):
                out.append(f'- **Экраны:** {" → ".join(c["screens"])}')
            out.append(f'- **Ловит дефект:** {c["defect"]}')
            if is_text(c.get('preconditions')):
                out.append(f'- **Предусловия:** {c["preconditions"]}')
            if is_text(c.get('data')):
                out.append(f'- **Тестовые данные:** {c["data"]}')
            out += ['', '| № | Действие | Данные | Ожидаемый результат |', '|---|---|---|---|']
            for n, s in enumerate(c['steps'], 1):
                out.append(f'| {n} | {esc(s["action"])} | {esc(s.get("data", ""))} | {esc(s["expected"])} |')
            if c.get('questions'):
                out += ['', '**Зависит от вопросов:** ' + '; '.join(
                    f'{qid} {q_by_id[qid]["text"]}' for qid in c['questions'])]
            out.append('')
    out += ['## Вопросы', '']
    if d['questions']:
        for q in d['questions']:
            answer = q.get('answer', '').strip()
            general = ' (общий вопрос)' if q.get('general') else ''
            if answer:
                out.append(f'- **{q["id"]}.** {q["text"]}{general} — **Ответ:** {answer} ({q.get("answered_by", "")})')
            else:
                guess = f' Предполагается: {q["guess"].strip().rstrip(".")}.' if is_text(q.get('guess')) else ''
                out.append(f'- **{q["id"]}.** {q["text"]}{general} — *открыт*.{guess}')
    else:
        out.append('Нет.')
    out += ['', '## Покрытие требований', '', '| ID | Требование | Источник | Кейсы | Состояние |', '|---|---|---|---|---|']
    by_obl = {}
    for c in d['cases']:
        for oid in c['obligations']:
            by_obl.setdefault(oid, []).append(c)
    for o in d['obligations']:
        cs = by_obl.get(o['id'], [])
        if not cs:
            state = 'Не покрыто: ' + o.get('not_covered_reason', '')
        elif any(c['status'] == 'Ready' for c in cs):
            state = 'Покрыто'
        else:
            state = 'Покрыто черновиком (Draft)'
        out.append(f'| {o["id"]} | {esc(o["statement"])} | {esc(o["source"])} | '
                   f'{", ".join(c["id"] for c in cs) or "—"} | {esc(state)} |')
    if d.get('retired'):
        out += ['', '## Выведены из набора', '']
        out += [f'- {r["id"]} {r["title"]} ({r.get("retired_at", "")})' for r in d['retired']]
    return '\n'.join(out) + '\n'


# ---------- Commands ----------

def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.pending-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


LEAD_ID = re.compile(r'^(LOCAL-\d+|OBL-\d+|Q-\d+)')


def print_report(name, errors, warnings):
    """Errors of one case come together, so a fix touches one place."""
    def key(text):
        m = LEAD_ID.match(text)
        return (0, m.group(1)) if m else (1, '')
    for w in sorted(warnings, key=key):
        print(f'WARNING {name}: {w}')
    for e in sorted(errors, key=key):
        print(f'ERROR {name}: {e}')
    ids = sorted({LEAD_ID.match(e).group(1) for e in errors if LEAD_ID.match(e)})
    to_fix = [i for i in ids if not i.startswith('OBL-')]
    no_case = [i for i in ids if i.startswith('OBL-')]
    if to_fix:
        print(f'FIX ONLY: {", ".join(to_fix)}. Edit these entries in place; do not rewrite the whole file.')
    if no_case:
        print(f'NO CASE YET: {", ".join(no_case)}. Add cases for them with "add", or write "not_covered_reason".')


def cmd_prev(args):
    saved = load_saved(args.workspace, args.slug)
    if not saved:
        print(f'No saved version of "{args.slug}". Start IDs at LOCAL-001, OBL-001, Q-001.')
        return 0
    titles = saved_titles(saved)
    print(f'Saved cases of "{args.slug}" (keep these IDs for the same checks):')
    for c in saved['cases']:
        print(f'  {c["id"]} | {c["status"]} | {c["title"]}')
    for r in saved.get('retired', []):
        print(f'  {r["id"]} | retired | {r["title"]}')
    print(f'Next free case ID: {fmt_id(max(num(i) for i in titles) + 1)}')
    obl = [int(o['id'].split('-')[1]) for o in saved['obligations']]
    qs = [qnum(q['id']) for q in saved['questions'] + saved.get('retired_questions', [])]
    print(f'Next free obligation ID: OBL-{(max(obl) if obl else 0) + 1:03d}; next free question ID: Q-{(max(qs) if qs else 0) + 1:03d}')
    open_q = [q for q in saved['questions'] if not is_text(q.get('answer'))]
    if open_q:
        print('Open questions:')
        for q in open_q:
            print(f'  {q["id"]}: {q["text"]}')
    print(f'Full file: {(feature_dir(args.workspace, args.slug) / "cases.json").as_posix()}')
    return 0


def cmd_validate(args):
    d = load_json(args.draft)
    saved = load_saved(args.workspace, d.get('feature')) if isinstance(d, dict) and isinstance(d.get('feature'), str) else None
    errors, warnings = validate(d, saved)
    print_report(args.draft, errors, warnings)
    if errors:
        print(f'FAILED: {len(errors)} error(s). Fix them and run validate again.')
        return 1
    print(f'OK: {len(d["cases"])} cases valid.')
    return 0


def cmd_add(args):
    """Check a portion of cases and append it to the draft only if the portion has no errors."""
    d = load_json(args.draft)
    part = load_json(args.part)
    if isinstance(part, dict):
        part = part.get('cases')
    if not isinstance(part, list) or not part or not all(isinstance(c, dict) for c in part):
        print(f'FAILED: {args.part} must be a JSON array of cases: [ {{"id": "LOCAL-001", ...}}, ... ]')
        return 1
    if not isinstance(d, dict) or not isinstance(d.get('cases'), list):
        print(f'FAILED: {args.draft} must have "cases": [] (write obligations and questions there first)')
        return 1
    in_draft = {c.get('id') for c in d['cases'] if isinstance(c, dict)}
    part_ids = [c.get('id') for c in part]
    errors = [f'{cid}: already in {args.draft}. To change it, edit it there' for cid in part_ids if cid in in_draft]
    errors += [f'{cid}: twice in this portion' for cid in set(part_ids) if part_ids.count(cid) > 1 and cid]
    combined = dict(d, cases=d['cases'] + part)
    saved = load_saved(args.workspace, d.get('feature')) if isinstance(d.get('feature'), str) else None
    all_errors, all_warnings = validate(combined, saved)
    mine = re.compile(r'\b(' + '|'.join(re.escape(str(cid)) for cid in part_ids if cid) + r')\b') \
        if any(part_ids) else None
    top =[e for e in all_errors if not LEAD_ID.match(e) and not e.startswith('case ')
           and not e.startswith('"obligations" is empty')]
    errors += top + [e for e in all_errors if mine and mine.search(e) and e not in top]
    errors += [e for e in all_errors if e.startswith('case ')]
    warnings = [w for w in all_warnings if mine and mine.search(w)]
    print_report(args.part, errors, warnings)
    if errors:
        print(f'NOT ADDED: {len(errors)} error(s). Fix them in {args.part} and run add again.')
        return 1
    atomic_write(Path(args.draft), json.dumps(combined, ensure_ascii=False, indent=2) + '\n')
    os.remove(args.part)
    covered = {o for c in combined['cases'] for o in (c.get('obligations') or [])}
    left = [o['id'] for o in d.get('obligations', []) if isinstance(o, dict)
            and o.get('id') not in covered and not is_text(o.get('not_covered_reason'))]
    nums = [num(c.get('id')) for c in combined['cases']] + ([num(i) for i in saved_titles(saved)] if saved else [])
    next_id = fmt_id(max(nums + [0]) + 1)
    print(f'ADDED {len(part)} cases to {args.draft}: now {len(combined["cases"])}. Next free ID {next_id}. '
          f'Obligations without a case: {", ".join(left) or "none"}.')
    return 0


def similar_questions(ws, saved_now):
    """Open questions of the features just saved that are nearly the same as an open question of another feature."""
    root = Path(ws) / 'qa-artifacts' / 'case-design'
    pool = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith('_')) if root.exists() else []:
        data = load_saved(ws, folder.name)
        if not data:
            continue
        for q in data.get('questions', []):
            if not is_text(q.get('answer')):
                pool.append((folder.name, q['id'], q['text']))
    bare = lambda t: t.lower()
    lines = []
    for i, (fa, qa, ta) in enumerate(pool):
        for fb, qb, tb in pool[i + 1:]:
            if fa == fb or (fa not in saved_now and fb not in saved_now):
                continue
            if similar(bare(ta), bare(tb)) >= 0.8:
                lines.append(f'SAME QUESTION? {fa}/{qa} and {fb}/{qb}: «{ta}» / «{tb}». In the reply to the user, ask it '
                             f'once with both IDs; apply the answer to both features')
    return lines


def cmd_save(args):
    pairs = []
    for item in args.items:
        if '=' not in item:
            print(f'ERROR: "{item}" must look like slug=path/to/draft.json'); return 1
        slug, path = item.split('=', 1)
        pairs.append((slug, path))
    prepared, failed = [], False
    for slug, path in pairs:
        d = load_json(path)
        if isinstance(d, dict) and d.get('feature') != slug:
            print(f'ERROR {path}: "feature" is "{d.get("feature")}" but saving as "{slug}"'); failed = True; continue
        saved = load_saved(args.workspace, slug)
        errors, warnings = validate(d, saved)
        print_report(path, errors, warnings)
        if errors:
            failed = True
        else:
            prepared.append((slug, d, saved))
    if failed:
        print('NOTHING SAVED. Fix the errors and run save again.')
        return 1
    ws = Path(args.workspace)
    stamp = datetime.now(timezone.utc)
    features = []
    for slug, d, saved in prepared:
        folder = feature_dir(ws, slug)
        current = folder / 'cases.json'
        if current.exists():
            shutil.copyfile(current, folder / 'cases.prev.json')
        d['retired'] = retired_list(d, saved)
        d['retired_questions'] = retired_questions(d, saved)
        d['saved_at'] = stamp.isoformat()
        atomic_write(current, json.dumps(d, ensure_ascii=False, indent=2) + '\n')
        atomic_write(folder / 'cases.md', render(d))
        ready = sum(c['status'] == 'Ready' for c in d['cases'])
        features.append({
            'feature': slug,
            'cases_json': current.relative_to(ws).as_posix(),
            'cases_md': (folder / 'cases.md').relative_to(ws).as_posix(),
            'case_count': len(d['cases']), 'ready': ready, 'draft': len(d['cases']) - ready,
            'open_questions': sum(not is_text(q.get('answer')) for q in d['questions']),
            'retired': len(d['retired']),
        })
    for line in similar_questions(ws, [slug for slug, _, _ in prepared]):
        print(line)
    latest = {'generation_id': stamp.strftime('%Y%m%dT%H%M%SZ'), 'saved_at': stamp.isoformat(), 'features': features}
    atomic_write(ws / 'qa-artifacts' / 'case-design' / 'latest.json', json.dumps(latest, ensure_ascii=False, indent=2) + '\n')
    for f in features:
        print(f'SAVED {f["feature"]}: {f["case_count"]} cases (Ready {f["ready"]}, Draft {f["draft"]}), '
              f'open questions {f["open_questions"]}, retired {f["retired"]} -> {f["cases_json"]}, {f["cases_md"]}')
    print(f'latest.json updated, generation {latest["generation_id"]}.')
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except AttributeError:
            pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('prev'); a.add_argument('slug'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('validate'); a.add_argument('draft'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('add'); a.add_argument('draft'); a.add_argument('part'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('save'); a.add_argument('items', nargs='+'); a.add_argument('--workspace', default='.')
    args = p.parse_args()
    return {'prev': cmd_prev, 'validate': cmd_validate, 'add': cmd_add, 'save': cmd_save}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
