"""One preserved F3 attempt, read-only semantic proof and controlled collection."""
from pathlib import Path
import subprocess,os,json,time,re,hashlib,shlex,sys,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2328-af-variant';ADB='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';S='ff1a3e43'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(args,timeout=60):
 p=subprocess.run([ADB,'-s',S,*args],capture_output=True,text=True,timeout=timeout)
 with (O/'semantic-adb.jsonl').open('a') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 return p
def shell(s):return call(['shell',s])
assert not (O/'monitor.started').exists();assert not shell("ps -A | grep -E 'lift-host|pad-input|pad-absent' || true").stdout.strip()
(O/'monitor.started').write_text(datetime.datetime.now(datetime.timezone.utc).isoformat())
env=dict(os.environ,T1966_DEADLINE_EPOCH=str(int(time.time()+1500)))
launcher=subprocess.Popen([sys.executable,str(W/'scripts/t2328/launch.py')],stdout=(O/'launch.stdout').open('w'),stderr=(O/'launch.stderr').open('w'),env=env)
start=time.monotonic();remote=None;pid=None;proof=[];last=None;failure=None
try:
 while not (O/'game-attempt.launched').exists():
  assert launcher.poll() is None,'Launcher exited: '+(O/'launch.stderr').read_text()
  assert time.monotonic()-start<180,'Launch timeout';time.sleep(2)
 remote=(O/'game-attempt.launched').read_text().strip();pid=shell('cat '+remote+'/guest.pid').stdout.strip()
 while not pid.isdigit():time.sleep(1);pid=shell('cat '+remote+'/guest.pid').stdout.strip()
 log=shell('head -c 10000 '+remote+'/startup.log').stdout;base=re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+)',log).group(1)
 reader=R/'out/t1984-witness-v2/semantic-reader';assert sha(reader)=='b12b3f923ab2e13c7d997a23d50fe2050a0476cd6764ca7a416105257fb21554'
 assert call(['push',str(reader),remote+'/semantic-reader']).returncode==0
 p=shell('chmod 755 '+remote+'/semantic-reader; sha256sum '+remote+'/semantic-reader');assert p.returncode==0 and p.stdout.split()[0]==sha(reader)
 deadline=time.monotonic()+800
 while time.monotonic()<deadline:
  p=shell(remote+'/semantic-reader '+pid+' '+base);row=dict(elapsed=time.monotonic()-start,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)
  with (O/'readings.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
  if p.returncode==0:
   x=json.loads(p.stdout);assert x['status']=='PASS_TYPED_RESTORATION' and x['logical_map']=='MapNOR01' and x['property_metadata_checked']
   assert x['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
   if last is not None:assert dict(x,monotonic=last['monotonic'])==last,'Typed state changed during stability'
   proof.append(x);last=x
   print('TYPED_PASS',len(proof),'elapsed',round(row['elapsed'],2),'map',x['logical_map'],'transform',x['transform_hex'],flush=True)
   if len(proof)==1:break
   time.sleep(32)
  else:
   if proof:raise RuntimeError('Typed restoration lost during stability: '+str(row))
   if shell('test -f '+remote+'/runner.complete && echo done || echo running').stdout.strip()=='done':raise RuntimeError('Guest stopped before typed restoration: '+str(row))
   print('WAIT_SEMANTIC rc='+str(p.returncode)+' elapsed='+str(round(row['elapsed'],2)),flush=True);time.sleep(5)
 assert len(proof)==1,'No typed restoration within bounded attempt'
 subprocess.run([sys.executable,str(W/'scripts/t2328/measure.py'),'t2328-af-variant','sample'],check=True)
 subprocess.run([sys.executable,str(W/'scripts/t2328/analyze.py'),str(O)],check=True)
 perf=shell('simpleperf report -i '+remote+'/cpu.perf --sort tid,symbol --percent-limit 0 --raw-period -n');assert perf.returncode==0; (O/'perf-raw.txt').write_text(perf.stdout)
 subprocess.run([sys.executable,str(W/'scripts/t2328/tops.py'),str(O)],check=True)
except Exception as error:failure=repr(error)
finally:
 if remote and pid and pid.isdigit():
  shell('echo '+('semantic_stability_complete' if failure is None else 'semantic_check_failed')+' > '+remote+'/stop-reason; kill -INT '+pid+' 2>/dev/null || true')
 try:launcher.wait(timeout=45)
 except subprocess.TimeoutExpired:failure=(failure or '')+' launcher did not finish after SIGINT'
 if remote:
  p=subprocess.run([sys.executable,str(W/'scripts/t2328/collect.py')],stdout=(O/'collect.stdout').open('w'),stderr=(O/'collect.stderr').open('w'),timeout=120)
  if p.returncode:failure=(failure or '')+' collector failed'
 status=dict(task='T2328',status='PASS_AF_THOR2_MEASURED' if failure is None else 'FAIL_TYPED_CHECK',failure=failure,readings=proof,stable_seconds=(proof[-1]['monotonic']-proof[0]['monotonic']) if len(proof)>1 else 0,binary=json.loads((O/'thor-manifest.json').read_text())['binary'],reader_sha256=sha(R/'out/t1984-witness-v2/semantic-reader'),remote=remote,pid=pid,scope='Same preserved F3 ELF/corpus/runtime; console save working copy; CROSS only. Read-only typed reader, no guest-state writes. Stability of logical map/reciprocal pawn-controller/24-byte restored transform; not graphics or performance.')
 (O/'result.json').write_text(json.dumps(status,indent=2)+'\n');print(status['status'],failure,flush=True)
if failure:sys.exit(1)
