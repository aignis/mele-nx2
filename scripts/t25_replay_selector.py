#!/usr/bin/env python3
"""Locate selector state in an existing ME1FRAME via the identified legacy PC ABI bank.
This is scene evidence, not an assertion that the binary matches candidate 09.
The lowest numbered present is the initial capture replay; later presents are bank controls.
"""
import argparse,hashlib,json,os,signal,struct,subprocess,time,shutil
from pathlib import Path

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for chunk in iter(lambda:stream.read(8<<20),b''):h.update(chunk)
 return h.hexdigest()
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
 parser.add_argument('--binary',type=Path,default=Path.home()/'e3-t8b-nodrain-native-20261123/native-replay')
 parser.add_argument('--target',type=lambda s:int(s,0),default=0x56420000)
 args=parser.parse_args();root=args.output.resolve()
 assert str(root).startswith(str(Path.home())+'/') and not root.exists()
 root.mkdir();(root/'user-data').mkdir()
 with args.capture.open('rb') as stream:header=stream.read(24)
 magic0,magic1,version,submits,ranges,reserved=struct.unpack('<6I',header)
 assert (magic0,magic1,version,reserved)==(0x4631454d,0x454d4152,1,0)
 manifest=dict(capture=str(args.capture.resolve()),presentation=dict(width=1920,height=1080,pitch=1920,pixel_format=0x80000000))
 (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 env=dict(os.environ,XDG_DATA_HOME=str(root/'user-data'),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1')
 command=['xvfb-run','-a','-e',str(root/'xvfb.log'),str(args.binary),str(root/'manifest.json'),hex(args.target)]
 identity=dict(binary=str(args.binary),binary_sha256=sha(args.binary),capture_sha256=sha(args.capture),capture_bytes=args.capture.stat().st_size,submits=submits,ranges=ranges,command=command,target=args.target,candidate09_parity_verified=False)
 (root/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
 started=time.monotonic();timed_out=False
 with (root/'stdout.log').open('w') as stdout,(root/'stderr.log').open('w') as stderr:
  process=subprocess.Popen(command,cwd=root,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
  try:process.wait(timeout=120)
  except subprocess.TimeoutExpired:
   timed_out=True;os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=10)
 identity.update(exit_code=process.returncode,timed_out=timed_out,elapsed_seconds=time.monotonic()-started)
 images=sorted(root.glob('present-*.png'),key=lambda path:int(path.stem.split('-')[-1]))
 first=images[0] if images else None
 if first:
  identity['first_present_file']=first.name;identity['first_present_sha256']=sha(first)
 (root/'result.json').write_text(json.dumps(identity,indent=2)+'\n');print(json.dumps(identity,indent=2))
 return 0 if process.returncode==0 and first is not None else 1
if __name__=='__main__':raise SystemExit(main())
