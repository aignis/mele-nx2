"""Execute dependent offline gates serially, never link a Switch NRO."""
from pathlib import Path
import subprocess,json,time
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2328-af-variant')
while 'returncode' not in json.loads((O/'generation.json').read_text()):time.sleep(2)
assert json.loads((O/'generation.json').read_text())['returncode']==0
for n in ['build.py','thor_objects.py','qemu64.py','compose_thor.py']:
 print('START',n,flush=True)
 with (O/(n+'.log')).open('w') as log:
  subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2328/'+n],stdout=log,stderr=subprocess.STDOUT,check=True)
 print('PASS',n,flush=True)
print('OFFLINE_GATES_COMPLETE',flush=True)
