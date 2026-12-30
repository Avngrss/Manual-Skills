#!/usr/bin/env python3
"""qa-case-design helper. Standard library only (Python 3.9+).

  python qa_cases.py prev <slug> [--workspace DIR]
      Show the saved cases of a feature: IDs, titles, open questions, next free ID.
  python qa_cases.py start <slug> [--workspace DIR]
      Begin work on a feature: put the saved version into _work/<slug>.json to edit it, or say that it is new.
  python qa_cases.py materials <slug> <file> [<file> ...] [--workspace DIR]
      Compare the materials with the copies kept at the last save and print what changed. `save` keeps the new ones.
  python qa_cases.py stand read|login|write|allow|blocked ["text"] [--workspace DIR]
      Mode of the browser guard (stand_guard.ts): read-only, or open for 10 minutes; what it has blocked.
  python qa_cases.py plan <draft.json> [--workspace DIR]
      Work out the checks each requirement needs from its technique, write them into the draft as "checks"
      and print the list with the questions, ready to show to the user.
  python qa_cases.py reply <draft.json> [Q1=да Q2="текст" Q3=?] [--skip 1.2="причина"] [--by WHO] [--no-questions]
      Write the user's reply: answers, dropped checks, approval of the plan.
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
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from difflib import SequenceMatcher, unified_diff
from itertools import product
from pathlib import Path

SCHEMA = 2
STATUS = {'Ready', 'Draft'}
PRIORITY = {'High', 'Medium', 'Low'}
TYPES = {'Smoke', 'Functional', 'Negative', 'Boundary', 'Integration', 'Security', 'Usability', 'Navigation', 'E2E'}
MAX_E2E = 8
EVIDENCE = {'explicit', 'observed', 'live', 'inferred'}
STAND_MINUTES = 10
BY_DEFAULT = re.compile(r'по умолчанию', re.I)
SECRET_URL = re.compile(r'//[^/]*@|[?&#](?:access_)?(?:token|key|password|secret|code)=', re.I)
SLUG = re.compile(r'[a-z][a-z0-9-]{0,63}')
CASE_ID = re.compile(r'LOCAL-(\d{3,})')
OBL_ID = re.compile(r'OBL-\d{3,}')
CHECK_ID = re.compile(r'(OBL-\d{3,})\.(\d+)')
TECHNIQUES = {'single', 'variants', 'boundary', 'table'}
MAX_COMBINATIONS = 200
TIME_CHECK = 'создано до срока, действие после срока'
MAX_QUESTIONS = 12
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
VAGUE_DATA = re.compile(r'\b(?:не)?(?:валидн|корректн|правильн|верн|подходящ)\w*\s+(?:данн|значени|почт|парол|телефон|'
                        r'email|e-mail|логин|им[яе]|файл|дат)\w*(?!\w|\s*[:—(«=A-Za-z0-9])|тестовые данные|\bлюб(?:ой|ая|ое|ые)\b|как(?:ой|ая|ое)-нибудь',
                        re.I)
TYPES_VALUE = re.compile(r'^\s*(ввести|заполнить|вставить)\b', re.I)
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
        # A guess is not a source: a message text written into an inferred requirement proves nothing.
        if isinstance(o, dict) and o.get('evidence_kind') != 'inferred':
            parts += [str(o.get('statement', '')), str(o.get('source', ''))]
    for q in d.get('questions') or []:
        if isinstance(q, dict) and is_text(q.get('answer')):
            parts += [str(q.get('text', '')), str(q['answer'])]
    parts += [str(case.get(k, '')) for k in ('data', 'preconditions')]
    for s in case.get('steps') or []:
        if isinstance(s, dict):
            parts += [str(s.get('action', '')), str(s.get('data', ''))]
    return ' '.join(parts).lower().replace('ё', 'е')


def is_text(value):
    return isinstance(value, str) and value.strip() != ''


# ---------- Techniques: which checks a requirement needs ----------

def parse_limit(value):
    """A boundary value: a number or an ISO date. None when it is neither."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def boundary_checks(o):
    limits = {k: parse_limit(o[k]) for k in ('min', 'max') if o.get(k) is not None}
    if not limits:
        return [], ['"boundary" needs "min" and/or "max": the smallest / largest value the rule still accepts']
    if None in limits.values():
        return [], ['"min" and "max" must be numbers or dates like "2026-12-31"']
    if len({type(v) for v in limits.values()}) > 1:
        return [], ['"min" and "max" must be of one kind: two numbers or two dates']
    if len(limits) == 2 and limits['min'] > limits['max']:
        return [], ['"min" is greater than "max"']
    dates = isinstance(next(iter(limits.values())), date)
    step = o.get('step')
    if step is None:
        exponent = 0 if dates else min([0] + [v.as_tuple().exponent for v in limits.values()])
        step = Decimal(1).scaleb(exponent)
    elif isinstance(step, bool) or not isinstance(step, (int, float)) or step <= 0 or (dates and step != int(step)):
        return [], ['"step" must be a positive number: the smallest change of the value (whole days for dates)']
    step = timedelta(days=int(step)) if dates else Decimal(str(step))
    unit = f' {o["unit"].strip()}' if is_text(o.get('unit')) else ''
    points = []
    if 'min' in limits:
        points += [(limits['min'] - step, 'правило не выполнено'), (limits['min'], 'правило выполнено')]
    if 'max' in limits:
        points += [(limits['max'], 'правило выполнено'), (limits['max'] + step, 'правило не выполнено')]
    checks, seen = [], set()
    for value, outcome in points:
        if value not in seen:
            seen.add(value)
            shown = value.isoformat() if dates else format(value, 'f')
            checks.append({'text': f'{shown}{unit} — {outcome}', 'value': value})
    return checks, []


