"""Tests of the qa-case-design and qa-case-publisher scripts: python -m unittest discover tests"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / '.cursor' / 'skills'
sys.path.insert(0, str(SKILLS / 'qa-case-design' / 'scripts'))
sys.dont_write_bytecode = True
import qa_cases as qa  # noqa: E402

PUBLISH = SKILLS / 'qa-case-publisher' / 'scripts' / 'qase_publish.py'


def obligation(**extra):
    return dict({'id': 'OBL-001', 'statement': 'Пароль от 8 знаков', 'source': 'Подсказка на скриншоте',
                 'evidence_kind': 'explicit', 'technique': 'single'}, **extra)


def case(n=1, covers=('OBL-001.1',), data='', **extra):
    return dict({'id': f'LOCAL-{n:03d}', 'title': f'[Регистрация] Проверка {n}', 'status': 'Ready', 'priority': 'High',
                 'type': 'Functional', 'defect': f'Дефект {n}', 'covers': list(covers), 'questions': [],
                 'preconditions': 'Открыт экран регистрации.', 'data': '',
                 'steps': [{'action': f'Нажать кнопку {"А" * n}.', 'data': data,
                            'expected': 'Открывается экран «Готово».'}]}, **extra)


def draft(obligations, cases=(), questions=(), approve=True):
    d = {'schema': 2, 'feature': 'registration', 'feature_title': 'Регистрация', 'sources': ['Скриншот'],
         'obligations': obligations, 'questions': list(questions), 'cases': []}
    checks = qa.list_checks(d, allocate=True)[0]
    d['checks'] = [{'id': c['id'], 'text': c['text']} for c in checks]
    if approve:
        d['approved'] = {'at': '2026-12-30', 'by': 'QA', 'checks': [c['id'] for c in checks]}
    d['cases'] = list(cases)
    return d


def texts(o):
    checks, errors = qa.needed_checks(o)
    return [c['text'] for c in checks], errors


class Techniques(unittest.TestCase):
    def test_boundary_min_and_max(self):
        got, errors = texts(obligation(technique='boundary', min=1, max=99))
        self.assertEqual(errors, [])
        self.assertEqual([t.split()[0] for t in got], ['0', '1', '99', '100'])

    def test_boundary_fraction_and_date(self):
        got, _ = texts(obligation(technique='boundary', max=5, step=0.1, unit='МБ'))
        self.assertEqual([t.split(' —')[0] for t in got], ['5 МБ', '5.1 МБ'])
        got, _ = texts(obligation(technique='boundary', max='2026-12-31', time=True))
        self.assertEqual(len(got), 3)
        self.assertTrue(got[1].startswith('2027-01-01'))

    def test_boundary_refuses_bad_limits(self):
        for bad in ({}, {'min': 'восемь'}, {'min': 9, 'max': 1}, {'min': 1, 'max': '2026-12-31'}, {'min': 1, 'step': 0}):
            self.assertTrue(texts(obligation(technique='boundary', **bad))[1], bad)

    def table(self, rules):
        return obligation(technique='table', rules=rules, conditions={
            'Роль': ['гость', 'админ'], 'Действие': ['открыть', 'удалить']})

    def test_table_complete(self):
        got, errors = texts(self.table([{'when': {'Действие': 'открыть'}, 'then': 'открыто'},
                                        {'when': {'Роль': 'админ', 'Действие': 'удалить'}, 'then': 'удалено'},
                                        {'when': {'Роль': 'гость', 'Действие': 'удалить'}, 'then': 'отказ'}]))
        self.assertEqual((len(got), errors), (3, []))

    def test_table_names_the_missing_combination(self):
        errors = texts(self.table([{'when': {'Действие': 'открыть'}, 'then': 'открыто'},
                                   {'when': {'Роль': 'админ'}, 'then': 'открыто'}]))[1]
        self.assertIn('Роль: гость, Действие: удалить', errors[0])

    def test_table_names_contradicting_rules(self):
        errors = texts(self.table([{'when': {}, 'then': 'открыто'}, {'when': {'Роль': 'гость'}, 'then': 'отказ'}]))[1]
        self.assertIn('different outcomes', errors[0])

    def test_check_id_never_moves_to_another_check(self):
        d = draft([obligation(technique='variants', items=['а', 'б'])])
        d['obligations'][0]['items'] = ['б', 'в']
        self.assertEqual([c['id'] for c in qa.list_checks(d, allocate=True)[0]], ['OBL-001.2', 'OBL-001.3'])

    def test_number_of_a_dropped_check_is_not_given_again(self):
        d = draft([obligation(technique='variants', items=['а', 'б', 'в'])])
        d['obligations'][0].update(items=['а', 'б'], skipped_checks={'OBL-001.3': 'QA убрал'})
        d['checks'] = d['checks'][:2]
        d['obligations'][0]['items'].append('г')
        self.assertEqual(qa.list_checks(d, allocate=True)[0][2]['id'], 'OBL-001.4')

    def test_example_of_schema_md(self):
        text = (SKILLS / 'qa-case-design/references/schema.md').read_text(encoding='utf-8')
        example = json.loads(re.search(r'```json\n(\{.*?\n\})\n```', text, re.S).group(1))
        example['checks'] = [{'id': c['id'], 'text': c['text']} for c in qa.list_checks(example, allocate=True)[0]]
        example['approved'] = {'checks': [c['id'] for c in example['checks']]}
        example['questions'][0]['asked'] = '2026-12-30'
        errors = qa.validate(example)[0]
        self.assertEqual([e.split(' ')[0] for e in errors], ['OBL-001.2'], 'the example leaves only this check out')


class Validate(unittest.TestCase):
    def errors(self, d):
        return '\n'.join(qa.validate(d)[0])

    def test_good_draft(self):
        self.assertEqual(self.errors(draft([obligation()], [case()])), '')

    def test_check_without_a_case(self):
        d = draft([obligation(technique='boundary', min=8)], [case(covers=['OBL-001.1'], data='7')])
        self.assertIn('OBL-001.2', self.errors(d))
        d['obligations'][0]['skipped_checks'] = {'OBL-001.2': 'QA убрал'}
        self.assertEqual(self.errors(d), '')

    def test_boundary_value_must_be_in_the_case(self):
        d = draft([obligation(technique='boundary', min=8)],
                  [case(1, ['OBL-001.1'], 'Abcd123 (7 знаков)'), case(2, ['OBL-001.2'], 'Abcd12345')])
        self.assertIn('LOCAL-002: covers OBL-001.2', self.errors(d))
        self.assertNotIn('LOCAL-001', self.errors(d))

    def test_values_as_people_write_them(self):
        self.assertTrue(qa.has_value('Файл 5,1 МБ', qa.parse_limit(5.1)))
        self.assertTrue(qa.has_value('Цена 120 000 ₽', qa.parse_limit(120000)))
        self.assertTrue(qa.has_value('Срок 31.12.2026', qa.parse_limit('2026-12-31')))
        self.assertFalse(qa.has_value('Введено 78', qa.parse_limit(8)))

    def test_miscounted_length(self):
        self.assertIn('has 7 characters, not 8', self.errors(draft([obligation()], [case(data='Abcd123 (8 знаков)')])))

    def test_ready_on_a_guess(self):
        q = {'id': 'Q-001', 'text': 'Иконка переключает показ?', 'asked': '2026-12-30'}
        guess = [obligation(evidence_kind='inferred')]
        self.assertIn('stands on a guess', self.errors(draft(guess, [case()])))
        answered = dict(q, answer='да', answered_by='QA, 2026-12-30')
        self.assertEqual(self.errors(draft(guess, [case(questions=['Q-001'])], [answered])), '')
        self.assertEqual(self.errors(draft(guess, [case(questions=['Q-001'], status='Draft')], [q])), '')

    def test_message_text_from_a_guess_is_not_a_source(self):
        c = case(questions=['Q-001'])
        c['steps'][0]['expected'] = 'Показано сообщение «Пароль виден».'
        q = {'id': 'Q-001', 'text': 'Работает?', 'asked': '2026-12-30', 'answer': 'да', 'answered_by': 'QA'}
        for kind, refused in (('inferred', True), ('explicit', False)):
            o = obligation(statement='Показано «Пароль виден»', evidence_kind=kind)
            self.assertEqual('not in the materials' in self.errors(draft([o], [c], [q])), refused)

    def test_outcome_that_waits_for_an_answer(self):
        o = obligation(technique='table', conditions={'Роль': ['гость']},
                       rules=[{'when': {}, 'then': 'отказ', 'question': 'Q-001'}])
        q = {'id': 'Q-001', 'text': 'Что видит гость?', 'asked': '2026-12-30'}
        self.assertIn('depends on Q-001', self.errors(draft([o], [case()], [q])))
        self.assertEqual(self.errors(draft([o], [case(status='Draft', questions=['Q-001'])], [q])), '')

    CLASH = {'id': 'Q-001', 'text': 'Сколько знаков?', 'guess': '8', 'asked': '2026-12-30', 'versions': [
        {'source': 'История', 'says': 'от 8'}, {'source': 'Скриншот', 'says': 'от 6'}]}

    def test_sources_disagree(self):
        self.assertIn('no obligation waits', self.errors(draft([obligation()], [case()], [self.CLASH])))
        waits = [obligation(question='Q-001')]
        self.assertIn('depends on Q-001', self.errors(draft(waits, [case()], [self.CLASH])))
        self.assertEqual(self.errors(draft(waits, [case(questions=['Q-001'], status='Draft')], [self.CLASH])), '')
        one = dict(self.CLASH, versions=self.CLASH['versions'][:1])
        self.assertIn('at least 2', self.errors(draft(waits, [case(questions=['Q-001'], status='Draft')], [one])))

    def test_doubtful_obligations(self):
        a = obligation(statement='Пароль не короче 8 знаков')
        b = obligation(id='OBL-002', statement='Пароль не короче 6 знаков', source='История')
        self.assertIn('sources disagree', ' '.join(qa.doubtful_obligations([a, b])))
        self.assertEqual(qa.doubtful_obligations([a, dict(b, source=a['source'])]), [])
        self.assertIn('two rules', qa.doubtful_obligations([obligation(statement='Письмо уходит; счётчик растёт')])[0])

    def test_time_needs_setup_and_data(self):
        self.assertIn('needs "setup"', self.errors(draft([obligation(time=True)], [case()])))
        d = draft([obligation(time=True, setup='Заявка со вчерашним сроком')],
                  [case(), case(2, ['OBL-001.2'])])
        self.assertIn('LOCAL-002: OBL-001.2 needs a prepared state', self.errors(d))
        self.assertNotIn('LOCAL-001', self.errors(d))
        d['cases'][1]['data'] = 'Требуется подготовить: заявка R-17 со вчерашним сроком.'
        self.assertEqual(self.errors(d), '')

    def test_vague_data(self):
        for bad in ('валидная почта', 'Неверный пароль', 'любое значение', 'тестовые данные'):
            self.assertIn('is not a value', self.errors(draft([obligation()], [case(data=bad)])), bad)
        for good in ('Неверный пароль: Abc', 'Неверный пароль Abc', 'Фильтр «Любой»', 'user@example.com'):
            self.assertEqual(self.errors(draft([obligation()], [case(data=good)])), '', good)

    def test_typing_without_a_value(self):
        c = case()
        c['steps'].insert(0, {'action': 'Ввести почту.', 'expected': 'Почта видна в поле.'})
        self.assertIn('no value is given', self.errors(draft([obligation()], [c])))

    def test_condition_the_case_does_not_name(self):
        o = obligation(technique='table', conditions={'Роль': ['гость']}, rules=[{'when': {'Роль': 'гость'}, 'then': 'отказ'}])
        warnings = lambda c: ' '.join(qa.validate(draft([o], [c]))[1])
        self.assertIn('does not name: гость', warnings(case()))
        self.assertNotIn('does not name', warnings(case(preconditions='Страница открыта гостем.')))

    STAND = {'url': 'https://example.test', 'role': 'гость'}
    SEEN = {'did': 'Нажал', 'shows': 'Экран', 'at': '2026-12-30'}

    def live(self, stand=STAND, cases=None, questions=(), **extra):
        o = obligation(**dict({'evidence_kind': 'live', 'seen': self.SEEN}, **extra))
        return self.errors(dict(draft([o], cases or [case()], questions), stand=stand))

    def test_live_fact_can_be_ready(self):
        self.assertEqual(self.live(), '')

    def test_live_needs_stand_and_seen(self):
        self.assertIn('needs the top-level "stand"', self.live(stand=None))
        self.assertIn('needs "seen"', self.live(seen={'did': 'Нажал'}))
        self.assertIn('needs "seen"', self.live(seen=dict(self.SEEN, at='вчера')))

    def test_live_is_not_a_rule(self):
        self.assertIn('one example', self.live(technique='boundary', min=8))
        self.assertIn('not a default', self.live(statement='По умолчанию выбран город'))

    def test_no_secrets_of_the_stand(self):
        self.assertIn('no logins', self.live(stand=dict(self.STAND, password='x')))
        for url in ('https://u:p@example.test', 'https://example.test/?token=abc'):
            self.assertIn('holds a secret', self.live(stand=dict(self.STAND, url=url)))

    def test_stand_differs_from_materials(self):
        q = {'id': 'Q-001', 'text': 'Сколько знаков?', 'guess': '8', 'asked': '2026-12-30', 'versions': [
            {'source': 'История', 'says': 'от 8'}, {'source': 'Стенд', 'says': 'принимает 6'}]}
        waits = [case(questions=['Q-001'], status='Draft')]
        self.assertIn('stays by the materials', self.live(question='Q-001', cases=waits, questions=[q]))
        d = draft([obligation(question='Q-001')], waits, [q])
        self.assertEqual(self.errors(d), '')
        self.assertIn('возможные баги)\n\n- Сколько знаков? Стенд: принимает 6. История: от 8. *Вопрос открыт.*', qa.render(d))

    def test_plan_must_be_approved(self):
        self.assertIn('not approved', self.errors(draft([obligation()], [case()], approve=False)))


class Script(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.file = self.dir / 'd.json'

    def run_script(self, *args, script=Path(qa.__file__)):
        r = subprocess.run([sys.executable, '-B', str(script), *map(str, args), '--workspace', str(self.dir)]
                           if args[0] != 'reply' else [sys.executable, '-B', str(script), *map(str, args)],
                           capture_output=True, encoding='utf-8')
        return r.returncode, r.stdout + r.stderr

    def write(self, d, path=None):
        (path or self.file).write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')

    def read(self):
        return json.loads(self.file.read_text(encoding='utf-8'))


class Commands(Script):
    def test_whole_path_to_publish_plan(self):
        d = draft([obligation(technique='boundary', min=8, unit='знаков'),
                   obligation(id='OBL-002', statement='Иконка глаза показывает пароль', evidence_kind='inferred')],
                  questions=[{'id': 'Q-001', 'text': 'Иконка показывает пароль?', 'guess': 'да, показывает'},
                             {'id': 'Q-002', 'text': 'Что после входа?', 'guess': 'кабинет', 'general': True}],
                  approve=False)
        del d['checks']
        self.write(d)
        part = self.dir / 'part.json'
        cases = [case(1, ['OBL-001.1'], 'Abcd123 (7 знаков)'), case(2, ['OBL-001.2'], 'Abcd1234 (8 знаков)')]
        self.write(cases, part)
        self.assertEqual(self.run_script('add', self.file, part)[0], 1, 'no cases before the plan')

        code, out = self.run_script('plan', self.file)
        self.assertEqual(code, 0, out)
        for line in ('1.1 7 знаков', '1.2 8 знаков', '2.1 Иконка', '(догадка)', 'Q1. Иконка'):
            self.assertIn(line, out)

        code, out = self.run_script('reply', self.file, 'Q1=да', 'Q2=?', '--skip', '1.2=не нужно')
        self.assertEqual(code, 0, out)
        d = self.read()
        self.assertEqual(d['questions'][0]['answer'], 'да, показывает')
        self.assertNotIn('answer', d['questions'][1])
        self.assertTrue(d['questions'][1]['asked'])
        self.assertEqual(d['obligations'][0]['skipped_checks'], {'OBL-001.2': 'не нужно'})

        code, out = self.run_script('add', self.file, part)
        self.assertEqual(code, 0, out)
        self.assertIn('Checks without a case: OBL-002.1', out)
        self.write([case(3, ['OBL-002.1'], questions=['Q-001'])], part)
        self.assertIn('without a case: none', self.run_script('add', self.file, part)[1])

        code, out = self.run_script('save', f'registration={self.file}')
        self.assertEqual(code, 0, out)
        table = (self.dir / 'qa-artifacts/case-design/registration/cases.md').read_text(encoding='utf-8')
        self.assertIn('| 1.1 | Пароль от 8 знаков |', table)

        code, out = self.run_script('plan', '--project', 'T', '--suite', '1', script=PUBLISH)
        self.assertEqual(code, 0, out)
        batch = (self.dir / 'qa-artifacts/case-design/registration/publish/batch-01.json').read_text(encoding='utf-8')
        self.assertIsNone(re.search(r'OBL-|LOCAL-|Q-0|covers', batch))

    def test_answer_that_changes_a_rule(self):
        self.write(draft([obligation(technique='table', conditions={'Роль': ['гость']},
                                     rules=[{'when': {}, 'then': 'отказ', 'question': 'Q-001'}])],
                         questions=[{'id': 'Q-001', 'text': 'Что видит гость?', 'guess': 'отказ'}]))
        self.assertIn('UPDATE OBL-001', self.run_script('reply', self.file, 'Q1=страницу входа')[1])
        self.write(dict(self.read(), questions=[{'id': 'Q-001', 'text': 'Что видит гость?', 'guess': 'отказ'}]))
        self.assertNotIn('UPDATE', self.run_script('reply', self.file, 'Q1=да')[1])

    def test_stand_modes(self):
        state = self.dir / 'qa-artifacts/case-design/_work/stand.json'
        load = lambda: json.loads(state.read_text(encoding='utf-8'))
        self.assertIn('READ-ONLY', self.run_script('stand', 'read')[1])
        self.assertEqual(self.run_script('stand', 'write')[0], 1)
        self.assertEqual(load()['mode'], 'read')
        self.run_script('stand', 'write', 'создать одну заявку')
        self.assertGreater(load()['until'], 0)
        self.assertEqual(self.run_script('stand', 'allow', 'всё')[0], 1)
        self.run_script('stand', 'allow', 'POST /api/search')
        self.assertEqual(load(), {'mode': 'read', 'allow': ['POST /api/search']})
        state.with_name('stand-blocked.log').write_text('POST /a\nPOST /a\n', encoding='utf-8')
        self.assertEqual(self.run_script('stand', 'blocked')[1].count('POST /a'), 1)
        self.run_script('stand', 'read')
        self.assertIn('Nothing', self.run_script('stand', 'blocked')[1])

    def test_bad_reply_writes_nothing(self):
        self.write(draft([obligation()], approve=False))
        before = self.file.read_bytes()
        self.assertEqual(self.run_script('reply', self.file, 'Q9=да', '--skip', '7.7=нет')[0], 1)
        self.assertEqual(self.file.read_bytes(), before)

    def test_old_file_is_told_what_to_add(self):
        d = draft([obligation()], approve=False)
        del d['obligations'][0]['technique']
        self.write(d)
        code, out = self.run_script('plan', self.file)
        self.assertEqual(code, 1)
        self.assertIn('"technique" must be one of', out)


class Update(Script):
    """The story changed after the cases were saved and published."""
    BASE = 'qa-artifacts/case-design/'

    def setUp(self):
        super().setUp()
        self.work = self.dir / self.BASE / '_work'
        self.work.mkdir(parents=True)
        self.file = self.work / 'registration.json'
        other = draft([obligation(statement='Показывает почту')], [case()])
        other.update(feature='profile', feature_title='Профиль')
        self.save(other)
        self.story = self.dir / 'story.md'
        self.story.write_text('Пароль от 8 знаков.\nИмя обязательно.\n', encoding='utf-8')
        self.assertIn('NEW FEATURE', self.run_script('start', 'registration')[1])
        self.assertIn('NEW story.md', self.run_script('materials', 'registration', self.story)[1])
        d = draft([obligation(technique='boundary', min=8), obligation(id='OBL-002', statement='Имя обязательно')],
                  [case(1, ['OBL-001.1'], '7'), case(2, ['OBL-001.2'], '8'), case(3, ['OBL-002.1'])])
        self.save(d)
        (self.dir / self.BASE / 'registration/published.json').write_text(json.dumps(
            {'project': 'T', 'suite_id': 1, 'cases': {'LOCAL-001': {'qase_id': 68, 'title': '[Регистрация] Проверка 1'}}},
            ensure_ascii=False), encoding='utf-8')

    def save(self, d):
        path = self.work / f'{d["feature"]}.json'
        self.write(d, path)
        code, out = self.run_script('save', f'{d["feature"]}={path}')
        self.assertEqual(code, 0, out)

    def test_materials_show_changed_lines_until_saved(self):
        self.story.write_text('Пароль от 10 знаков.\nИмя обязательно.\n', encoding='utf-8')
        for _ in range(2):
            out = self.run_script('materials', 'registration', self.story)[1]
            self.assertIn('-Пароль от 8 знаков.', out)
            self.assertIn('+Пароль от 10 знаков.', out)
        self.save(json.loads((self.dir / self.BASE / 'registration/cases.json').read_text(encoding='utf-8')))
        self.assertIn('SAME story.md', self.run_script('materials', 'registration', self.story)[1])

    def test_changed_rule_names_its_cases(self):
        out = self.run_script('start', 'registration')[1]
        self.assertIn('UPDATE', out)
        self.assertIn('registration.old.json', out)
        d = self.read()
        d['obligations'][0].update(statement='Пароль от 10 знаков', min=10)
        del d['obligations'][1]
        self.write(d)
        code, out = self.run_script('plan', self.file)
        self.assertEqual(code, 0, out)
        self.assertIn('было «Пароль от 8 знаков», стало «Пароль от 10 знаков»', out)
        self.assertIn('[Регистрация] Проверка 1 (Qase 68)', out)
        self.assertIn('убрано: Имя обязательно', out)
        self.assertIn('новые проверки: 2', out)
        out = self.run_script('validate', self.file)[1]
        for text in ('LOCAL-001: unknown check OBL-001.1', 'LOCAL-003: unknown check OBL-002.1', 'case is as before'):
            self.assertIn(text, out)

    def test_nothing_changed(self):
        self.run_script('start', 'registration')
        out = self.run_script('plan', self.file)[1]
        self.assertNotIn('что изменилось', out)
        self.assertIn('новые проверки: 0', out)

    def test_obligation_id_is_not_reused_for_another_rule(self):
        self.run_script('start', 'registration')
        d = self.read()
        d['obligations'][1]['statement'] = 'Письмо приходит за минуту'
        self.write(d)
        self.assertIn('A different rule gets a new ID', self.run_script('plan', self.file)[1])

    def test_related_feature_needs_an_answer(self):
        self.run_script('start', 'registration')
        d = self.read()
        d['obligations'].append(obligation(id='OBL-003', statement='Имя видно в профиле'))
        self.write(d)
        code, out = self.run_script('plan', self.file)
        self.assertEqual(code, 1)
        self.assertIn('what can this change break in profile', out)
        d['neighbours'] = [{'feature': 'profile', 'risk': 'пустое имя', 'run': ['LOCAL-009']}]
        self.write(d)
        self.assertIn('no such saved cases: LOCAL-009', self.run_script('plan', self.file)[1])
        d['neighbours'][0]['run'] = ['LOCAL-001']
        d['neighbours'].append({'screen': 'Письмо', 'risk': 'нет имени', 'obligation': 'OBL-003'})
        self.write(d)
        code, out = self.run_script('plan', self.file)
        self.assertEqual(code, 0, out)
        self.assertIn('- Профиль: пустое имя', out)
        self.assertIn('проверка здесь: Имя видно в профиле', out)
        d['neighbours'] = [{'feature': 'profile', 'skip': 'имя там не показываем'}]
        self.write(d)
        self.assertIn('не проверяем — имя там не показываем', self.run_script('plan', self.file)[1])

    def test_no_question_about_unrelated_or_unchanged(self):
        self.run_script('start', 'registration')
        self.assertNotIn('neighbours', self.run_script('plan', self.file)[1])


if __name__ == '__main__':
    unittest.main()
