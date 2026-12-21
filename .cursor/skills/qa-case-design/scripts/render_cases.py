import sys
from pathlib import Path
from core import load,validate,render
d=load(sys.argv[1]);errors=validate(d)
if errors:raise ValueError('\n'.join(errors))
Path(sys.argv[2]).write_text(render(d),encoding='utf-8')