def table_checks(o):
    """Conditions, statuses or roles: every combination must have exactly one stated outcome."""
    conditions, rules = o.get('conditions'), o.get('rules')
    if not isinstance(conditions, dict) or not conditions or not all(
            isinstance(v, list) and v and all(is_text(x) for x in v) and len(set(v)) == len(v)
            for v in conditions.values()):
        return [], ['"table" needs "conditions": {"Роль": ["гость", "админ"], "Действие": ["открыть", "удалить"]}']
    if not isinstance(rules, list) or not rules:
        return [], ['"table" needs "rules": [{"when": {"Роль": "гость"}, "then": "отказ"}]']
    errors, parsed, checks = [], [], []
    for i, rule in enumerate(rules, 1):
        if not isinstance(rule, dict) or not isinstance(rule.get('when'), dict) or not is_text(rule.get('then')):
            errors.append(f'rule {i}: needs "when" (condition: value) and "then" (the outcome)'); continue
        when = {k: v if isinstance(v, list) else [v] for k, v in rule['when'].items()}
        bad = [f'{k}: {x}' for k, v in when.items() for x in v if x not in conditions.get(k, [])]
        bad += [k for k, v in when.items() if not v]
        if bad:
            errors.append(f'rule {i}: not in "conditions": {", ".join(bad)}'); continue
        parsed.append((i, when, rule['then'].strip().lower()))
        left = ', '.join(f'{k}: {" / ".join(when[k])}' for k in conditions if k in when) or 'всегда'
        checks.append({'text': f'{left} → {rule["then"].strip()}', 'questions': [rule['question']] if rule.get('question') else [],
                       'values': [x for v in when.values() if len(v) == 1 for x in v]})
    if errors:
        return [], errors
    total = 1
    for v in conditions.values():
        total *= len(v)
    if total > MAX_COMBINATIONS:
        return [], [f'{total} combinations: split the requirement into smaller tables (up to {MAX_COMBINATIONS})']
    missing, clashes = [], {}
    for combo in product(*conditions.values()):
        point = dict(zip(conditions, combo))
        hits = [(i, then) for i, when, then in parsed if all(point[k] in v for k, v in when.items())]
        shown = ', '.join(f'{k}: {v}' for k, v in point.items())
        if not hits:
            missing.append(shown)
        elif len({then for _, then in hits}) > 1:
            clashes.setdefault(tuple(i for i, _ in hits), shown)
    if missing:
        errors.append(f'no outcome for {len(missing)} combination(s): {"; ".join(missing[:5])}'
                      f'{" …" if len(missing) > 5 else ""}. Add a rule. If the materials do not say, write your guess '
                      f'in "then" and link a question: "question": "Q-xxx"')
    for ids, shown in clashes.items():
        errors.append(f'rules {", ".join(map(str, ids))} give different outcomes for {shown}. Fix them; if the '
                      f'materials contradict each other, leave one rule and link a question')
    return checks, errors


def needed_checks(o):
    """(checks, errors) of one requirement. A check: text, the questions its outcome waits for, and for some
    "value" (a boundary), "values" (conditions of a table), "setup" (a state that has to be prepared)."""
    technique = o.get('technique')
    if technique not in TECHNIQUES:
        return [], [f'"technique" must be one of {", ".join(sorted(TECHNIQUES))} (schema.md, Technique)']
    errors = []
    if technique == 'boundary':
        checks, errors = boundary_checks(o)
    elif technique == 'table':
        checks, errors = table_checks(o)
    elif technique == 'variants':
        items = o.get('items')
        if not isinstance(items, list) or len(items) < 2 or not all(is_text(x) for x in items) \
                or len({x.strip().lower() for x in items}) != len(items):
            return [], ['"variants" needs "items": at least 2 different classes of values, options or paths']
        checks = [{'text': x.strip()} for x in items]
    else:
        checks = [{'text': str(o.get('statement', '')).strip()}]
    if not isinstance(o.get('time', False), bool):
        errors.append('"time" must be true or false')
    elif o.get('time'):
        checks.append({'text': TIME_CHECK})
        if not is_text(o.get('setup')) and not o.get('setup_question'):
            errors.append('"time" needs "setup": how the tester gets a record whose date has passed (a ready record, '
                          'a script, an admin screen). Not known → a question and "setup_question": "Q-xxx"')
    for c in checks:
        waits = [o.get('question')]
        if c['text'] == TIME_CHECK or not o.get('time'):
            waits.append(o.get('setup_question'))
            c['setup'] = is_text(o.get('setup')) or bool(o.get('setup_question'))
        c['questions'] = c.get('questions', []) + [q for q in waits if q]
    return list({c['text']: c for c in reversed(checks)}.values())[::-1], errors


def list_checks(d, allocate=False):
    """(checks with IDs, errors). A check keeps its ID while its text is the same. A new one has the ID None
    until `plan` allocates it, so an ID never moves to another check."""
    known, top = {}, {}
    for c in d.get('checks') or []:
        m = CHECK_ID.fullmatch(str(c.get('id'))) if isinstance(c, dict) else None
        if m:
            known[(m.group(1), c.get('text'))] = c['id']
            top[m.group(1)] = max(top.get(m.group(1), 0), int(m.group(2)))
    # A number once given is never given again, even when its check is gone from the plan.
    used = []
    if known:
        used += [i for c in d.get('cases') or [] if isinstance(c, dict) and isinstance(c.get('covers'), list)
                 for i in c['covers']]
        used += (d.get('approved') or {}).get('checks') or []
        used += [i for o in d.get('obligations') or [] if isinstance(o, dict) for i in o.get('skipped_checks') or {}]
    for cid in used:
        m = CHECK_ID.fullmatch(str(cid))
        if m:
            top[m.group(1)] = max(top.get(m.group(1), 0), int(m.group(2)))
    out, errors = [], []
    for o in d.get('obligations') or []:
        if not isinstance(o, dict) or not isinstance(o.get('id'), str):
            continue
        checks, problems = needed_checks(o)
        errors += [f'{o["id"]}: {p}' for p in problems]
        for c in checks:
            cid = known.get((o['id'], c['text']))
            if cid is None and allocate:
                top[o['id']] = top.get(o['id'], 0) + 1
                cid = f'{o["id"]}.{top[o["id"]]}'
            out.append(dict(c, id=cid, obligation=o['id']))
    return out, errors


def short_check(cid):
    """OBL-001.2 -> 1.2, as the user sees it."""
    m = CHECK_ID.fullmatch(cid)
    return f'{int(m.group(1)[4:])}.{m.group(2)}'


def case_text(c):
    parts = [c.get('title'), c.get('preconditions'), c.get('data')]
    for s in c.get('steps') or []:
        if isinstance(s, dict):
            parts += [s.get('action'), s.get('data'), s.get('expected')]
    return ' '.join(p for p in parts if isinstance(p, str))


