"""Run each preserved leg exactly once; record explicit failure, never overlap guests."""
from pathlib import Path
import subprocess,sys,json,time,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2825'
def status(**kw):(O/'supervisor.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw),indent=2))
try:
 for i in range(16):
  mode='on' if i%2 else 'off'
  d=O/('pair-run-'+str(i)+'-'+mode);status(state='RUNNING',leg=i,mode=mode)
  if (d/'result.json').exists():
   assert json.loads((d/'result.json').read_text())['status']=='PASS_AF_THOR2_MEASURED','Failed leg requires explicit recovery, not repetition'
  else:
   with (d/'chain.stdout').open('w') as out,(d/'chain.stderr').open('w') as err:subprocess.run([sys.executable,str(d/'run.py')],stdout=out,stderr=err,check=True,timeout=1400)
  subprocess.run([sys.executable,str(d/'analyze.py'),str(d)],check=True,stdout=(d/'analyze.stdout').open('w'))
 status(state='COMPLETE',legs=16)
except Exception as e:status(state='FAILED',error=repr(e));raise
