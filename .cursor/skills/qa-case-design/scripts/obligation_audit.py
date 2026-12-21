"""Check traceability between significant obligations and selected QA cases."""
import re

STATES = {'Covered', 'Covered conditionally', 'Question', 'Excluded'}
EVIDENCE = {'explicit', 'observed', 'inferred'}

def check(data):
    errors, warnings = [], []
    obligations = data.get('obligations')
    if not isinstance(obligations, list) or not obligations:
        return ['Missing non-empty obligations array; build evidence inventory before case selection'], []
    cases = {c.get('id'): c for c in data.get('cases', []) if isinstance(c, dict)}
    ids = set()
    linked = set()
    for index, item in enumerate(obligations, 1):
        if not isinstance(item, dict):
            errors.append(f'Obligation {index} is not an object'); continue
        oid = item.get('id', '')
        label = f'Obligation {oid or index}'
        if not re.fullmatch(r'OBL-\d{3,}', oid): errors.append(f'{label}: invalid ID')
        if oid in ids: errors.append(f'{label}: duplicate ID')
        ids.add(oid)
        for key in ('statement', 'source', 'evidence_text'):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f'{label}: missing {key}')
        kind = item.get('evidence_kind')
        if kind not in EVIDENCE: errors.append(f'{label}: invalid evidence_kind')
        state = item.get('coverage')
        if state not in STATES: errors.append(f'{label}: invalid coverage')
        refs = item.get('case_ids', [])
        if not isinstance(refs, list):
            errors.append(f'{label}: case_ids must be an array'); continue
        if len(refs) != len(set(refs)):
            errors.append(f'{label}: duplicate case references')
        for cid in refs:
            if cid not in cases: errors.append(f'{label}: missing case {cid}')
            else: linked.add(cid)
        reason = item.get('reason', '')
        if state in ('Covered', 'Covered conditionally') and not refs:
            errors.append(f'{label}: {state} requires at least one valid case reference')
        if state in ('Question', 'Excluded') and refs:
            errors.append(f'{label}: {state} must not reference a retained case')
        if state in ('Question', 'Excluded') and not isinstance(reason, str):
            errors.append(f'{label}: reason must be text')
        if state in ('Question', 'Excluded') and len(str(reason).strip()) < 15:
            errors.append(f'{label}: {state} needs a specific rationale')
        if kind == 'explicit' and state == 'Question':
            errors.append(f'{label}: explicit obligation cannot be demoted to Question; use Covered conditionally or justified Excluded')
        if kind == 'explicit' and state == 'Excluded':
            warnings.append(f'{label}: explicit obligation excluded; verify genuine scope boundary rather than missing test setup')
        if state == 'Covered' and any(cases.get(cid, {}).get('status') == 'Draft' for cid in refs):
            errors.append(f'{label}: Covered references Draft; use Covered conditionally')
        if state == 'Covered conditionally' and all(cases.get(cid, {}).get('status') == 'Ready' for cid in refs):
            warnings.append(f'{label}: conditional coverage references only Ready; verify coverage status')
        if kind == 'observed' and state == 'Covered':
            # Visible composition may be fully covered; don't force Draft.
            pass
    for cid in sorted(set(cases) - linked):
        errors.append(f'Case {cid} is not linked to any obligation')
    return errors, warnings