def has_value(text, value):
    """True when a boundary value stands in the case text."""
    if isinstance(value, date):
        return value.isoformat() in text or value.strftime('%d.%m.%Y') in text
    text = text.replace('−', '-')
    joined = re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))', '', text)
    return any(Decimal(n.replace(',', '.')) == value
               for t in (text, joined) for n in re.findall(r'(?<!\d)-?\d+(?:[.,]\d+)?', t))


def names(text, value):
    """True when the text names the value in any word form: «гость» in «открыта гостем»."""
    words = re.findall(r'\w+', text.lower())
    return all(any(w.startswith(v[:max(3, min(5, len(v) - 2))]) for w in words)
               for v in re.findall(r'\w+', value.lower()) if len(v) > 2)


LENGTH_NOTE = re.compile(r'(\S+)\s*\((\d+)\s*(?:знак|символ)')


def wrong_length(text):
    """A sample value whose stated length is a miscount: "Abcd12 (7 знаков)"."""
    for token, stated in LENGTH_NOTE.findall(text or ''):
        value = token.strip('«»"`')
        if not re.search(r'[A-Za-z0-9]', value) or '…' in value or '...' in value:
            continue
        if 0 < abs(len(value) - int(stated)) <= 5:
            return value, int(stated)
    return None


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


TWO_RULES = re.compile(r';|\bа также\b|\s+и\s+', re.I)
NUMBER = re.compile(r'\d+(?:[.,]\d+)?')


def doubtful_obligations(items):
    """Warnings: one statement that may hold two rules; two sources that may give different numbers for one rule."""
    out = []
    items = [o for o in items if is_text(o.get('statement')) and is_text(o.get('source'))]
    for i, a in enumerate(items):
        if a.get('technique') == 'single' and TWO_RULES.search(strip_quotes(a['statement'])):
            out.append(f'{a["id"]}: «{a["statement"]}» may be two rules. If they can fail separately, make two '
                       f'obligations or "variants"; if it is one rule, leave it')
        for b in items[i + 1:]:
            na, nb = (set(NUMBER.findall(x['statement'])) for x in (a, b))
            if na and nb and na != nb and a['source'].strip().lower() != b['source'].strip().lower() \
                    and similar(NUMBER.sub('', a['statement']), NUMBER.sub('', b['statement'])) >= 0.75:
                out.append(f'{a["id"]} and {b["id"]}: «{a["statement"]}» ({a["source"]}) / «{b["statement"]}» '
                           f'({b["source"]}). If this is one rule, the sources disagree: keep one obligation and ask a '
                           f'question with "versions"')
    return out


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
        if titles and data is not None:
            data['_qase'] = {lid: e.get('qase_id') for lid, e in pub.get('cases', {}).items()}
        if titles:
            if data is None:
                data = {'schema': SCHEMA, 'cases': [], 'retired': [], 'obligations': [], 'questions': []}
            data['_published'] = titles
    return data


def load_others(workspace, slug):
    """Every other saved feature: slug -> its cases.json."""
    root = Path(workspace) / 'qa-artifacts' / 'case-design'
    out = {}
    for folder in sorted(root.iterdir()) if root.exists() else []:
        if folder.is_dir() and not folder.name.startswith('_') and folder.name != slug:
            data = load_saved(workspace, folder.name)
            if data and is_text(data.get('feature_title')):
                out[folder.name] = data
    return out


# ---------- What changed since the saved version ----------

NOT_A_RULE = {'skipped_checks', 'not_covered_reason', 'source'}


def rule_of(o, like):
    """The part of an obligation that decides its checks. A version from before techniques has only the statement."""
    if 'technique' not in like:
        return {'statement': str(o.get('statement', '')).strip()}
    return {k: v for k, v in o.items() if k not in NOT_A_RULE}


def changes_since(d, saved):
    """{'added': [new], 'changed': [(old, new)], 'removed': [old]} of the obligations."""
    old = {o['id']: o for o in (saved or {}).get('obligations', [])}
    new = {o['id']: o for o in d.get('obligations', []) if isinstance(o, dict) and isinstance(o.get('id'), str)}
    return {'added': [o for i, o in new.items() if i not in old],
            'changed': [(old[i], o) for i, o in new.items() if i in old and rule_of(o, old[i]) != rule_of(old[i], old[i])],
            'removed': [o for i, o in old.items() if i not in new]}


def obligations_of(case):
    ids = case.get('covers') if isinstance(case.get('covers'), list) else case.get('obligations') or []
    return {str(i).split('.')[0] for i in ids}


def related_features(d, others):
    """Saved features this one may break: the same area, or one of them names the other."""
    def statements(data):
        return ' '.join(str(o.get('statement', '')) for o in data.get('obligations') or [] if isinstance(o, dict))
    own, title, parent = statements(d), str(d.get('feature_title', '')), str(d.get('suite_parent') or '').strip().lower()
    return [slug for slug, o in others.items()
            if (parent and str(o.get('suite_parent') or '').strip().lower() == parent)
            or names(own, o['feature_title']) or (title and names(statements(o), title))]


def from_stand(q):
    """The version of a question that was seen on the stand, or None."""
    versions = q.get('versions') if isinstance(q.get('versions'), list) else []
    return next((v for v in versions if isinstance(v, dict)
                 and str(v.get('source', '')).strip().lower().startswith('стенд')), None)


