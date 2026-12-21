"""Standard-library validation and rendering for QA case suites."""
import json, re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from obligation_audit import check as check_obligations

BAD = re.compile(r'ожидаемый результат будет закрепл[её]н|требует подтверждения|to be determined|tbd|todo|неизвестно|по согласованному правилу', re.I)
ALLOWED = {'status': {'Ready','Draft'}, 'tms': {'Keep','Review'}, 'automation': {'Automate','Manual','Conditional'}, 'priority': {'High','Medium','Low'}}

def load(path):
    obj=json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(obj,dict) or not isinstance(obj.get('cases'),list):
        raise ValueError('Expected JSON object with cases array')
    return obj

def validate(data):
    errors=[]; warnings=[]; ids=set()
    for n,c in enumerate(data['cases'],1):
        if not isinstance(c,dict): errors.append(f'case {n}: must be object'); continue
        tag=f'case {n} ({c.get("id", "no id")})'
        ident=c.get('id','')
        if not re.fullmatch(r'LOCAL-\d{3,}',ident): errors.append(f'{tag}: invalid ID')
        if ident in ids: errors.append(f'{tag}: duplicate ID')
        ids.add(ident)
        for field in ('title','goal','preconditions','data','reason','type'):
            if not isinstance(c.get(field),str) or not c[field].strip(): errors.append(f'{tag}: missing {field}')
        for field,options in ALLOWED.items():
            if c.get(field) not in options: errors.append(f'{tag}: invalid {field}')
        steps=c.get('steps')
        if not isinstance(steps,list) or not steps: errors.append(f'{tag}: missing steps'); continue
        unknown=False
        for i,step in enumerate(steps,1):
            if not isinstance(step,dict) or not all(isinstance(step.get(k),str) and step[k].strip() for k in ('action','expected')):
                errors.append(f'{tag}: step {i} requires action and expected'); continue
            if BAD.search(step['expected']): unknown=True
        if unknown:
            errors.append(f'{tag}: unresolved expected result in steps; move hypothesis to questions or define an observable oracle')
        if c.get('automation')=='Automate':
            if not c.get('oracle_source') or not c.get('fixture_strategy'):
                errors.append(f'{tag}: Automate requires oracle_source and fixture_strategy')
            if c.get('oracle_source','').strip().lower() in ('unknown','tbd','none'):
                errors.append(f'{tag}: Automate oracle not established')
        if c.get('tms')=='Review' and not c.get('review_reason'):
            errors.append(f'{tag}: TMS Review needs a specific selection uncertainty')
        if c.get('status')=='Ready' and c.get('blocking_decisions'):
            errors.append(f'{tag}: Ready cannot have blocking decisions')
        if c.get('status')=='Draft' and not c.get('blocking_decisions'):
            warnings.append(f'{tag}: Draft without blocking decisions; reconsider status')
    ob_errors, ob_warnings = check_obligations(data)
    errors.extend(ob_errors); warnings.extend(ob_warnings)
    return errors,warnings

def audit(data):
    findings=[]; cases=data['cases']
    for i,a in enumerate(cases):
        for b in cases[i+1:]:
            if not isinstance(a,dict) or not isinstance(b,dict): continue
            text=lambda c:' '.join(str(c.get(k,'')) for k in ('title','goal')).lower()
            score=SequenceMatcher(None,text(a),text(b)).ratio()
            if score>=.86: findings.append(f'REVIEW similar intent {a.get("id")} / {b.get("id")} ({score:.2f}); decide independently, do not auto-merge')
    counts=Counter(c.get('automation') for c in cases if isinstance(c,dict))
    if cases and counts['Automate']/len(cases)>.75:
        findings.append('REVIEW automation portfolio: >75% Automate; inspect fixture/oracle economics (not an automatic failure)')
    if cases and sum(c.get('tms')=='Review' for c in cases if isinstance(c,dict))/len(cases)>.75:
        findings.append('REVIEW TMS portfolio: >75% Review; ensure Draft uncertainty was not confused with TMS value')
    return findings

def render(data):
    lines=[]
    for status in ('Ready','Draft'):
        selected=[c for c in data['cases'] if c['status']==status]
        if not selected: continue
        lines += [f'## {status}','']
        for c in selected:
            lines += [f'**{c["id"]}. {c["title"]}**','',f'- **Status:** {status}',f'- **Priority:** {c["priority"]}',f'- **Type:** {c["type"]}',f'- **TMS:** {c["tms"]}',f'- **Automation:** {c["automation"]}',f'- **Причина выбора:** {c["reason"]}',f'- **Цель:** {c["goal"]}',f'- **Предусловия:** {c["preconditions"]}',f'- **Тестовые данные:** {c["data"]}','','| № | Действие | Ожидаемый результат |','|---|---|---|']
            for i,s in enumerate(c['steps'],1):
                escape=lambda v:v.replace('|','\\|').replace('\n','<br>')
                lines.append(f'| {i} | {escape(s["action"])} | {escape(s["expected"])} |')
            if c.get('blocking_decisions'): lines += ['', '**Требует подтверждения:** '+', '.join(c['blocking_decisions'])]
            lines.append('')
    lines += ['## Автоматизация','']
    for kind in ('Automate','Manual','Conditional'):
        ids=[c['id'] for c in data['cases'] if c['automation']==kind]
        lines.append(f'- **{kind} ({len(ids)}):** '+(', '.join(ids) if ids else 'нет'))
    lines += ['',f'Всего: {len(data["cases"])} кейсов.','']
    if data.get('questions'):
        lines += ['## Открытые решения','']
        lines += [f'{i}. {q}' for i,q in enumerate(data['questions'],1)]
    return '\n'.join(lines)+'\n'
