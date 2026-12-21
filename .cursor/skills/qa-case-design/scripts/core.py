import json,re
from pathlib import Path

def load(path):
 d=json.loads(Path(path).read_text(encoding='utf-8'))
 if not isinstance(d,dict) or any(not isinstance(d.get(k),list) for k in ('cases','obligations','questions')):raise ValueError('Expected cases, obligations, questions arrays')
 return d

def validate(d):
 errors=[];ids=set();links=set()
 for i,c in enumerate(d['cases'],1):
  if not isinstance(c,dict):errors.append(f'Case {i} is not an object');continue
  cid=c.get('id','')
  if not isinstance(cid,str) or not re.fullmatch(r'LOCAL-\d{3,}',cid) or cid in ids:errors.append(f'Invalid/duplicate case ID: {cid}')
  ids.add(cid)
  for key in ('title','reason','goal','preconditions','data','proves','proof_observation','priority','type'):
   if not isinstance(c.get(key),str):errors.append(f'{cid}: invalid {key}')
  if c.get('status') not in ('Ready','Draft'):errors.append(f'{cid}: invalid status')
  if c.get('priority') not in ('High','Medium','Low'):errors.append(f'{cid}: invalid priority')
  if not isinstance(c.get('steps'),list) or not c['steps']:errors.append(f'{cid}: missing steps');continue
  for j,step in enumerate(c['steps'],1):
   if not isinstance(step,dict) or any(not isinstance(step.get(k),str) or not step[k].strip() for k in ('action','expected')):errors.append(f'{cid}: invalid step {j}')
 for o in d['obligations']:
  if not isinstance(o,dict):errors.append('Invalid obligation');continue
  refs=o.get('case_ids',[])
  if not isinstance(refs,list):errors.append('Invalid case_ids');continue
  for cid in refs:
   if cid not in ids:errors.append(f'Dangling obligation link: {cid}')
   links.add(cid)
 if d['cases'] and not d['obligations']:errors.append('Missing obligation inventory')
 for cid in ids-links:errors.append(f'Unlinked case: {cid}')
 return errors

def render(d):
 out=[]
 for status in ('Ready','Draft'):
  cases=[c for c in d['cases'] if c['status']==status]
  if not cases:continue
  out.extend([f'## {status}',''])
  for c in cases:
   out.extend([f'**{c["id"]}. {c["title"]}**','',f'- **Status:** {status}',f'- **Priority:** {c["priority"]}',f'- **Type:** {c["type"]}',f'- **Причина выбора:** {c["reason"]}',f'- **Цель:** {c["goal"]}',f'- **Предусловия:** {c["preconditions"]}',f'- **Тестовые данные:** {c["data"]}','','| № | Действие | Ожидаемый результат |','|---|---|---|'])
   for i,st in enumerate(c['steps'],1):
    esc=lambda s:s.replace('|','\\|').replace('\n','<br>')
    out.append(f'| {i} | {esc(st["action"])} | {esc(st["expected"])} |')
   if c.get('blocking_decisions'):out.extend(['','**Требует подтверждения:** '+', '.join(c['blocking_decisions'])])
   out.append('')
 out.extend(['## Покрытие','',f'Всего: {len(d["cases"])} кейсов.',''])
 if d['questions']:out.extend(['## Открытые решения','']+[f'{i}. {q}' for i,q in enumerate(d['questions'],1)])
 return '\n'.join(out)+'\n'