def check_live(d, checks, questions):
    """What was seen on a stand shows how the product works now, not how it must work."""
    errors, stand = [], d.get('stand')
    if stand is not None:
        if not isinstance(stand, dict) or not is_text(stand.get('role')) \
                or not re.match(r'https?://\S+$', str(stand.get('url'))):
            errors.append('"stand" needs "url" (https://…) and "role" (who was signed in, or «гость»)')
        else:
            if set(stand) - {'url', 'role'}:
                errors.append('"stand" has only "url" and "role": no logins, passwords or tokens in this file')
            if SECRET_URL.search(stand['url']):
                errors.append('"stand": the address holds a secret; write it without the login or the token')
    waits = {}
    for c in checks:
        waits.setdefault(c['obligation'], set()).update(c['questions'])
    for o in d['obligations']:
        if not isinstance(o, dict) or not isinstance(o.get('id'), str):
            continue
        oid, kind, asked = o['id'], o.get('evidence_kind'), waits.get(o['id'], set())
        if kind in ('live', 'observed') and BY_DEFAULT.search(strip_quotes(str(o.get('statement', '')))) and not asked:
            errors.append(f'{oid}: what is seen now is a current value, not a default. Ask a question and link it here: '
                          f'"question": "Q-xxx"')
        if kind != 'live':
            continue
        seen = o.get('seen')
        if stand is None:
            errors.append(f'{oid}: "live" needs the top-level "stand": {{"url": "https://…", "role": "покупатель"}}')
        if not isinstance(seen, dict) or not all(is_text(seen.get(k)) for k in ('did', 'shows', 'at')) \
                or not isinstance(parse_limit(seen['at']), date):
            errors.append(f'{oid}: "live" needs "seen": {{"did": "что сделал", "shows": "что увидел", "at": "2026-12-30"}}')
        if o.get('technique') in ('boundary', 'table') and not asked:
            errors.append(f'{oid}: a stand shows one example, not a limit or a rule of combinations. Link a question: '
                          f'"question": "Q-xxx", with what you saw in its "guess"')
        if any(from_stand(questions[q]) for q in asked if q in questions):
            errors.append(f'{oid}: the stand differs from the materials, so the obligation stays by the materials: '
                          f'write their rule and source, and their "evidence_kind", not "live"')
    return errors


def check_neighbours(d, saved, others):
    """The answer "what else can break" for each related saved feature and each screen the model named."""
    items = d.get('neighbours', [])
    if not isinstance(items, list) or not all(isinstance(n, dict) for n in items):
        return ['"neighbours" must be an array of objects (schema.md, Neighbours)']
    errors, answered = [], set()
    own = {o['id'] for o in d['obligations'] if isinstance(o, dict) and isinstance(o.get('id'), str)}
    for i, n in enumerate(items, 1):
        slug, name = n.get('feature'), n.get('feature') or n.get('screen')
        if not is_text(name):
            errors.append(f'neighbour {i}: needs "feature" (a saved slug) or "screen" (a name)'); continue
        if slug and slug not in others:
            errors.append(f'neighbour {name}: no such saved feature; for a screen without saved cases use "screen"'); continue
        answered.add(slug)
        if is_text(n.get('skip')):
            continue
        run, obl = n.get('run'), n.get('obligation')
        if not is_text(n.get('risk')) or not (run or obl):
            errors.append(f'neighbour {name}: write "risk" (what can break there) with "run" (its saved cases) or '
                          f'"obligation" (a rule of this feature that checks it), or "skip": why nothing can break')
            continue
        if obl and obl not in own:
            errors.append(f'neighbour {name}: unknown obligation {obl}')
        if run:
            known = {c['id'] for c in others[slug]['cases']} if slug else set()
            bad = [str(x) for x in run if x not in known] if isinstance(run, list) else [str(run)]
            if bad:
                errors.append(f'neighbour {name}: no such saved cases: {", ".join(bad)}')
    if saved is None or any(changes_since(d, saved).values()):
        for slug in related_features(d, others):
            if slug not in answered:
                cases = '; '.join(f'{c["id"]} {c["title"]}' for c in others[slug]['cases'][:30])
                errors.append(f'neighbours: what can this change break in {slug} «{others[slug]["feature_title"]}»? '
                              f'Add it to "neighbours". Its cases: {cases}')
    return errors


def check_text(where, text, errors, data_field=False):
    plain = strip_quotes(text)
    for rule, message in TEXT_RULES:
        if rule.search(plain):
            errors.append(f'{where}: {message}')
    if data_field and DATA_RULE[0].search(plain):
        errors.append(f'{where}: {DATA_RULE[1]}')
    if data_field and VAGUE_DATA.search(plain):
        errors.append(f'{where}: «{VAGUE_DATA.search(plain).group(0)}» is not a value. Write the value itself, e.g. '
                      f'user@example.com')


