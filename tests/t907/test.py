
import subprocess,tempfile,os,json
from pathlib import Path
root=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);exe=p/'control'
 subprocess.run(['gcc','-Wall','-Wextra','-pthread',str(root/'time.c'),str(root/'synthetic.c'),'-o',str(exe)],check=True,capture_output=True)
 rows=[]
 for mode,bad in [('record',None),('replay',None),('replay','BAD_API'),('replay','BAD_ORD')]:
  env=dict(os.environ,T907_MODE=mode,T907_DIR=str(p/'streams'))
  if bad:env[bad]='1'
  run=subprocess.run([exe],env=env,capture_output=True,text=True)
  assert run.returncode==(91 if bad else 0),run.stdout+run.stderr
  if bad:assert 'T907_REJECT' in run.stdout
  rows.append(dict(mode=mode,negative=bad,returncode=run.returncode,log=run.stdout))
 print(json.dumps(dict(status='PASS',tests=4,coverage='two threads; reversed replay execution; slot reuse; returns; 16 written bytes; 1GHz frequency; unexpected API/ordinal',results=rows),indent=2))
