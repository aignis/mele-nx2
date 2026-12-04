"""Queue LTO after T2847 publication and confirmed host/guest shutdown."""
from pathlib import Path
import subprocess,sys,json,time,datetime,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2864';prior=R/'out/t2847'
def status(**kw):(O/'queue.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw),indent=2))
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),cwd=W,text=True,capture_output=True);assert p.returncode==0,(cmd,p.stdout[-1000:],p.stderr[-2000:]);return p.stdout
try:
 while True:
  s=json.loads((prior/'supervisor.json').read_text());status(state='WAIT_T2847_PUBLICATION_AND_EXIT',T2847=s)
  assert s['state']!='FAILED',s
  if (prior/'final-remote.json').exists():
   processes=run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python' -and $_.CommandLine -match 't2847' } | Select-Object ProcessId,CommandLine | ConvertTo-Json"])
   if not processes.strip():break
  time.sleep(10)
 guest=run(['C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43','shell',"ps -A | grep -E 'thor.elf|lift-host|pad-input|pad-absent|simpleperf' || true"]);assert not guest.strip(),guest
 done=json.loads((prior/'final-remote.json').read_text());remote=run(['git','ls-remote','--heads','origin','e1/t2847-immutable-rows','entrega/2847-immutable-rows']);assert len(remote.strip().splitlines())==2 and all(l.split()[0]==done['commit'] for l in remote.strip().splitlines())
 hashes={}
 for i in range(16):
  mode='on' if i%2 else 'off';d=prior/f'pair-run-{i}-{mode}';assert json.loads((d/'result.json').read_text())['failure'] is None
  for n in ['result.json','snapshots.jsonl','clocks.jsonl']:hashes[f'{d.name}/{n}']=hashlib.sha256((d/n).read_bytes()).hexdigest()
 (O/'T2847-release-gate.json').write_text(json.dumps(dict(status='PASS',publication=done,host_processes=processes,guest_processes=guest,valid_windows=16,hashes=hashes),indent=2))
 run(['git','switch','-c','e1/t2864-lto-pairs','integration/me1']);run(['git','add','scripts/t2864']);run(['git','commit','-m','test: prepare exact isolated LTO serial Thor pairs (T2864)']);C=run(['git','rev-parse','HEAD']).strip();run(['git','push','origin','e1/t2864-lto-pairs']);assert run(['git','ls-remote','--heads','origin','e1/t2864-lto-pairs']).split()[0]==C
 for name in ['chain','finish']:
  status(state='RUNNING',step=name,commit=C)
  with (O/(name+'.stdout')).open('w') as out,(O/(name+'.stderr')).open('w') as err:p=subprocess.run([sys.executable,W/f'scripts/t2864/{name}.py'],cwd=W,stdout=out,stderr=err)
  assert p.returncode==0,(name,p.returncode)
 status(state='COMPLETE')
except BaseException as e:status(state='FAILED',error=repr(e));raise