def validate(d, saved=None, plan_only=False, others=None):
    """Return (errors, warnings). `saved` is the previously saved version of the same feature.
    `plan_only` checks requirements and questions, before the user saw them and before any case."""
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
    not_asked = [] if plan_only else sorted(qid for qid in open_q if qid not in saved_q and not is_text(questions[qid].get('asked')))
    for qid in not_asked:
        errors.append(f'{qid}: open question the user has not seen. Run "plan", show ALL such questions in ONE '
                      f'message, then write the answers with "reply"')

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
            errors.append(f'{oid}: "evidence_kind" must be explicit, observed, live or inferred')
        obligations[oid] = o
    if not obligations:
        errors.append('"obligations" is empty: list what the product must do before writing cases')

    # Checks each requirement needs
    checks, problems = list_checks(d)
    errors += problems
    for c in checks:
        errors += [f'{c["obligation"]}: unknown question {q}' for q in c['questions']
                   if q not in questions and f'{c["obligation"]}: unknown question {q}' not in errors]
    waited = {q for c in checks for q in c['questions']}
    for qid, q in questions.items():
        if 'versions' not in q:
            continue
        v = q['versions']
        if not isinstance(v, list) or len(v) < 2 or not all(
                isinstance(x, dict) and is_text(x.get('source')) and is_text(x.get('says')) for x in v) \
                or len({x['says'].strip().lower() for x in v}) < 2:
            errors.append(f'{qid}: "versions" needs at least 2 different ones: '
                          f'[{{"source": "История", "says": "от 8 знаков"}}, {{"source": "Скриншот", "says": "от 6"}}]')
        elif qid not in waited:
            errors.append(f'{qid}: sources disagree, but no obligation waits for the answer. '
                          f'Add "question": "{qid}" to the obligation')
    errors += check_live(d, checks, questions)
    errors += check_neighbours(d, saved, others or {})
    if plan_only:
        warnings += doubtful_obligations(list(obligations.values()))
    if plan_only:
        if saved:
            errors.extend(check_ids_against_saved(d, saved))
        return errors, warnings
    approved = d.get('approved')
    if any(c['id'] is None for c in checks):
        errors.append('plan: requirements changed after the last "plan". Run "plan" again')
    elif not isinstance(approved, dict) or not isinstance(approved.get('checks'), list):
        errors.append('plan: the user has not approved the list of checks. Run "plan", show it, then "reply"')
    else:
        late = [c for c in checks if c['id'] not in approved['checks']]
        if late:
            warnings.append('plan: checks added after the approval, name them in the reply to the user: '
                            + '; '.join(f'{short_check(c["id"])} {c["text"]}' for c in late))
    check_by_id = {c['id']: c for c in checks if c['id']}
    kind = {oid: o.get('evidence_kind') for oid, o in obligations.items()}

    # Cases
    ids, covered, used_q, step_keys = set(), set(), set(), {}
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

        covers = c.get('covers')
        if not isinstance(covers, list) or not covers:
            errors.append(f'{tag}: "covers" must list at least one check ID printed by "plan", e.g. "OBL-001.2"')
            covers = []
        text = case_text(c)
        for chk in covers:
            check = check_by_id.get(chk) if isinstance(chk, str) else None
            if check is None:
                errors.append(f'{tag}: unknown check {chk}; take the IDs from "plan"'); continue
            covered.add(chk)
            if 'value' in check and not has_value(text, check['value']):
                errors.append(f'{tag}: covers {chk} «{check["text"]}», but this value is not in the case. '
                              f'Put it into the step data')
            for q in check['questions']:
                if q not in (c.get('questions') or []):
                    errors.append(f'{tag}: the outcome of {chk} depends on {q}; add it to "questions"')
            lost = [v for v in check.get('values', []) if not names(text, v)]
            if lost:
                warnings.append(f'{tag}: covers {chk} «{check["text"]}», but the case does not name: {", ".join(lost)}. '
                                f'Say it in preconditions, data or a step')
            if check.get('setup') and not is_text(c.get('data')):
                errors.append(f'{tag}: {chk} needs a prepared state. Write into "data" what to prepare and how: '
                              f'«Требуется подготовить: …»')
        for where, value in [('data', c.get('data'))] + [
                (f'step {j} data', s.get('data')) for j, s in enumerate(c.get('steps') or [], 1) if isinstance(s, dict)]:
            miscount = wrong_length(value) if isinstance(value, str) else None
            if miscount:
                errors.append(f'{tag} {where}: «{miscount[0]}» has {len(miscount[0])} characters, not {miscount[1]}')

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

        guessed = sorted({chk.split('.')[0] for chk in covers if isinstance(chk, str) and chk in check_by_id
                          and kind.get(chk.split('.')[0]) == 'inferred'})
        if c.get('status') == 'Ready' and guessed and not any(q in questions and q not in open_q for q in qs):
            errors.append(f'{tag}: Ready stands on a guess ({", ".join(guessed)} is "inferred"). Link the answered '
                          f'question that confirms it, or make the case Draft with an open question')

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
            if TYPES_VALUE.search(s['action']) and not any(
                    is_text(x) for x in (s.get('data'), c.get('data'))) and not QUOTED.search(s['action']):
                errors.append(f'{tag} step {j}: types something, but no value is given. Put the value into the step data')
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
        own = [c for c in checks if c['obligation'] == oid and c['id']]
        reason = o.get('not_covered_reason', '')
        whole = is_text(reason) and len(reason.strip()) >= 15
        skipped = o.get('skipped_checks') if isinstance(o.get('skipped_checks'), dict) else {}
        for c in own:
            if c['id'] not in covered and not whole and not is_text(skipped.get(c['id'])):
                errors.append(f'{c["id"]} «{c["text"]}»: no case covers it. Add a case, or cover it as a step of a case '
                              f'of this requirement; drop it only when the user said so ("reply --skip")')
        if own and whole and o.get('evidence_kind') == 'explicit' and not any(c['id'] in covered for c in own):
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
        moved = {new['id'] for _, new in changes_since(d, saved)['changed']}
        before = {c['id']: c for c in saved['cases']}
        for c in d['cases']:
            hit = sorted(obligations_of(c) & moved) if isinstance(c, dict) else []
            if hit and before.get(c.get('id')) == c:
                warnings.append(f'{c["id"]}: {", ".join(hit)} changed, but this case is as before. Read it against the '
                                f'new rule; leave it only if it still fits')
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
    rules = {o['id']: o['statement'] for o in saved.get('obligations', [])}
    o_max = max([int(i.split('-')[1]) for i in rules] + [0])
    for o in d['obligations']:
        if not isinstance(o, dict) or not OBL_ID.fullmatch(str(o.get('id'))) or not is_text(o.get('statement')):
            continue
        if o['id'] in rules and similar(o['statement'], rules[o['id']]) < 0.5:
            errors.append(f'{o["id"]} was «{rules[o["id"]]}» in the saved version, now «{o["statement"]}». A different '
                          f'rule gets a new ID (next free: OBL-{o_max + 1:03d}); delete the old one if it is gone')
        elif o['id'] not in rules and int(o['id'].split('-')[1]) <= o_max:
            errors.append(f'{o["id"]}: this number was already used; new obligations start at OBL-{o_max + 1:03d}')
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


def neighbour_lines(d, others):
    out = []
    statements = {o['id']: o['statement'] for o in d['obligations']}
    for n in d.get('neighbours') or []:
        other = others.get(n.get('feature')) or {}
        name = other.get('feature_title') or n.get('screen') or n.get('feature')
        if is_text(n.get('skip')):
            out.append(f'- {name}: не проверяем — {n["skip"]}'); continue
        out.append(f'- {name}: {n["risk"]}')
        titles = {c['id']: c['title'] for c in other.get('cases', [])}
        for cid in n.get('run') or []:
            out.append(f'  - прогнать: {titles.get(cid, cid)}{in_qase(other, cid)}')
        if n.get('obligation'):
            out.append(f'  - проверка здесь: {statements.get(n["obligation"], n["obligation"])}')
    return out


def in_qase(data, cid):
    qid = (data.get('_qase') or {}).get(cid)
    return f' (Qase {qid})' if qid else ''


