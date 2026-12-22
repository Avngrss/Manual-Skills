#!/usr/bin/env python3
"""qa-case-publisher helper. Standard library only (Python 3.9+). Never calls Qase itself.

  python qase_publish.py plan [--feature SLUG ...] --project CODE [--suite ID] [--no-behavior] [--no-status] [--workspace DIR]
      Compare saved cases with what was already published. Writes, per feature:
        qa-artifacts/case-design/<slug>/publish/plan.json   full plan
        qa-artifacts/case-design/<slug>/publish/batch-01.json ...  "cases" arrays for bulk_create_cases
      Without --feature it takes all features of the last generation (latest.json).
      --suite is needed only the first time; later it is read from published.json.

  python qase_publish.py record <slug> LOCAL-001=123 [LOCAL-002=124 ...] [--matched] [--updated] [--workspace DIR]
      Write Qase IDs into qa-artifacts/case-design/<slug>/published.json (with the content hash from plan.json).
      --matched: the case already existed in Qase and was not created. --updated: the case was updated after approval.
      --deprecated: a retired case was set to Deprecated in Qase after approval.

  python qase_publish.py extras <slug> <qase ids seen in the suite ...> [--workspace DIR]
      List the suite's Qase IDs that this feature never published (old clutter). Changes nothing.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

BATCH = 20

# Generator type -> (Qase type label, Qase behavior label or None, coverage tags)
TYPE_MAP = {
    'Smoke':       ('smoke',       'positive', ['smoke']),
    'Functional':  ('functional',  'positive', ['regression']),
    'Negative':    ('functional',  'negative', ['negative', 'regression']),
    'Boundary':    ('functional',  None,       ['boundary', 'regression']),
    'Integration': ('functional',  'positive', ['integration', 'regression']),
    'Security':    ('security',    'negative', ['security', 'regression']),
    'Usability':   ('usability',   None,       ['usability']),
    'Navigation':  ('functional',  'positive', ['navigation', 'regression']),
    'E2E':         ('functional',  'positive', ['e2e', 'regression']),
}
PRIORITY_MAP = {'High': 'high', 'Medium': 'medium', 'Low': 'low'}
STATUS_MAP = {'Ready': 'actual', 'Draft': 'draft'}
PROVENANCE = {'Ready': 'source_ready', 'Draft': 'source_draft'}


def now():
    return datetime.now(timezone.utc).isoformat()


def base(workspace):
    return Path(workspace) / 'qa-artifacts' / 'case-design'


def read_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.pending-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def payload(case, feature, behavior_on, status_on):
    qtype, behavior, coverage = TYPE_MAP[case['type']]
    pre = (case.get('preconditions') or '').strip()
    data = (case.get('data') or '').strip()
    if data:
        pre = (pre + '\n\n' if pre else '') + 'Тестовые данные: ' + data
    steps = []
    for s in case['steps']:
        step = {'action': s['action'].strip(), 'expected_result': s['expected'].strip()}
        if (s.get('data') or '').strip():
            step['data'] = s['data'].strip()
        steps.append(step)
    p = {
        'title': case['title'].strip(),
        'priority': PRIORITY_MAP[case['priority']],
        'type': qtype,
        'steps_type': 'classic',
        'steps': steps,
        'tags': [feature.replace('-', '_')] + coverage + [PROVENANCE[case['status']]],
    }
    desc = [case['goal'].strip()] if (case.get('goal') or '').strip() else []
    if case.get('screens'):
        desc.append('Экраны: ' + ' → '.join(s.strip() for s in case['screens']))
    if desc:
        p['description'] = '\n\n'.join(desc)
    if pre:
        p['preconditions'] = pre
    if behavior_on and behavior:
        p['behavior'] = behavior
    if status_on:
        p['status'] = STATUS_MAP[case['status']]
    return p


def digest(p):
    body = {k: v for k, v in p.items() if k != 'suite_id'}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:16]


def changed_fields(old, new):
    if not old:
        return ['unknown (no saved copy)']
    keys = sorted(set(old) | set(new))
    return [k for k in keys if k != 'suite_id' and old.get(k) != new.get(k)]


def check_source(d, path):
    problems = []
    if not isinstance(d, dict) or d.get('schema') != 2:
        return [f'{path}: not schema 2. Re-run qa-case-design to save this feature again.']
    for key in ('feature', 'feature_title', 'cases', 'questions', 'obligations'):
        if key not in d:
            problems.append(f'{path}: missing "{key}"')
    for c in d.get('cases', []):
        if c.get('type') not in TYPE_MAP:
            problems.append(f'{c.get("id")}: unknown type {c.get("type")}')
        if c.get('status') not in STATUS_MAP or c.get('priority') not in PRIORITY_MAP:
            problems.append(f'{c.get("id")}: bad status or priority')
        if not c.get('steps'):
            problems.append(f'{c.get("id")}: no steps')
    return problems


def cmd_plan(args):
    root = base(args.workspace)
    features = args.feature
    if not features:
        latest_path = root / 'latest.json'
        if not latest_path.exists():
            print('STOP: no qa-artifacts/case-design/latest.json. Run qa-case-design first.'); return 1
        latest = read_json(latest_path)
        features = [f['feature'] for f in latest.get('features', [])]
        if not features:
            print('STOP: latest.json lists no features. Run qa-case-design save again.'); return 1
        print(f'Last generation {latest.get("generation_id")}: {", ".join(features)}')
    if args.fresh and len(features) > 1:
        print("STOP: --fresh is for one feature: plan --feature <slug> --fresh"); return 1
    if args.suite and len(features) > 1:
        print('STOP: --suite is for one feature. Run plan with --feature <slug> --suite <ID> once per feature.')
        return 1
    status = 0
    for slug in features:
        folder = root / slug
        src = folder / 'cases.json'
        if not src.exists():
            print(f'STOP {slug}: {src.as_posix()} not found.'); status = 1; continue
        d = read_json(src)
        problems = check_source(d, src.as_posix())
        if problems:
            for pr in problems:
                print(f'STOP {slug}: {pr}')
            status = 1; continue
        pub_path = folder / 'published.json'
        prev_path = folder / 'published.prev.json'
        if not pub_path.exists() and prev_path.exists():
            if not args.fresh:
                old = read_json(prev_path).get('cases', {})
                ids = sorted(e['qase_id'] for e in old.values())
                print(f'STOP {slug}: published.json is missing, but published.prev.json shows {len(ids)} cases '
                      f'already in Qase ({ids[0] if ids else ""}–{ids[-1] if ids else ""}). Do not create them again. '
                      f'Ask the user. Only after "опубликуй заново": plan --feature {slug} --fresh')
                status = 1; continue
            prev_path.rename(folder / f'published.prev.{datetime.now().strftime("%Y%m%d%H%M%S")}.json')
            print(f'{slug}: --fresh: old published.prev.json kept under a dated name; all cases will be created anew.')
        pub = read_json(pub_path) if pub_path.exists() else {'cases': {}}
        project = pub.get('project') or args.project
        if pub.get('project') and args.project and pub['project'] != args.project:
            print(f'STOP {slug}: already published to project {pub["project"]}, not {args.project}. '
                  f'Ask the user before publishing the same cases to another project.'); status = 1; continue
        if not project:
            print(f'STOP {slug}: give --project CODE'); status = 1; continue
        suite_id = pub.get('suite_id') or args.suite
        published = pub.get('cases', {})
        suite_parent = (d.get('suite_parent') or '').strip()
        suite_path = f'{suite_parent} / {d["feature_title"]}' if suite_parent else d['feature_title']
        plan = {'feature': slug, 'feature_title': d['feature_title'], 'suite_parent': suite_parent or None,
                'suite_path': suite_path, 'project': project, 'suite_id': suite_id,
                'suite_from': 'published.json' if pub.get('suite_id') else ('--suite' if suite_id else None),
                'source': src.as_posix(), 'source_saved_at': d.get('saved_at'), 'planned_at': now(),
                'create': [], 'unchanged': [], 'changed': [], 'retired': []}
        current_ids = set()
        for c in d['cases']:
            current_ids.add(c['id'])
            p = payload(c, slug, not args.no_behavior, not args.no_status)
            h = digest(p)
            entry = published.get(c['id'])
            if not entry:
                if suite_id:
                    p['suite_id'] = int(suite_id)
                plan['create'].append({'local_id': c['id'], 'hash': h, 'payload': p})
            elif entry.get('how') == 'deprecated':
                # The case came back to the source: it must be restored from Deprecated.
                plan['changed'].append({'local_id': c['id'], 'qase_id': entry['qase_id'], 'hash': h,
                                        'fields': ['status (back from deprecated)'] + [
                                            f for f in changed_fields(entry.get('payload'), p) if f != 'status'],
                                        'payload': p})
            elif entry.get('hash') == h:
                plan['unchanged'].append({'local_id': c['id'], 'qase_id': entry['qase_id'], 'title': p['title']})
            else:
                plan['changed'].append({'local_id': c['id'], 'qase_id': entry['qase_id'], 'hash': h,
                                        'fields': changed_fields(entry.get('payload'), p), 'payload': p})
        plan['deprecated'] = []
        for lid, entry in published.items():
            if lid in current_ids:
                continue
            item = {'local_id': lid, 'qase_id': entry['qase_id'], 'title': entry.get('title', '')}
            plan['deprecated' if entry.get('how') == 'deprecated' else 'retired'].append(item)
        out = folder / 'publish'
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob('batch-*.json'):
            old.unlink()
        batches = [plan['create'][i:i + BATCH] for i in range(0, len(plan['create']), BATCH)]
        plan['batches'] = []
        for n, chunk in enumerate(batches, 1):
            name = f'batch-{n:02d}.json'
            write_json(out / name, [x['payload'] for x in chunk])
            plan['batches'].append({'file': (out / name).as_posix(), 'local_ids': [x['local_id'] for x in chunk]})
        approval = {
            'update': [{'local_id': x['local_id'], 'qase_id': x['qase_id'], 'fields': x['fields'],
                        'update_case': dict(x['payload'], code=project, id=x['qase_id'])} for x in plan['changed']],
            'deprecate': [] if args.no_status else [
                {'local_id': x['local_id'], 'qase_id': x['qase_id'], 'title': x['title'],
                 'update_case': {'code': project, 'id': x['qase_id'], 'status': 'deprecated'}}
                for x in plan['retired']],
        }
        write_json(out / 'plan.json', plan)
        write_json(out / 'approval.json', approval)

        print(f'\n== {slug} ({d["feature_title"]}) -> project {project}, suite {suite_id or "NOT SET"}'
              f'{" (saved in published.json: check it still exists)" if pub.get("suite_id") else ""}')
        print(f'Suite path: {suite_path}')
        print(f'Source: {src.as_posix()} ({len(d["cases"])} cases)')
        print(f'create: {len(plan["create"])} | unchanged: {len(plan["unchanged"])} | changed: {len(plan["changed"])} | '
              f'retired: {len(plan["retired"])} | already deprecated: {len(plan["deprecated"])}')
        if plan['create'] and not suite_id:
            print('  ! Suite not set: find or create the suite, then run plan again with --suite ID.')
        for b in plan['batches']:
            print(f'  batch {b["file"]}: {", ".join(b["local_ids"])}')
        for x in plan['create']:
            print(f'  CREATE {x["local_id"]}: {x["payload"]["title"]}')
        if approval['update'] or approval['deprecate'] or (plan['retired'] and args.no_status):
            print('  APPROVAL NEEDED (ask the user ONE question with this whole list; do nothing before "да"):')
            for x in approval['update']:
                print(f'    UPDATE Qase {x["qase_id"]} ({x["local_id"]}): {", ".join(x["fields"])}')
            for x in approval['deprecate']:
                print(f'    DEPRECATE Qase {x["qase_id"]} ({x["local_id"]}) {x["title"]}')
            if plan['retired'] and args.no_status:
                for x in plan['retired']:
                    print(f'    RETIRED Qase {x["qase_id"]} ({x["local_id"]}) {x["title"]}: the project has no '
                          f'Deprecated status; only report it')
            print(f'  Calls after approval: {(out / "approval.json").as_posix()}')
        print(f'Plan: {(out / "plan.json").as_posix()}')
    return status


def cmd_record(args):
    folder = base(args.workspace) / args.slug
    plan_path = folder / 'publish' / 'plan.json'
    if not plan_path.exists():
        print('ERROR: run plan first.'); return 1
    plan = read_json(plan_path)
    pub_path = folder / 'published.json'
    pub = read_json(pub_path) if pub_path.exists() else {'cases': {}}
    pub['project'] = pub.get('project') or plan['project']
    pub['suite_id'] = pub.get('suite_id') or plan['suite_id']
    how = ('matched' if args.matched else 'updated' if args.updated
           else 'deprecated' if args.deprecated else 'created')
    pool = plan['retired'] if args.deprecated else plan['changed'] if args.updated else plan['create']
    by_id = {x['local_id']: x for x in pool}
    errors = 0
    for pair in args.pairs:
        if '=' not in pair:
            print(f'ERROR: "{pair}" must look like LOCAL-001=123'); errors += 1; continue
        lid, qid = pair.split('=', 1)
        if lid not in by_id:
            print(f'ERROR: {lid} is not in the plan as {"retired" if args.deprecated else "changed" if args.updated else "create"}')
            errors += 1; continue
        if not qid.isdigit():
            print(f'ERROR: {lid}: Qase ID must be a number'); errors += 1; continue
        x = by_id[lid]
        if args.updated or args.deprecated:
            if int(qid) != int(x['qase_id']):
                print(f'ERROR: {lid} is Qase {x["qase_id"]}, not {qid}'); errors += 1; continue
        if args.deprecated:
            pub['cases'][lid] = dict(pub['cases'][lid], how='deprecated', at=now())
            print(f'RECORDED {lid} -> Qase {qid} (deprecated)')
            continue
        p = {k: v for k, v in x['payload'].items() if k != 'suite_id'}
        pub['cases'][lid] = {'qase_id': int(qid), 'hash': x['hash'], 'how': how, 'at': now(),
                             'title': p['title'], 'payload': p}
        print(f'RECORDED {lid} -> Qase {qid} ({how})')
    pub['updated_at'] = now()
    if pub_path.exists():
        shutil.copyfile(pub_path, pub_path.with_name('published.prev.json'))
    write_json(pub_path, pub)
    return 1 if errors else 0


def cmd_extras(args):
    """Qase IDs seen in the suite that this feature never published: old clutter or someone else's cases."""
    pub_path = base(args.workspace) / args.slug / 'published.json'
    if not pub_path.exists():
        print(f'ERROR: {pub_path.as_posix()} not found: nothing was published for "{args.slug}" yet.'); return 1
    pub = read_json(pub_path)
    known = {int(e['qase_id']) for e in pub.get('cases', {}).values()}
    seen = []
    for item in args.ids:
        for part in item.replace(',', ' ').split():
            if not part.isdigit():
                print(f'ERROR: "{part}" is not a Qase ID'); return 1
            seen.append(int(part))
    extra = sorted(set(seen) - known)
    print(f'Suite {pub.get("suite_id")}: {len(set(seen))} cases seen, {len(set(seen)) - len(extra)} published by this feature, '
          f'{len(extra)} not known.')
    if extra:
        print('NOT KNOWN (show them with titles to the user; change nothing without the user\'s decision): '
              + ', '.join(map(str, extra)))
    missing = sorted(known - set(seen))
    if missing:
        print('WARNING: published but not seen in the suite (moved or deleted in Qase?): ' + ', '.join(map(str, missing)))
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except AttributeError:
            pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('plan')
    a.add_argument('--feature', action='append')
    a.add_argument('--project')
    a.add_argument('--suite', type=int)
    a.add_argument('--no-behavior', action='store_true')
    a.add_argument('--no-status', action='store_true')
    a.add_argument('--fresh', action='store_true',
                   help='only after the user confirmed that the old Qase cases are gone: create all anew')
    a.add_argument('--workspace', default='.')
    a = sub.add_parser('record')
    a.add_argument('slug')
    a.add_argument('pairs', nargs='+')
    g = a.add_mutually_exclusive_group()
    g.add_argument('--matched', action='store_true')
    g.add_argument('--updated', action='store_true')
    g.add_argument('--deprecated', action='store_true')
    a.add_argument('--workspace', default='.')
    a = sub.add_parser('extras')
    a.add_argument('slug')
    a.add_argument('ids', nargs='+')
    a.add_argument('--workspace', default='.')
    args = p.parse_args()
    return {'plan': cmd_plan, 'record': cmd_record, 'extras': cmd_extras}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
