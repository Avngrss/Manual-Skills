import argparse,json,os,re,tempfile
from pathlib import Path
from datetime import datetime,timezone
from core import load,validate,render

def atomic(path,content):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.pending-')
 try:
  with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(content);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def save(source,slug,workspace):
 if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}',slug):raise ValueError('Invalid feature slug')
 d=load(source);errors=validate(d)
 if errors:raise ValueError('\n'.join(errors))
 base=Path(workspace)/'qa-artifacts'/'case-design';folder=base/slug
 j=json.dumps(d,ensure_ascii=False,indent=2)+'\n';md=render(d)
 atomic(folder/'cases.json',j);atomic(folder/'cases.md',md)
 manifest=base/'latest.json'
 latest={'feature':slug,'cases_json':str((folder/'cases.json').relative_to(workspace)),'cases_md':str((folder/'cases.md').relative_to(workspace)),'case_count':len(d['cases']),'saved_at':datetime.now(timezone.utc).isoformat()}
 atomic(manifest,json.dumps(latest,ensure_ascii=False,indent=2)+'\n')
 return latest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('slug');p.add_argument('--workspace',default='.');a=p.parse_args();print(json.dumps(save(a.source,a.slug,Path(a.workspace)),ensure_ascii=False))
