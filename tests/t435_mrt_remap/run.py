from pathlib import Path
import subprocess,os,hashlib,json
b=Path(__file__).resolve().parents[2]/'bank/t435'
for name,scene in [('female','shepard-female'),('male','selector-current')]:
 d=b/name;d.mkdir();(d/'userdata').mkdir()
 env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
 with (d/'run.log').open('w') as f:r=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/'+scene+'/manifest.json','0x56420000'],cwd=d,env=env,stdout=f,stderr=f,timeout=300)
 result={'scene':scene,'returncode':r.returncode}
 if (d/'present-0.rgba').exists():
  raw=(d/'present-0.rgba').read_bytes();ref=Path('/home/icasula/e3-t130-bank/renders')/scene/'present-0.rgba';rr=ref.read_bytes();result.update(sha=hashlib.sha256(raw).hexdigest(),changed_pixels=sum(raw[i:i+4]!=rr[i:i+4] for i in range(0,len(raw),4)))
 (d/'result.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
