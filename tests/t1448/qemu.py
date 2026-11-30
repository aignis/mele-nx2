"""T1448 (banco QEMU): reuse exact accepted no-SVE bank, no E1 unit-test repeat."""
from pathlib import Path
import subprocess,resource,signal,hashlib,json,sys,fcntl
O=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-prepared/qemu');O.mkdir(exist_ok=True)
P=O.parents[1]/'t1417-unwinder-nosve'; binary=P/'package-qemu-evidence/fatal-arm64'
SYS=Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot')
sys.path.insert(0,str(P/'tests/t1417/suite'));from read_blackbox import read
lock=Path('/home/icasula/qemu-bank.lock').open('r+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert not json.load(lock).get('owner')
def owner(v):lock.seek(0);lock.truncate();json.dump(v,lock);lock.flush()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
owner(dict(owner='E2 T1448 (banco QEMU)',pid=__import__('os').getpid()))
lib=P/'libgcc.a'; before=sha(lib); assert before=='8c0b9ef883abc9db134c03b50573abf2d509edc93b325978717736dcc087f8d0'
results=[]
try:
 for mode in ['vg_literal','vg_saved_regx','vg_saved_bregx','vg_saved_get','vg_absent_regx','vg_absent_bregx','vg_absent_get','exceptions']:
  path=O/(mode+'.bin');fatal=mode.startswith('vg_absent')
  cmd=['qemu-aarch64-static','-cpu','cortex-a72','-L',str(SYS),'-E','LD_LIBRARY_PATH='+str(SYS/'usr/lib/aarch64-linux-gnu'),str(binary),mode,str(path)]
  q=subprocess.run(cmd,capture_output=True,timeout=25,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
  (O/(mode+'.log')).write_bytes(q.stdout+q.stderr); assert q.returncode==(-signal.SIGABRT if fatal else 0),(mode,q.returncode)
  item=dict(mode=mode,rc=q.returncode)
  if fatal:
   data=Path(str(path)+'.runtime').read_bytes();assert len(data)==272 and int.from_bytes(data[264:272],'little')==1
   report=read(path);assert report['complete']; (O/(mode+'.blackbox.json')).write_text(json.dumps(report,indent=2))
   status=Path(str(path)+'.status').read_text();assert 'state=complete' in status and 'phase=before_exit' in status
   item.update(runtime_bytes=272,blackbox_complete=True,records=report['recovered_records'])
  results.append(item)
 assert sha(lib)==before
 (O/'result.json').write_text(json.dumps(dict(passed=True,cpu='cortex-a72',reused_test_binary=str(binary),test_binary_sha256=sha(binary),private_libgcc_sha256=before,production_object_not_modified=True,results=results,scope='Accepted no-SVE unwinder/dual-capture integration bank. Terminal runtime unit/ABI tests credited to E1, not repeated.'),indent=2)+'\n')
 print('QEMU PASS',len(results),'cases')
finally:owner(dict(owner=None,status='released',previous_owner='E2 T1448 (banco QEMU)'))
