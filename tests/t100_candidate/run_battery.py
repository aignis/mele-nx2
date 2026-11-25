#!/usr/bin/env python3
"""Run the established T84 five-seed protocol under an exclusive T100 reservation."""
from pathlib import Path
import sys,json,os,fcntl
root=Path(__file__).resolve().parents[2];original=root/'tests/t84_qemu/run.py';text=original.read_text();text=text.replace("'owner':'E2 T84'","'owner':'E1 T100','exclusive':True,'reason':'five-seed candidate validation; #636 keeps timeout/comparison gates exclusive'")
namespace={'__name__':'__main__','__file__':str(original)};sys.path.insert(0,str(original.parent));sys.argv=[str(original),*sys.argv[1:]]
try:exec(compile(text,str(original),'exec'),namespace)
finally:
 lock=namespace.get('lock');output=namespace.get('a')
 if lock is not None and not lock.closed:
  state=dict(owner=None,status='released',previous_owner='E1 T100',pid=None,exclusive=False,output=str(output.out) if output else None);lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush();os.fsync(lock.fileno())
  if output and output.out.exists():(output.out/'reservation-release.json').write_text(json.dumps(state,indent=2)+'\n')
  fcntl.flock(lock,fcntl.LOCK_UN);lock.close();print('T100_QEMU_RESERVATION_RELEASED',flush=True)
