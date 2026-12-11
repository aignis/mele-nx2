from pathlib import Path
import json,subprocess,os,time,hashlib
b=Path('/home/icasula/e3-t171-bank');m=Path('/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json');rows=[];(b/'userdata').mkdir(exist_ok=True)
for n in [1,2]:
 d=b/f'boot{n}';d.mkdir(exist_ok=True);env=dict(os.environ,ME1_T8_CACHE_DIR=str(b/'shared-cache'),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(b/'userdata'))
 start=time.monotonic()
 with (d/'run.log').open('w') as f:p=subprocess.run(['xvfb-run','-a',str(b/'replay'),str(m),'0x56420000'],cwd=d,env=env,stdout=f,stderr=f,timeout=240)
 row=dict(boot=n,rc=p.returncode,wall_s=time.monotonic()-start,exe_sha256=hashlib.file_digest((b/'replay').open('rb'),'sha256').hexdigest());rows.append(row);print(row,flush=True)
 assert p.returncode==0
(b/'boots.json').write_text(json.dumps(rows,indent=2))
