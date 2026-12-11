"""Dependent local stages only. No link, device, authentication or upload."""
from pathlib import Path
import subprocess,json,time,sys
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2354-f41')
while 'returncode' not in json.loads((O/'generation.json').read_text()):time.sleep(2)
assert json.loads((O/'generation.json').read_text())['returncode']==0
for name in ['build.py','thor_objects.py','qemu64.py','package.py']:
 print('START',name,flush=True)
 with (O/(name+'.log')).open('w') as log:
  subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/wt-e2-fixed/scripts/t2354/'+name],stdout=log,stderr=subprocess.STDOUT,check=True)
 print('PASS',name,flush=True)
print('OFFLINE_READY_FOR42_NO_DEVICE',flush=True)
