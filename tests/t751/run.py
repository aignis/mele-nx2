#!/usr/bin/env python3
from pathlib import Path
import os,json,fcntl,time,subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t751';lockpath=Path('/home/icasula/qemu-bank.lock')
while True:
 with lockpath.open('a+') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:time.sleep(10);continue
  lock.seek(0);text=lock.read()
  state=json.loads(text) if text.strip() else {}
  if state.get('exclusive') and state.get('owner') not in [None,'E3-T751']:
   fcntl.flock(lock,fcntl.LOCK_UN);time.sleep(10);continue
  lock.seek(0);lock.truncate();json.dump(dict(owner='E3-T751',exclusive=True,pid=os.getpid()),lock);lock.flush()
  try:
   for name,binary in [('baseline',out/'build/lift-host'),('candidate',out/'candidate/lift-host'),('repeat',out/'candidate/lift-host')]:
    dest=out/(name+'-run')
    if (dest/'result.json').exists():continue
    subprocess.run(['python3',str(r/'tests/t751/capture_run.py'),str(dest),'--binary',str(binary),'--last-file','present-4.json'],check=True)
   if not (out/'historical/result.json').exists():subprocess.run(['python3',str(r/'tests/t751/run_historical.py'),str(out/'historical-build/replay'),str(out/'historical')],check=True)
  finally:
   lock.seek(0);lock.truncate();json.dump(dict(owner=None,exclusive=False,status='released',previous_owner='E3-T751'),lock);lock.flush()
  break
