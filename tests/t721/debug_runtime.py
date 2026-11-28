#!/usr/bin/env python3
"""One bounded GDB capture of the real Vulkan command, without changing guest code."""
from pathlib import Path
import argparse,json,subprocess,os,signal,fcntl,socket,time
p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('output',type=Path);p.add_argument('--seconds',type=int,default=70);a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=False)
cmd=json.loads((a.reference/'command.json').read_text())['command']
sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();cmd=cmd[:1]+['-g',str(port)]+[v.replace(str(a.reference),str(out)) for v in cmd[1:]]
(out/'cache').mkdir();(out/'assets').symlink_to((a.reference/'assets').resolve(),target_is_directory=True);(out/'filelist.txt').write_bytes((a.reference/'filelist.txt').read_bytes())
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
try:
 with (out/'qemu.log').open('w') as log,(out/'backtrace.txt').open('w') as trace:
  proc=subprocess.Popen(cmd,cwd=out,stdout=log,stderr=log,start_new_session=True)
  gdb=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q','-batch',cmd[-1],'-ex','set pagination off','-ex','set print frame-arguments none','-ex','set print entry-values no','-ex','handle SIGINT stop print nopass','-ex',f'target remote :{port}','-ex','continue','-ex','info threads','-ex','thread apply all bt 24','-ex','printf "T721_STACKS_COMPLETE\\n"','-ex','detach']
  (out/'commands.json').write_text(json.dumps(dict(qemu=cmd,gdb=gdb),indent=2));debugger=subprocess.Popen(gdb,stdout=trace,stderr=trace,start_new_session=True)
  try:
   start=time.monotonic()
   while proc.poll() is None and debugger.poll() is None and time.monotonic()-start<a.seconds:time.sleep(.5)
   if proc.poll() is None and debugger.poll() is None:os.kill(proc.pid,signal.SIGINT)
   debugger.wait(timeout=60);trace.flush();os.fsync(trace.fileno())
   (out/'result.json').write_text(json.dumps(dict(gdb_rc=debugger.returncode,qemu_still_alive=proc.poll() is None,capture_seconds=time.monotonic()-start,complete='T721_STACKS_COMPLETE' in (out/'backtrace.txt').read_text(errors='replace')),indent=2))
   print((out/'result.json').read_text(),flush=True)
  finally:
   for child in [debugger,proc]:
    if child.poll() is None:os.killpg(child.pid,signal.SIGKILL)
    child.wait()
finally:fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
