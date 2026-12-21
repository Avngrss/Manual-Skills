import sys
from core import load,validate
try:
 errors=validate(load(sys.argv[1]))
 if errors:
  print('\n'.join(errors));sys.exit(1)
 print('Valid')
except Exception as e:print(e);sys.exit(1)
