"""Wait for the existing measurement; never launch another guest or retry a run."""
from pathlib import Path
import json,subprocess,sys,time,datetime,os
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2825')
def state(s,**kw):(O/'finalizer.json').write_text(json.dumps(dict(state=s,pid=os.getpid(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw),indent=2))
try:
 while True:
  x=json.loads((O/'supervisor.json').read_text());state('WAIT_MEASUREMENT',leg=x.get('leg'))
  assert x['state']!='FAILED','Preserve all runs; inspect supervisor failure'
  if x['state']=='COMPLETE':break
  time.sleep(10)
 state('FINISHING')
 p=subprocess.run([sys.executable,str(W/'scripts/t2825/finish.py')],cwd=W)
 assert p.returncode==0,'Finish failed; preserve completed windows and inspect finalizer.stderr'
 state('COMPLETE')
except Exception as e:state('FAILED',error=repr(e));raise
