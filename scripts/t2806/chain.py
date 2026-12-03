"""Persistent detached chain; one measurement attempt only; preserve all failures."""
from pathlib import Path
import subprocess,sys,json,datetime,os,traceback
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2806')
def state(s,**kw):(O/'chain-supervisor.json').write_text(json.dumps(dict(state=s,pid=os.getpid(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw),indent=2))
try:
 state('RUNNING',step='measurement')
 for name in ['run','finish']:
  with (O/(name+'-chain.stdout')).open('w') as out,(O/(name+'-chain.stderr')).open('w') as err:
   p=subprocess.Popen([sys.executable,str(W/('scripts/t2806/'+name+'.py'))],cwd=W,stdout=out,stderr=err);state('RUNNING',step=name,child=p.pid);assert p.wait()==0,name
 state('COMPLETE')
except BaseException:
 (O/'chain-failure.txt').write_text(traceback.format_exc());state('FAILED');raise
