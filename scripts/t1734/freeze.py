"""Freeze the base source tree and exact profiled context/callback overlay. Run on Windows."""
from pathlib import Path
import subprocess,tarfile,io,hashlib,json
O=Path('V:/masseffect/me1-sw2/out/barriers133/context-exclusivity');T=Path(__file__).resolve().parent
O.mkdir(exist_ok=True,parents=True)
a=subprocess.check_output(['git','archive','dbf62b5c2a9492767030f44247607f5a8c5bcb3a','runtime/bare','runtime/switch/source'])
assert hashlib.sha256(a).hexdigest()=='8ea8836eb6d5faff43e71c7cd6b719d4d9e547bdbb94827205f835d8f4ee431e'
(O/'source.tar').write_bytes(a);tarfile.open(fileobj=io.BytesIO(a)).extractall(O/'source',filter='data')
(O/'effective-overlay').mkdir(exist_ok=True)
for n in ('guest_context.c','guest_call.S'):(O/'effective-overlay'/n).write_bytes((T/'frozen'/n).read_bytes())
(O/'source/profiler.h').write_bytes((T/'frozen/profiler.h').read_bytes())
a=subprocess.check_output(['git','show','ffe0b41d5f63a1bf4e04c16ccab9af1843e8417f:scripts/t1726/analyze_barriers133.py']);(O/'analyze_barriers133.py').write_bytes(a)
print('Source package frozen; run run.py in WSL, locate.py on Windows.')
