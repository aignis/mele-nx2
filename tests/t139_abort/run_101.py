from pathlib import Path
import sys,os,json,fcntl,hashlib
root=Path(__file__).resolve().parents[2];original=root/'tests/t84_qemu/run.py';source=original.read_text()
old="if not a.hang_at and not a.retry_failed_result and not a.fixture_only:assert len(seeds)>=5,'at least five seeds per variant'"
assert source.count(old)==1
source=source.replace(old,"assert seeds==[101] and a.variant=='T139-corrected101', 'DIAGNOSTIC_ONLY_SINGLE_SEED'")
out=Path('/home/icasula/e1-t139-corrected101');out.mkdir(exist_ok=False)
(out/'runner-scope.json').write_text(json.dumps(dict(scope='Single101 correction diagnostic; not a five-seed PASS',original_runner_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),executed_runner_sha256=hashlib.sha256(source.encode()).hexdigest(),only_protocol_change='Five-seed admission replaced by mandatory seed101 diagnostic; identical watchdog, progress, crash, CPU and IME criteria'),indent=2))
sys.argv=[str(original),'--owner','E1 T139','--build','/home/icasula/e1-t139-fixed-host/build.json','--out',str(out/'run'),'--variant','T139-corrected101','--seeds','101','--cpus','0,1,2,3,4,5','--native-threads','--budget','1800']
sys.path.insert(0,str(original.parent));ns=dict(__name__='__main__',__file__=str(original))
try:exec(compile(source,str(original),'exec'),ns)
finally:
 lock=ns.get('lock')
 if lock is not None and not lock.closed:
  lock.seek(0);before=json.load(lock)
  if before.get('owner')=='E1 T139' and before.get('pid')==os.getpid():
   state=dict(owner=None,status='released',previous_owner='E1 T139',pid=None,exclusive=False,output=str(out))
   lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush();os.fsync(lock.fileno());(out/'reservation-release.json').write_text(json.dumps(state,indent=2))
  fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
