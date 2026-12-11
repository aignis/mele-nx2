"""Run residual profile only after semaphores have completed and their report was acknowledged."""
from pathlib import Path
import subprocess,sys,json,datetime,traceback
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2/out');O=R/'t2772';O.mkdir(exist_ok=True)
def main():
 assert '--semaphore-reported' in sys.argv,'Deliver semaphore results first, then invoke this runner'
 assert json.loads((R/'t2747/chain-supervisor.json').read_text())['state']=='COMPLETE'
 assert json.loads((R/'t2747/evaluation.json').read_text())['status']=='COMPLETE_8_PAIRS'
 assert subprocess.check_output(['git','branch','--show-current'],cwd=W,text=True).strip()=='e1/t2772-residual-profile'
 for label,cmd in [('prepare',[sys.executable,W/'scripts/t2772/prepare.py']),('capture',[sys.executable,O/'run.py']),('reduce',[sys.executable,O/'reduce.py']),('categories',[sys.executable,W/'scripts/t2772/categories.py'])]:
  (O/'supervisor.json').write_text(json.dumps(dict(state='RUNNING',step=label,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())))
  with (O/(label+'.stdout')).open('w') as out,(O/(label+'.stderr')).open('w') as err:p=subprocess.run(list(map(str,cmd)),cwd=W,stdout=out,stderr=err)
  assert p.returncode==0,(label,p.returncode,'Preserve error; do not launch another bank blindly')
 (O/'supervisor.json').write_text(json.dumps(dict(state='COMPLETE',utc=datetime.datetime.now(datetime.timezone.utc).isoformat())))
if __name__=='__main__':
 try:main()
 except BaseException:
  (O/'failure.txt').write_text(traceback.format_exc());(O/'supervisor.json').write_text(json.dumps(dict(state='FAILED')));raise
