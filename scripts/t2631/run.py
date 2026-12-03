"""Wait for T2625 to finish, then run T2631 exclusively and reduce persistent evidence."""
from pathlib import Path
import datetime,json,subprocess,sys,time
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2631';O.mkdir(exist_ok=True)
previous=R/'out/t2625-math';started=time.monotonic()
while True:
 q=subprocess.run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process -Filter \"name = 'python.exe'\" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,text=True,check=True)
 procs=json.loads(q.stdout or '[]');procs=procs if isinstance(procs,list) else [procs]
 active=[p for p in procs if p.get('CommandLine') and ('scripts/t2625/' in p['CommandLine'].replace('\\','/') or '/out/t2625-math/' in p['CommandLine'].replace('\\','/'))]
 count=sum((previous/f"pair-run-{i}-{'off' if i%2==0 else 'on'}"/'result.json').is_file() for i in range(16))
 gate=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),active=active,completed=count)
 (O/'t2625-gate.json').write_text(json.dumps(gate,indent=2)+'\n')
 if not active and count==16:break
 print('WAIT_T2625',count,'/16',len(active),'active processes',flush=True)
 time.sleep(30)
assert all((O/f"pair-run-{i}-{'off' if i%2==0 else 'on'}"/'run.py').is_file() for i in range(16))
for i in range(16):
 mode='off' if i%2==0 else 'on';d=O/f'pair-run-{i}-{mode}'
 print('START',i,mode,datetime.datetime.now(datetime.timezone.utc).isoformat(),flush=True)
 with (d/'run.stdout').open('w') as stdout,(d/'run.stderr').open('w') as stderr:
  p=subprocess.run([sys.executable,str(d/'run.py')],stdout=stdout,stderr=stderr,timeout=1600)
 assert p.returncode==0,str(d)
 assert json.loads((d/'result.json').read_text())['failure'] is None,str(d)
 print('COMPLETE',i,mode,flush=True)
subprocess.run([sys.executable,str(Path(__file__).with_name('reduce.py'))],check=True)
print('T2631_COMPLETE',flush=True)
