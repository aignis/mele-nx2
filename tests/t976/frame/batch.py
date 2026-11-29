import argparse,hashlib,json,subprocess,time
from pathlib import Path
r=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();pr=json.loads((w/'preregistration.json').read_text())
for path,h in pr['pins'].items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,path
assert not any((w/n).exists() for n in pr['runs'])
for name in pr['runs']:
 time.sleep(pr['cooldown_seconds']);print('BEGIN',name,flush=True)
 with (w/(name+'-driver.log')).open('w') as f:z=subprocess.run(['python3',str(r/'run.py'),'--out',str(w),'--attempt',name,'--seconds',str(pr['timeout_seconds']),'--aa'],stdout=f,stderr=subprocess.STDOUT)
 print('END',name,z.returncode,flush=True)
 if z.returncode:print('TECHNICAL_FAILURE_RETAINED',flush=True)
print('BATCH_COMPLETE',flush=True)
