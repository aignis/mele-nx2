"""Wait for parity supervisor, evaluate it, then run isolated semaphore pairs serially."""
from pathlib import Path
import subprocess,json,sys,time,datetime,os,traceback
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2/out');O=R/'t2747'
stamp=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def state(**x):(O/'chain-supervisor.json').write_text(json.dumps(dict(utc=stamp(),pid=os.getpid(),**x),indent=2))
def step(label,args):
 with (O/(label+'.stdout')).open('w') as out,(O/(label+'.stderr')).open('w') as err:
  p=subprocess.Popen([sys.executable,*map(str,args)],cwd=W,stdout=out,stderr=err)
  while p.poll() is None:state(state='RUNNING',step=label,child=p.pid);time.sleep(5)
  assert p.returncode==0,(label,p.returncode)
def main():
 deadline=time.monotonic()+6*3600
 while True:
  try:p=json.loads((R/'t2737/supervisor.json').read_text())
  except json.JSONDecodeError:time.sleep(1);continue
  assert p['state']!='FAILED','T2737 failed; preserve and inspect, never launch overlapping bank'
  if p['state']=='COMPLETE':break
  assert time.monotonic()<deadline,'Parent deadline';state(state='WAITING_FOR_T2737',parent_completed=p.get('completed'),parent_run=p.get('run'));time.sleep(5)
 step('parity-evaluation',[W/'scripts/t2747/evaluate.py',R/'t2737'])
 step('parity-finalize',[W/'scripts/t2747/finish_parity.py'])
 step('semaphore-pairs',[W/'scripts/t2747/run.py'])
 step('semaphore-evaluation',[W/'scripts/t2747/evaluate.py',O])
 step('finish',[W/'scripts/t2747/finish.py'])
 state(state='COMPLETE',parity_windows=16,semaphore_windows=16)
 print('COMPLETE_BOTH_TASKS',flush=True)
if __name__=='__main__':
 try:main()
 except BaseException:
  (O/'chain-failure.txt').write_text(traceback.format_exc());state(state='FAILED');raise
