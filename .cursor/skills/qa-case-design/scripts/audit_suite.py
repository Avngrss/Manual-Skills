import sys
from difflib import SequenceMatcher
from core import load
cases=load(sys.argv[1])['cases']
for i,a in enumerate(cases):
 for b in cases[i+1:]:
  ta=' '.join(str(a.get(k,'')) for k in ('title','goal','proves')).lower()
  tb=' '.join(str(b.get(k,'')) for k in ('title','goal','proves')).lower()
  if SequenceMatcher(None,ta,tb).ratio()>.87:print('Review possible duplicate:',a['id'],b['id'])
