"""Resume the preserved T2693 runner; all state survives a supervisor interruption."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime,time,os,traceback,shutil
W=Path(__file__).resolve().parents[2]
R=Path('V:/masseffect/me1-sw2/out/t2693-final')
O=R/'recovery-t2721';O.mkdir(exist_ok=True)
ADB='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def call(args):
 p=subprocess.run(args,capture_output=True,text=True,timeout=60)
 assert p.returncode==0,(args,p.stderr)
 return p.stdout

def main():
 # Exactly runner2060adc2 with its persistent root; close using09bb232d.
 runner=call(['git','show','2060adc2:scripts/t2693/run.py']).replace('out/t2693-wave','out/t2693-final')
 assert runner==(W/'scripts/t2693/run.py').read_text()
 for name in ['finish.py','local.py']:
  assert call(['git','show','09bb232d:scripts/t2693/'+name])==(W/'scripts/t2693'/name).read_text()
 host=call(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python' } | Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json"])
 linux=call(['wsl','-d','Ubuntu','--','ps','-eo','pid,args'])
 guest=call([ADB,'-s','ff1a3e43','shell','ps -A'])
 (O/'process-preflight.json').write_text(json.dumps(dict(utc=stamp(),host=host,linux=linux,guest=guest),indent=2))
 assert not any(n in guest for n in ['lift-host','pad-input','pad-absent','simpleperf'])
 assert not any('scripts/t2693/' in l or 'pair-run-' in l for l in host.splitlines())
 preserved={}
 for i in range(8):
  d=R/f"pair-run-{i}-{'on' if i%2 else 'off'}"
  assert json.loads((d/'result.json').read_text())['failure'] is None
  preserved.update({str(p.relative_to(R)):sha(p) for p in d.rglob('*') if p.is_file()})
 (O/'preserved0-7.json').write_text(json.dumps(preserved,indent=2))
 d=R/'pair-run-8-off';archive=O/'interrupted-run-8-off'
 assert not (d/'result.json').exists()
 remote=(d/'game-attempt.launched').read_text().strip()
 (O/'preserved-remote8.txt').write_text(remote+'\n')
 assert not archive.exists(), 'Recovery already initialized; inspect state instead of repeating'
 d.rename(archive);d.mkdir()
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py','thor-manifest.json','symbols.json','launch.py','run.py','collect.py','measure.py']:
  shutil.copyfile(archive/n,d/n)
 (O/'runner.py').write_text(runner)
 os.environ['T1966_DEADLINE_EPOCH']=str(time.time()+4*3600)
 for step,cmd in [('pairs',[sys.executable,O/'runner.py']),('local',[sys.executable,W/'scripts/t2693/local.py']),('finish',[sys.executable,W/'scripts/t2693/finish.py'])]:
  with (O/(step+'.stdout')).open('w') as out,(O/(step+'.stderr')).open('w') as err:
   p=subprocess.Popen(list(map(str,cmd)),cwd=W,stdout=out,stderr=err)
   while p.poll() is None:
    (O/'supervisor.json').write_text(json.dumps(dict(utc=stamp(),pid=os.getpid(),child=p.pid,step=step,state='RUNNING'),indent=2))
    time.sleep(5)
   assert p.returncode==0,(step,p.returncode)
 for rel,h in preserved.items():assert sha(R/rel)==h,rel
 assert len(json.loads((R/'windows.json').read_text()))==16
 (O/'supervisor.json').write_text(json.dumps(dict(utc=stamp(),pid=os.getpid(),state='COMPLETE',preserved0_7=True),indent=2))
if __name__=='__main__':
 try:main()
 except BaseException:
  (O/'failure.txt').write_text(traceback.format_exc())
  (O/'supervisor.json').write_text(json.dumps(dict(utc=stamp(),pid=os.getpid(),state='FAILED'),indent=2))
  raise
