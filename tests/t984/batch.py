import json,subprocess,time,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t984');p=json.loads((W/'preregistration.json').read_text())
for f,h in p['pins'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
assert not any((W/x['name']).exists() for x in p['runs'])
for row in p['runs']:
 time.sleep(10)
 v=subprocess.run(['python3',str(R/'tests/t984/run.py'),'--attempt',row['name'],'--variant',row['variant'],'--seconds','60','--aa'])
 if v.returncode:print('TECHNICAL_FAILURE',row['name'],v.returncode,flush=True)
print('BATCH_FINISHED',flush=True)