def render(d, others=None):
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
    out += ['', '## Покрытие требований', '', '| № | Требование | Источник | Проверка | Кейсы | Состояние |',
            '|---|---|---|---|---|---|']
    by_check = {}
    for c in d['cases']:
        for chk in c['covers']:
            by_check.setdefault(chk, []).append(c)
    obligations = {o['id']: o for o in d['obligations']}
    for chk in list_checks(d)[0]:
        o = obligations[chk['obligation']]
        cs = by_check.get(chk['id'], [])
        if not cs:
            state = 'Не покрыто: ' + ((o.get('skipped_checks') or {}).get(chk['id']) or o.get('not_covered_reason', ''))
        elif any(c['status'] == 'Ready' for c in cs):
            state = 'Покрыто'
        else:
            state = 'Покрыто черновиком (Draft)'
        out.append(f'| {short_check(chk["id"])} | {esc(o["statement"])} | {esc(o["source"])} | {esc(chk["text"])} | '
                   f'{", ".join(c["id"] for c in cs) or "—"} | {esc(state)} |')
    differ = [(q, from_stand(q)) for q in d['questions'] if from_stand(q)]
    if differ:
        out += ['', '## Стенд отличается от материалов (возможные баги)', '']
        for q, seen in differ:
            rest = '; '.join(f'{v["source"]}: {v["says"]}' for v in q['versions'] if v is not seen)
            out.append(f'- {q["text"]} Стенд: {seen["says"]}. {rest}. '
                       + (f'**Решение:** {q["answer"]}' if is_text(q.get('answer')) else '*Вопрос открыт.*'))
    if d.get('neighbours'):
        out += ['', '## Что проверить рядом', ''] + neighbour_lines(d, others or {})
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


LEAD_ID = re.compile(r'^(LOCAL-\d+|OBL-\d+(?:\.\d+)?|Q-\d+)')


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
    to_fix = [i for i in ids if not CHECK_ID.fullmatch(i)]
    no_case = [i for i in ids if CHECK_ID.fullmatch(i)]
    if to_fix:
        print(f'FIX ONLY: {", ".join(to_fix)}. Edit these entries in place; do not rewrite the whole file.')
    if no_case:
        print(f'NO CASE YET: {", ".join(no_case)}. Add cases for them with "add".')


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
    others = load_others(args.workspace, d.get('feature')) if isinstance(d, dict) else {}
    errors, warnings = validate(d, saved, others=others)
    print_report(args.draft, errors, warnings)
    if errors:
        print(f'FAILED: {len(errors)} error(s). Fix them and run validate again.')
        return 1
    print(f'OK: {len(d["cases"])} cases valid.')
    return 0


def print_changes(d, saved):
    """For the user: which rules changed since the saved version and which cases they touch."""
    diff = changes_since(d, saved) if saved else {}
    if not any(diff.values()):
        return
    def touched(oid):
        hits = [f'{c["title"]}{in_qase(saved, c["id"])}' for c in saved['cases'] if oid in obligations_of(c)]
        return [f'  - кейс: {h}' for h in hits] or ['  - кейсов не было']
    print(f'**{d["feature_title"]}** — что изменилось с прошлого раза')
    for o in diff['added']:
        print(f'- новое: {o["statement"]}')
    for old, new in diff['changed']:
        same = old['statement'].strip() == new['statement'].strip()
        print(f'- изменено: {new["statement"]} (уточнены значения или условия)' if same
              else f'- изменено: было «{old["statement"]}», стало «{new["statement"]}»')
        print('\n'.join(touched(old['id'])))
    for o in diff['removed']:
        print(f'- убрано: {o["statement"]}')
        print('\n'.join(touched(o['id'])))
    print()


def materials_dir(workspace, slug):
    return Path(workspace) / 'qa-artifacts' / 'case-design' / '_work' / f'{slug}.materials'


