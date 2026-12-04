"""One read-only parent monitor. FTP and its bounded retries stay in sw2_ftp."""
import datetime,json,os,subprocess,time
from pathlib import Path
repo=Path(__file__).resolve().parents[2];root=Path('V:/masseffect/me1-sw2');out=root/'out/t3249';out.mkdir(parents=True,exist_ok=True);build='db13301b64696d1dc7b2c128d74e23d2'
# Windows byte-range lock prevents concurrent monitor instances without deleting files.
import msvcrt
lock=(out/'monitor.lock').open('a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
state=dict(task='T3249',pid=os.getpid(),build_id=build,configuration_unchanged=True,partials_unchanged=True,interval_s=60)
def save(status,**kw):
 state.update(status=status,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw);(out/'state.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True)
def listing(path,label):
 receipt=out/(label+'.json');p=subprocess.run(['python',str(repo/'tools/sw2_ftp'),'ls-batch',path,'--receipt',str(receipt)],capture_output=True,text=True);(out/(label+'.log')).write_text(p.stdout+p.stderr);return p,json.loads(receipt.read_text()) if receipt.exists() else {}
save('MONITORING_PARENT')
attempt=0
while not (out/'STOP').exists():
 attempt+=1;p,r=listing('/me1/runs','parent-latest')
 if p.returncode:
  save('PARENT_FAILED_STOPPED',attempt=attempt,error=p.stderr.strip(),retry_policy='sw2_ftp bounds transport/NLST retries to two with 5s delay, 5000 fallback1337; monitor never adds another retry loop');break
 entries=r['directories'][0]['entries'];save('MONITORING_PARENT',attempt=attempt,parent_entries=len(entries))
 if build in entries:
  p,r=listing('/me1/runs/'+build,'candidate-runs');save('BUILD_DETECTED_AWAITING_RUN_CLOSE',child_rc=p.returncode,runs=r.get('directories',[]),note='Await explicit user closure confirmation before get/archive; inspect identity and mark at collection');break
 # Polling sleep can be interrupted with STOP, without opening another FTP connection.
 for _ in range(60):
  if (out/'STOP').exists():break
  time.sleep(1)
else:save('STOPPED_BY_REQUEST')
