"""Recover only interrupted T2847 windows after observed monitor loss."""
from pathlib import Path
import subprocess,sys,json,hashlib,time,shutil,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2847';D=O/'recovery-t2858';D.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);assert p.returncode==0,(cmd,p.stdout,p.stderr);return p.stdout
adb=['C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];shell=lambda cmd:run([*adb,'shell',cmd])
processes=run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python' -and $_.CommandLine -match 't2847' } | Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json"]);assert not processes.strip(),processes
saved={};scope={};a=O/'pair-run-0-off/analyze.py';exec(compile(a.read_text().split('if __name__')[0],str(a),'exec'),scope)
for i in range(9):
 d=O/f"pair-run-{i}-{'on' if i%2 else 'off'}";result=json.loads((d/'result.json').read_text());assert result['status']=='PASS_AF_THOR2_MEASURED' and result['failure'] is None
 records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};scope['delta'](by['window-1-start'],by['window-1-end']);assert len({x['witness']['transform_hex'] for x in records})==1
 for p in d.rglob('*'):
  if p.is_file():saved[p.relative_to(O).as_posix()]=sha(p)
d=O/'pair-run-9-on';assert not (d/'result.json').exists();remote=(d/'game-attempt.launched').read_text().strip();pid=shell('cat '+remote+'/guest.pid').strip();assert pid.isdigit();exe=shell('readlink /proc/'+pid+'/exe').strip();assert exe==remote+'/thor.elf',(pid,exe)
receipt=dict(task='T2858',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),cause='No host Python chain/run/measure/finalizer alive; stale RUNNING9 supervisor; orphan guest confirmed by executable.',guest_pid=pid,guest_exe=exe,preserved_valid=list(range(9)),preserved_valid_file_hashes=saved,incomplete=9,supervisor_before=json.loads((O/'supervisor.json').read_text()),host_process_query=processes)
save(O/'recovery-t2858.json',receipt)
shell('echo T2858_supervisor_loss > '+remote+'/stop-reason; kill -INT '+pid)
for _ in range(45):
 if shell('test -e /proc/'+pid+' && echo alive || echo gone').strip()=='gone':break
 time.sleep(1)
else:raise RuntimeError('Orphan did not exit after SIGINT')
shell('test -f '+remote+'/returncode || echo UNOBSERVED_SUPERVISOR_LOSS > '+remote+'/returncode; test -f '+remote+'/end-utc || date -u > '+remote+'/end-utc; echo recovery_closed_incomplete_attempt > '+remote+'/runner.complete')
p=subprocess.run([sys.executable,d/'collect.py'],capture_output=True,text=True,timeout=180);(D/'collect.stdout').write_text(p.stdout);(D/'collect.stderr').write_text(p.stderr);assert p.returncode==0
archive=O/'incomplete-pair-run-9-on';assert not archive.exists();d.rename(archive);d.mkdir()
for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py','thor-manifest.json','symbols.json','launch.py','run.py','collect.py','measure.py']:shutil.copyfile(archive/n,d/n)
assert not shell("ps -A | grep -E 'thor.elf|lift-host|pad-input|pad-absent|simpleperf' || true").strip()
for rel,h in saved.items():assert sha(O/rel)==h
chain=run(['git','show','e1/t2847-immutable-rows:scripts/t2847/chain.py']).replace('range(16)','range(9,16)');(D/'chain.py').write_text(chain)
finish=run(['git','show','e1/t2847-immutable-rows:scripts/t2847/finish.py']).replace('W=Path(__file__).resolve().parents[2]', 'W=Path('+repr(str(W))+')');(D/'finish.py').write_text(finish)
runner='''from pathlib import Path
import subprocess,sys,json,datetime
D=Path(__file__).resolve().parent
for name,args in [('chain',[]),('finish',[])]:
 with (D/(name+'.stdout')).open('w') as out,(D/(name+'.stderr')).open('w') as err:
  p=subprocess.run([sys.executable,str(D/(name+'.py')),*args],stdout=out,stderr=err)
 if p.returncode:raise SystemExit(p.returncode)
''';(D/'runner.py').write_text(runner)
receipt.update(orphan_closed=True,incomplete_archived=str(archive),preserved_hashes_verified=len(saved),remaining=list(range(9,16)),status='PREPARED');save(O/'recovery-t2858.json',receipt);print('PREPARED',len(saved),'hashes preserved; orphan gone')
