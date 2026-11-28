from pathlib import Path
import json,fcntl,subprocess,os
r=Path(__file__).resolve().parents[2];o=r/'out/t751'
with open('/home/icasula/qemu-bank.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock.seek(0);s=json.loads(lock.read());assert not s.get('exclusive')
 lock.seek(0);lock.truncate();json.dump(dict(owner='E3-T751',exclusive=True,pid=os.getpid()),lock);lock.flush()
 try:
  shader=o/'historical/baseline-1/trace/shader-ef9fd36c9c004d09f7ac3863010936e2.spv';assert shader.is_file()
  if not (o/'isolated/result.json').exists():subprocess.run(['python3',str(r/'tests/t751/isolate_lds.py'),str(o/'isolated'),str(shader)],check=True)
 finally:
  lock.seek(0);lock.truncate();json.dump(dict(owner=None,exclusive=False,status='released',previous_owner='E3-T751'),lock);lock.flush()
