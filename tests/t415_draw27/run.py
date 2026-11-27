from pathlib import Path
import subprocess,os,json,hashlib,collections
b=Path(__file__).parent
ref=(b.parent/'baseline-female/present-0.rgba').read_bytes()
for name,vars in [('normal2',{}),('swap2',{'T415_SWAP':'1'}),('noclip2',{'T415_NOCLIP':'1'})]:
 d=b/name;d.mkdir();(d/'userdata').mkdir()
 e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'),**vars)
 with (d/'run.log').open('w') as f:r=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/shepard-female/manifest.json','0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=300)
 result={'name':name,'returncode':r.returncode}
 if (d/'present-0.rgba').exists():
  raw=(d/'present-0.rgba').read_bytes();result.update(sha=hashlib.sha256(raw).hexdigest(),changed_pixels=sum(raw[i:i+4]!=ref[i:i+4] for i in range(0,len(raw),4)))
 for draw in [26,27,28,34,35,46,70]:
  f=d/('draw-%04d-stencil.bin'%draw)
  if f.exists():result['stencil%d'%draw]=dict(collections.Counter(f.read_bytes()))
 (d/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
