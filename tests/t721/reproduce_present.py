#!/usr/bin/env python3
"""Reproduce preserved T721 binary in an isolated output, optionally capturing PM4 inputs."""
from pathlib import Path
import argparse,json,subprocess,os,time,signal,fcntl
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--dump',action='store_true');p.add_argument('--binary',type=Path);p.add_argument('--last-file',default='present-1.json');a=p.parse_args()
ref=Path('/home/icasula/e2-t721-pc-runtime/out/t721/run-real-07');out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
cmd=[v.replace(str(ref),str(out)) for v in json.loads((ref/'command.json').read_text())['command']]
(out/'cache').mkdir();(out/'assets').symlink_to((ref/'assets').resolve(),target_is_directory=True);(out/'filelist.txt').write_bytes((ref/'filelist.txt').read_bytes())
if a.dump:
 (out/'jobdump').mkdir();cmd[-1:-1]=['-E','ME1_JOBDUMP_DIR='+str(out/'jobdump')]
if a.binary:cmd[-1]=str(a.binary.resolve())
(out/'command.json').write_text(json.dumps(cmd,indent=2))
with open('/home/icasula/qemu-bank.lock','a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 with (out/'qemu.log').open('w') as log:
  proc=subprocess.Popen(cmd,cwd=out,stdout=log,stderr=log,start_new_session=True);start=time.monotonic()
  try:
   while proc.poll() is None and time.monotonic()-start<180:
    if (out/a.last_file).exists():break
    time.sleep(.5)
  finally:
   if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
 (out/'result.json').write_text(json.dumps(dict(rc=proc.returncode,seconds=time.monotonic()-start,presents=[x.name for x in out.glob('present-*.json')]),indent=2))
 print((out/'result.json').read_text())
