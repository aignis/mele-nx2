#!/usr/bin/env python3
"""Exclusive retry after E1 has stopped; never edits E1 or its original FAIL."""
from pathlib import Path
import sys,json,os,fcntl
root=Path(__file__).resolve().parents[2];original=root/'tests/t84_qemu/run.py'
namespace={'__name__':'__main__','__file__':str(original)}
sys.path.insert(0,str(original.parent));sys.argv=[str(original),'--owner','E2 T110',*sys.argv[1:]]
try:exec(compile(original.read_text(),str(original),'exec'),namespace)
finally:
 lock=namespace.get('lock');args=namespace.get('a')
 if lock is not None and not lock.closed:
  lock.seek(0);before=json.load(lock)
  if before.get('owner')=='E2 T110' and before.get('pid')==os.getpid():
   state=dict(owner=None,status='released',previous_owner='E2 T110',pid=None,exclusive=False,next='E1 T100 remaining seeds',output=str(args.out))
   lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush();os.fsync(lock.fileno())
   (args.out/'reservation-release.json').write_text(json.dumps(dict(state,owner_verified=True),indent=2)+'\n')
  fcntl.flock(lock,fcntl.LOCK_UN);lock.close();print('T110_RESERVATION_RELEASED_TO_E1',flush=True)
