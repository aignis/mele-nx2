from pathlib import Path
import subprocess,os
b=Path('/home/icasula/e3-t471-pc')
for sex in ['male','female']:
 d=b/sex;d.mkdir(exist_ok=True);(d/'userdata').mkdir(exist_ok=True)
 e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
 with (d/'run.log').open('w') as f:r=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/'+('selector-current' if sex=='male' else 'shepard-female')+'/manifest.json','0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=240)
 print(sex,r.returncode,flush=True)
