"""Wait for T2806 publication, then validate/profile once with no overlap."""
from pathlib import Path
import subprocess,sys,json,datetime,time,shutil,traceback,os
W=Path('V:/masseffect/wt-e1-plan-runtime');O=Path('V:/masseffect/me1-sw2/out/t2814');R=O.parent
stamp=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def state(s,**kw):(O/'supervisor.json').write_text(json.dumps(dict(state=s,pid=os.getpid(),utc=stamp(),**kw),indent=2))
def cmd(label,args):
 state('RUNNING',step=label)
 with (O/(label+'.stdout')).open('w') as out,(O/(label+'.stderr')).open('w') as err:
  p=subprocess.Popen(list(map(str,args)),cwd=W,stdout=out,stderr=err);state('RUNNING',step=label,child=p.pid);assert p.wait()==0,label
try:
 assert not (O/'started').exists(),'One pipeline attempt; inspect failure before any recovery';(O/'started').write_text(stamp())
 while True:
  x=json.loads((R/'t2806/chain-supervisor.json').read_text());s=json.loads((R/'t2806/supervisor.json').read_text())
  assert x['state']!='FAILED' and s['state']!='FAILED','Preserve T2806 attempts; recovery requires inspection'
  if x['state']=='COMPLETE':break
  assert (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(s['utc'])).total_seconds()<40,'T2806 heartbeat lost'
  state('WAIT_T2806_CLOSE',completed=s['completed'],active=s['run']);time.sleep(10)
 assert json.loads((R/'t2806/evaluation.json').read_text())['status']=='COMPLETE_8_PAIRS';assert (R/'t2806/final-remote.json').exists()
 adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';ps=subprocess.check_output([adb,'-s','ff1a3e43','shell',"ps -A | grep -E 'lift-host|thor.elf|pad-input|pad-absent|simpleperf' || true"],text=True);assert not ps.strip()
 # Files were published with an isolated index to avoid changing the active measurement checkout.
 assert subprocess.check_output(['git','branch','--show-current'],cwd=W,text=True).strip()=='e1/t2806-nzcv-spill'
 backup=O/'prepared-scripts-preserved';assert not backup.exists();shutil.move(str(W/'scripts/t2814'),str(backup))
 cmd('checkout',['git','switch','e1/t2814-corrected-profile'])
 C=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();linux='/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2814/'
 for name,args in [('bank',[]),('build',[C]),('compose',[])]:cmd(name,['wsl','-d','Ubuntu','--','python3',linux+name+'.py',*args])
 cmd('prepare-profile',[sys.executable,W/'scripts/t2814/profile.py'])
 P=O/'profile'
 for name,path in [('capture',P/'run.py'),('reduce',P/'reduce.py'),('categories',P/'categories.py'),('finish',W/'scripts/t2814/finish.py')]:cmd(name,[sys.executable,path])
 state('COMPLETE')
except BaseException:
 (O/'failure.txt').write_text(traceback.format_exc());state('FAILED');raise
