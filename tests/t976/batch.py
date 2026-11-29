import subprocess,json,hashlib,time
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t976');p=json.loads((W/'preregistration.json').read_text())
for path,h in p['pins'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,path
assert not any((W/n).exists() for n in p['runs'])
for n in p['runs']:
 time.sleep(p['cooldown_seconds'])
 result=subprocess.run(['python3',str(R/'tests/t976/run.py'),'--attempt',n,'--seconds','60','--aa'])
 if result.returncode: print('TECHNICAL_FAILURE',n,result.returncode,flush=True)
print('BATCH_FINISHED',flush=True)