def cmd_start(args):
    if not SLUG.fullmatch(args.slug):
        print(f'ERROR: "{args.slug}" is not a slug: lowercase latin, digits, "-"'); return 1
    work = Path(args.workspace) / 'qa-artifacts' / 'case-design' / '_work' / f'{args.slug}.json'
    saved = load_saved(args.workspace, args.slug)
    if work.exists():
        old = work.with_name(f'{args.slug}.old.json')
        os.replace(work, old)
        print(f'An earlier work file is kept as {old.as_posix()}.')
    if not saved or not saved.get('feature'):
        print(f'NEW FEATURE: write {work.as_posix()} yourself.')
        return cmd_prev(args)
    d = {k: v for k, v in saved.items() if not k.startswith('_') and k != 'neighbours'}
    atomic_write(work, json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print(f'UPDATE: the saved version is in {work.as_posix()}. Edit it there: change, add or delete only what the '
          f'materials or the answers change.')
    live = [o for o in d.get('obligations', []) if o.get('evidence_kind') == 'live']
    if live:
        print(f'SEEN ON THE STAND {d.get("stand", {}).get("url", "")} — look again if it is available:')
        for o in live:
            print(f'  {o["id"]} ({o.get("seen", {}).get("at", "")}): {o["statement"]}')
    return cmd_prev(args)


def cmd_stand(args):
    work = Path(args.workspace) / 'qa-artifacts' / 'case-design' / '_work'
    path, log = work / 'stand.json', work / 'stand-blocked.log'
    if args.mode == 'blocked':
        lines = log.read_text(encoding='utf-8').split('\n') if log.exists() else []
        seen = list(dict.fromkeys(x for x in lines if x.strip()))
        print('BLOCKED since the last "stand read" (what the page showed after them is not the product):\n  '
              + '\n  '.join(seen) if seen else 'Nothing was blocked.')
        return 0
    if args.mode in ('write', 'allow') and not is_text(args.text):
        print(f'ERROR: stand {args.mode} needs a text: '
              + ('what the user allowed' if args.mode == 'write' else 'the request, e.g. "POST /api/search"'))
        return 1
    old = load_json(path) if path.exists() else {}
    state = {'mode': 'read', 'allow': old.get('allow', [])}
    if args.mode == 'allow':
        if not re.fullmatch(r'(POST|PUT|PATCH|DELETE) /\S*', args.text.strip()):
            print('ERROR: must look like "POST /api/search"'); return 1
        state['allow'] = sorted(set(state['allow']) | {args.text.strip()})
    elif args.mode in ('login', 'write'):
        until = datetime.now(timezone.utc) + timedelta(minutes=STAND_MINUTES)
        state.update(mode=args.mode, until=int(until.timestamp() * 1000), why=args.text or 'вход пользователя')
    elif log.exists():
        log.unlink()
    atomic_write(path, json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    root = Path(args.workspace)
    configs = [root / '.cursor' / 'mcp.json', Path.home() / '.cursor' / 'mcp.json', root / '.mcp.json']
    if not any(c.exists() and 'stand_guard.ts' in c.read_text(encoding='utf-8', errors='replace') for c in configs):
        print('NO GUARD: stand_guard.ts is not in the MCP settings, nothing is blocked. Only open pages and read; '
              'tell the user (README-INSTALL.md, Browser).')
    print({'read': 'READ-ONLY: changing requests are blocked.',
           'allow': f'READ-ONLY, except: {", ".join(state["allow"])}.'}.get(
        args.mode, f'OPEN for {STAND_MINUTES} minutes ({state.get("why")}). Then run: stand read'))
    return 0


def cmd_materials(args):
    """Copies wait in _work until `save`, so an unfinished run does not lose the previous version."""
    if not SLUG.fullmatch(args.slug):
        print(f'ERROR: "{args.slug}" is not a slug'); return 1
    missing = [f for f in args.files if not Path(f).is_file()]
    if missing:
        print(f'ERROR: no such file: {", ".join(missing)}'); return 1
    if len({Path(f).name.lower() for f in args.files}) != len(args.files):
        print('ERROR: two files have the same name; rename one'); return 1
    kept, waiting = feature_dir(args.workspace, args.slug) / 'materials', materials_dir(args.workspace, args.slug)
    waiting.mkdir(parents=True, exist_ok=True)
    for f in map(Path, args.files):
        old, data = kept / f.name, f.read_bytes()
        (waiting / f.name).write_bytes(data)
        if not old.exists():
            names_kept = ', '.join(sorted(p.name for p in kept.iterdir())) if kept.exists() else ''
            print(f'NEW {f.name}: nothing to compare with.' + (f' Kept from before: {names_kept}.' if names_kept else ''))
            continue
        before = old.read_bytes()
        try:
            a, b = (x.decode('utf-8-sig').splitlines() for x in (before, data))
        except UnicodeDecodeError:
            print(f'{"SAME" if before == data else "CHANGED"} {f.name}'
                  f'{"" if before == data else " (not a text file): compare it with " + old.as_posix()}')
            continue
        lines = [x for x in unified_diff(a, b, n=1, lineterm='')][2:]
        print(f'SAME {f.name}' if not lines else f'CHANGED {f.name} (- before, + now):')
        for x in lines[:300]:
            print(f'  {x}')
        if len(lines) > 300:
            print(f'  … {len(lines) - 300} more lines: read the file')
    return 0


def cmd_plan(args):
    d = load_json(args.draft)
    slug = d.get('feature') if isinstance(d, dict) else None
    saved = load_saved(args.workspace, slug) if isinstance(slug, str) else None
    others = load_others(args.workspace, slug)
    errors, warnings = validate(d, saved, plan_only=True, others=others)
    print_report(args.draft, errors, warnings)
    if errors:
        print(f'NO PLAN: {len(errors)} error(s). Fix them and run plan again.')
        return 1
    checks = list_checks(d, allocate=True)[0]
    before = set(d['approved']['checks']) if isinstance(d.get('approved'), dict) else set()
    d['checks'] = [{'id': c['id'], 'text': c['text']} for c in checks]
    fresh = [c for c in checks if c['id'] not in before]
    waiting = [q for q in d['questions'] if not is_text(q.get('answer')) and not is_text(q.get('asked'))]
    for q in d['questions']:
        q.pop('shown', None)
    for q in waiting[:MAX_QUESTIONS]:
        q['shown'] = True
    atomic_write(Path(args.draft), json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print(f'SHOW TO THE USER (everything between the lines, then STOP and wait):\n{"-" * 60}')
    print_changes(d, saved)
    print(f'**{d["feature_title"]}** — {"новые проверки" if before else "проверки"}: {len(fresh)}')
    mark = {'inferred': ' (догадка)', 'live': ' (видел на стенде)'}
    for o in d['obligations']:
        own = [c for c in fresh if c['obligation'] == o['id']]
        if not own:
            continue
        single = len(own) == 1 and own[0]['text'] == o['statement'].strip()
        lead = f'{short_check(own[0]["id"])} ' if single else ''
        ask = lambda ids: f' (вопрос {", ".join(f"Q{qnum(q)}" for q in ids)})' if ids else ''
        print(f'- {lead}{o["statement"]}{mark.get(o["evidence_kind"], "")}{ask(own[0]["questions"]) if single else ""}')
        if not single:
            for c in own:
                print(f'  - {short_check(c["id"])} {c["text"]}{ask(c["questions"])}')
        if is_text(o.get('setup')):
            print(f'  - подготовка: {o["setup"].strip()}')
    if d.get('neighbours'):
        print('\nРядом может сломаться:')
        print('\n'.join(neighbour_lines(d, others)))
    if waiting:
        print('\nВопросы:')
        for q in waiting[:MAX_QUESTIONS]:
            guess = f' — предполагаю: {q["guess"].strip()}' if is_text(q.get('guess')) else ''
            print(f'- Q{qnum(q["id"])}. {q["text"]}{guess}')
            for v in q.get('versions') or []:
                print(f'  - {v["source"]}: {v["says"]}')
    print('\nОтветьте, например: «ок, убрать 1.2, добавить проверку …, Q1 да, Q2 нет — …, Q3 не знаю».')
    print('-' * 60)
    if len(waiting) > MAX_QUESTIONS:
        print(f'{len(waiting) - MAX_QUESTIONS} more question(s) are not shown now: run plan again after "reply".')
    print('Check IDs for "covers": ' + ', '.join(c['id'] for c in checks))
    return 0


YES = re.compile(r'(да|ок|верно|yes|ok|\+)[.!]?', re.I)
UNKNOWN = re.compile(r'(не знаю|\?|)[.!]?', re.I)


def cmd_reply(args):
    d = load_json(args.draft)
    checks, problems = list_checks(d)
    if problems or any(c['id'] is None for c in checks) or not checks:
        print('ERROR: run plan first and show its list to the user.'); return 1
    today = datetime.now().date().isoformat()
    questions = {q['id']: q for q in d['questions']}
    obligations = {o['id']: o for o in d['obligations']}
    by_short = {short_check(c['id']): c for c in checks}
    errors, changed = [], set()
    for pair in args.answers:
        key, sep, text = pair.partition('=')
        m = re.fullmatch(r'[Qq]-?0*(\d+)', key.strip())
        q = questions.get(f'Q-{int(m.group(1)):03d}') if m else None
        text = text.strip()
        if not sep or q is None:
            errors.append(f'"{pair}": must look like Q1=да, with a question of this draft'); continue
        if UNKNOWN.fullmatch(text):
            q['asked'] = today; continue
        if YES.fullmatch(text):
            if not is_text(q.get('guess')):
                errors.append(f'{q["id"]}: "да" to a question without "guess"; write the answer in words'); continue
            text = q['guess'].strip()
        else:
            changed.add(q['id'])
        if re.fullmatch(r'(нет|no|-)[.!]?', text, re.I):
            text = f'Нет. Предположение неверно: {q.get("guess", "").strip()}' if is_text(q.get('guess')) else 'Нет'
        q.update(answer=text, answered_by=f'{args.by}, {today}', asked=q.get('asked') or today)
    for item in args.skip:
        key, _, reason = item.partition('=')
        c = by_short.get(key.strip()) or next((c for c in checks if c['id'] == key.strip()), None)
        if c is None or not is_text(reason):
            errors.append(f'--skip "{item}": must look like 1.2="причина", with a check of the plan'); continue
        obligations[c['obligation']].setdefault('skipped_checks', {})[c['id']] = reason.strip()
    if errors:
        for e in errors:
            print(f'ERROR {e}')
        print('NOTHING WRITTEN.')
        return 1
    for q in d['questions']:
        shown = q.pop('shown', False)
        if not is_text(q.get('answer')) and not is_text(q.get('asked')):
            if args.no_questions:
                q['asked'] = 'пропущено по просьбе QA'
            elif shown:
                q['asked'] = today
    d['approved'] = {'at': today, 'by': args.by, 'checks': [c['id'] for c in checks]}
    atomic_write(Path(args.draft), json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    left = [q['id'] for q in d['questions'] if not is_text(q.get('answer'))]
    print(f'WRITTEN: plan approved ({len(checks)} checks). Open questions (their cases are Draft): '
          f'{", ".join(left) or "none"}.')
    for o in d['obligations']:
        waits = {r.get('question') for r in o.get('rules') or [] if isinstance(r, dict)}
        hit = sorted((waits | {o.get('question'), o.get('setup_question')}) & changed)
        if hit:
            print(f'UPDATE {o["id"]}: the answer to {", ".join(hit)} is not the guess. Correct the obligation by the '
                  f'answer (statement, limits, "then" in "rules", "setup"), then run plan again.')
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
    all_errors, all_warnings = validate(combined, saved, others=load_others(args.workspace, d.get('feature')))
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
    left = [m.group(0) for m in (re.match(r'OBL-\d+\.\d+(?= «)', e) for e in all_errors) if m]
    nums = [num(c.get('id')) for c in combined['cases']] + ([num(i) for i in saved_titles(saved)] if saved else [])
    next_id = fmt_id(max(nums + [0]) + 1)
    print(f'ADDED {len(part)} cases to {args.draft}: now {len(combined["cases"])}. Next free ID {next_id}. '
          f'Checks without a case: {", ".join(left) or "none"}.')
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
        others = load_others(args.workspace, slug)
        errors, warnings = validate(d, saved, others=others)
        print_report(path, errors, warnings)
        if errors:
            failed = True
        else:
            prepared.append((slug, d, saved, others))
    if failed:
        print('NOTHING SAVED. Fix the errors and run save again.')
        return 1
    ws = Path(args.workspace)
    stamp = datetime.now(timezone.utc)
    features = []
    for slug, d, saved, others in prepared:
        folder = feature_dir(ws, slug)
        current = folder / 'cases.json'
        if current.exists():
            shutil.copyfile(current, folder / 'cases.prev.json')
        d['retired'] = retired_list(d, saved)
        d['retired_questions'] = retired_questions(d, saved)
        d['saved_at'] = stamp.isoformat()
        atomic_write(current, json.dumps(d, ensure_ascii=False, indent=2) + '\n')
        atomic_write(folder / 'cases.md', render(d, others))
        kept = materials_dir(ws, slug)
        if kept.exists():
            shutil.copytree(kept, folder / 'materials', dirs_exist_ok=True)
            shutil.rmtree(kept)
        ready = sum(c['status'] == 'Ready' for c in d['cases'])
        features.append({
            'feature': slug,
            'cases_json': current.relative_to(ws).as_posix(),
            'cases_md': (folder / 'cases.md').relative_to(ws).as_posix(),
            'case_count': len(d['cases']), 'ready': ready, 'draft': len(d['cases']) - ready,
            'open_questions': sum(not is_text(q.get('answer')) for q in d['questions']),
            'retired': len(d['retired']),
        })
    for line in similar_questions(ws, [slug for slug, *_ in prepared]):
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
    a = sub.add_parser('start'); a.add_argument('slug'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('stand'); a.add_argument('mode', choices=['read', 'login', 'write', 'allow', 'blocked'])
    a.add_argument('text', nargs='?', default=''); a.add_argument('--workspace', default='.')
    a = sub.add_parser('materials'); a.add_argument('slug'); a.add_argument('files', nargs='+')
    a.add_argument('--workspace', default='.')
    a = sub.add_parser('plan'); a.add_argument('draft'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('reply'); a.add_argument('draft'); a.add_argument('answers', nargs='*')
    a.add_argument('--skip', action='append', default=[]); a.add_argument('--by', default='QA при генерации')
    a.add_argument('--no-questions', action='store_true')
    a = sub.add_parser('validate'); a.add_argument('draft'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('add'); a.add_argument('draft'); a.add_argument('part'); a.add_argument('--workspace', default='.')
    a = sub.add_parser('save'); a.add_argument('items', nargs='+'); a.add_argument('--workspace', default='.')
    args = p.parse_args()
    return {'prev': cmd_prev, 'start': cmd_start, 'materials': cmd_materials, 'stand': cmd_stand, 'plan': cmd_plan, 'reply': cmd_reply,
            'validate': cmd_validate, 'add': cmd_add, 'save': cmd_save}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
