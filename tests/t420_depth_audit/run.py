from pathlib import Path
import subprocess,os,sys
b=Path(__file__).parent
label=sys.argv[1];d=b/label;d.mkdir(exist_ok=True);(d/'userdata').mkdir(exist_ok=True)
e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
if len(sys.argv)>2:e['AUDIT_SKIP_STENCIL']=sys.argv[2]
with (d/'run.log').open('w') as f:r=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/shepard-female/manifest.json','0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=300)
print(label,r.returncode,flush=True)
