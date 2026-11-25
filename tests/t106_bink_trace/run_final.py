from pathlib import Path
import os,subprocess,hashlib,json,sys
bank=Path(sys.argv[1]);results=[]
for k,manifest,target in [(1,'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'),(2,'/home/icasula/e3-t103-frames/2/manifest.json','0x56420000'),(3,'/home/icasula/e3-t103-frames/3/manifest.json','0x55c20000'),(1686,'/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json','0x56420000')]:
 p=bank/str(k);p.mkdir(exist_ok=True);(p/'user-data').mkdir(exist_ok=True);env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(p/'user-data'))
 with (p/'replay.log').open('w') as f:r=subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),manifest,target],cwd=p,env=env,stdout=f,stderr=f,timeout=120)
 item=dict(capture=k,returncode=r.returncode)
 if (p/'present-0.rgba').exists():
  b=(p/'present-0.rgba').read_bytes();item['sha256']=hashlib.sha256(b).hexdigest()
  if k==1686:
   old=Path('/home/icasula/e3-t77-bank-20261125a/stages-1686/present-0.rgba').read_bytes();item.update(changed_pixels=sum(b[i:i+4]!=old[i:i+4] for i in range(0,len(b),4)),max_delta=max(abs(x-y) for x,y in zip(b,old)))
 results.append(item);(bank/'runs.json').write_text(json.dumps(results,indent=2));print(item,flush=True)
