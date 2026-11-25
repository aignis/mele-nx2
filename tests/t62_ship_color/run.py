
from pathlib import Path
import subprocess,os,json,hashlib,sys,time
root=Path(sys.argv[1]);base=Path('/home/icasula/e3-t5-f952-20261123');results=[]
for variant,binary in [('09',root/'native/replay-09'),('f952',Path('/home/icasula/e3-t8b-nodrain-native-20261123/native-replay'))]:
 for frame,target in [('001','0x55c20000'),('1686','0x56420000')]:
  dest=root/(variant+'-'+frame);dest.mkdir();(dest/'user-data').mkdir()
  manifest=base/('generic-'+frame+'-v1/manifest.json')
  cmd=['/usr/bin/xvfb-run','-a','-e',str(dest/'xvfb.log'),str(binary),str(manifest),target]
  env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(dest/'user-data'))
  start=time.monotonic()
  with (dest/'stdout.log').open('w') as o,(dest/'stderr.log').open('w') as e:
   run=subprocess.run(cmd,cwd=dest,env=env,stdout=o,stderr=e,timeout=240)
  rec=dict(variant=variant,frame=frame,command=cmd,exit=run.returncode,seconds=time.monotonic()-start,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),capture=json.loads(manifest.read_text())['sha256'])
  results.append(rec);(root/'replays.json').write_text(json.dumps(results,indent=2));print(variant,frame,run.returncode,flush=True)
  assert run.returncode==0
