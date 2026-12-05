"""Recover only incomplete semaphore windows after observed supervisor loss."""
from pathlib import Path
import subprocess,json,hashlib,shutil,sys,os,time,traceback,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2/out/t2747');O=R/'recovery-t2786';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';a=[adb,'-s','ff1a3e43']
 call=lambda x:subprocess.check_output(a+x,text=True)
 assert not any(str(i) in subprocess.run(['powershell','-NoProfile','-Command',f'Get-Process -Id {i} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id'],capture_output=True,text=True).stdout for i in [12532,16352,18936])
 d=R/'pair-run-11-on';remote=(d/'game-attempt.launched').read_text().strip();pid=call(['shell','cat '+remote+'/guest.pid']).strip();assert pid=='27258'
 assert call(['shell','readlink /proc/'+pid+'/exe']).strip()==remote+'/thor.elf'
 saved={}
 for i in range(11):
  p=R/f"pair-run-{i}-{'on' if i%2 else 'off'}";assert json.loads((p/'result.json').read_text())['failure'] is None
  for n in ['result.json','startup-proof.json','snapshots.jsonl','clocks.jsonl']:saved[str((p/n).relative_to(R))]=sha(p/n)
 (O/'preserved0-10.json').write_text(json.dumps(saved,indent=2));(O/'preserved-remote11.txt').write_text(remote)
 call(['shell','echo supervisor_loss_recovery > '+remote+'/stop-reason; kill -INT '+pid])
 for _ in range(45):
  if call(['shell','test -e /proc/'+pid+' && echo alive || echo gone']).strip()=='gone':break
  time.sleep(1)
 else:raise RuntimeError('Controlled SIGINT did not close orphan guest')
 # The lost launcher may also have lost its Android wrapper: mark only the interrupted attempt.
 call(['shell','test -f '+remote+'/returncode || echo UNOBSERVED_SUPERVISOR_LOSS > '+remote+'/returncode; test -f '+remote+'/end-utc || date -u > '+remote+'/end-utc; echo recovery_closed_incomplete_attempt > '+remote+'/runner.complete'])
 # Reuse existing collector; it preserves remote and verifies downloaded size.
 with (O/'orphan-collect.stdout').open('w')as out,(O/'orphan-collect.stderr').open('w')as err:p=subprocess.run([sys.executable,d/'collect.py'],stdout=out,stderr=err,timeout=180)
 assert p.returncode==0
 archive=O/'interrupted-run-11-on';assert not archive.exists();assert d.resolve().parent==R.resolve() and archive.resolve().parent==O.resolve();d.rename(archive);d.mkdir()
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py','thor-manifest.json','symbols.json','launch.py','run.py','collect.py','measure.py']:shutil.copyfile(archive/n,d/n)
 guest=call(['shell','ps','-A']);assert not any(n in guest for n in ['thor.elf','lift-host','pad-input','pad-absent','simpleperf'])
 text=(W/'scripts/t2747/run.py').read_text().replace('W=Path(__file__).resolve().parents[2]', 'W=Path('+repr(str(W))+')')
 needle="  assert not (d/'monitor.started').exists(),('Existing attempt: inspect before explicit recovery',i)"
 insert="""  if (d/'result.json').exists():
   assert json.loads((d/'result.json').read_text())['failure'] is None
   records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};row=scope['delta'](by['window-1-start'],by['window-1-end']);row.update(mode=mode,run=i);windows.append(row);continue
"""
 assert needle in text;text=text.replace(needle,insert+needle);runner=O/'remaining.py';runner.write_text(text)
 for label,cmd in [('remaining',[runner]),('evaluation',[W/'scripts/t2747/evaluate.py',R]),('finish',[W/'scripts/t2747/finish.py'])]:
  with (O/(label+'.stdout')).open('w')as out,(O/(label+'.stderr')).open('w')as err:
   p=subprocess.Popen([sys.executable,*map(str,cmd)],cwd=W,stdout=out,stderr=err)
   while p.poll() is None:
    (O/'supervisor.json').write_text(json.dumps(dict(state='RUNNING',step=label,pid=os.getpid(),child=p.pid,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())));time.sleep(5)
   assert p.returncode==0,(label,p.returncode)
 for rel,h in saved.items():assert sha(R/rel)==h,rel
 (R/'chain-supervisor.json').write_text(json.dumps(dict(state='COMPLETE',recovery='T2786',parity_windows=16,semaphore_windows=16)))
 (O/'supervisor.json').write_text(json.dumps(dict(state='COMPLETE',preserved0_10=True)))
if __name__=='__main__':
 try:main()
 except BaseException:
  (O/'failure.txt').write_text(traceback.format_exc());(O/'supervisor.json').write_text(json.dumps(dict(state='FAILED')));raise
