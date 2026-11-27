from pathlib import Path
import subprocess,os,json
p=Path(__file__).resolve().parents[2];b=p/'bank/t445'
for i,c in enumerate(json.loads((b/'commands.json').read_text())):
 with (b/('build%d.log'%i)).open('w') as f:subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
for name,extra in [('control',{}),('positive',{'T445_L':'1'}),('negative',{'T445_L':'-1'}),('nostencil',{'AUDIT_SKIP_STENCIL':'-1'})]:
 d=b/('repeat-'+name);d.mkdir();(d/'userdata').mkdir()
 env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'),**extra)
 with (d/'run.log').open('w') as f:subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/shepard-female/manifest.json','0x56420000'],cwd=d,env=env,stdout=f,stderr=f,timeout=300,check=True)
