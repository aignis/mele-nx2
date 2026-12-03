"""Wait for the already-running closure; link once without relaunching compilation."""
from pathlib import Path
import json,subprocess,sys,time
W=Path(__file__).resolve().parents[2];p=Path('/mnt/v/masseffect/me1-sw2/out/t2728/build.json')
while True:
 try:r=json.loads(p.read_text())
 except json.JSONDecodeError:time.sleep(2);continue
 if r['status']!='BUILDING':break
 print('WAIT existing closure',len(r['commands']),flush=True);time.sleep(30)
assert r['status']=='CLOSURE_COMPILED_NOT_LINKED',r['status']
subprocess.run([sys.executable,str(W/'scripts/t2732/link.py')],check=True)
