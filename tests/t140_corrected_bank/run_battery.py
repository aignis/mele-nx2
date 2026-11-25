#!/usr/bin/env python3
"""T135: run the T121 validated protocol unchanged; release only our reservation."""
from pathlib import Path
import sys,json,os,fcntl
root=Path(__file__).resolve().parents[2]
original=root/'tests/t84_qemu/run.py'
assert '--owner' in sys.argv and sys.argv[sys.argv.index('--owner')+1]=='E2 T140'
ns={'__name__':'__main__','__file__':str(original)}
sys.path.insert(0,str(original.parent));sys.argv=[str(original),*sys.argv[1:]]
try:exec(compile(original.read_text(),str(original),'exec'),ns)
finally:
 lock=ns.get('lock');args=ns.get('a')
 if lock is not None and not lock.closed:
  lock.seek(0);before=json.load(lock)
  if before.get('owner')=='E2 T140' and before.get('pid')==os.getpid():
   state=dict(owner=None,status='released',previous_owner='E2 T140',pid=None,exclusive=False,output=str(args.out))
   lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush();os.fsync(lock.fileno())
   (args.out/'reservation-release.json').write_text(json.dumps(state,indent=2)+'\n')
  fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
