from pathlib import Path
import subprocess,json,sys,shutil
r=Path(__file__).resolve().parents[2];out=r/'out/t65/switch';out.mkdir(parents=True,exist_ok=True)
tree=out/'tree-final';shutil.copytree('/home/icasula/e3-t672-switch/tree',tree,dirs_exist_ok=True,symlinks=True,ignore=shutil.ignore_patterns('src'))
for f in (r/'renderer/switch_videocore/include').glob('*.h'):shutil.copyfile(f,tree/f.name)
jobs=json.loads((r/'tests/t672/evidence/switch-jobs.json').read_text());results=[]
for name,cmd in jobs:
 cmd=[x.replace('/home/icasula/e3-t672-switch/tree',str(tree)) for x in cmd]
 cmd=[x.replace(str(r/'renderer/switch_videocore/nro32/src/t8_guest_memory.h'),str(r/'renderer/switch_videocore/include/t8_guest_memory.h')) for x in cmd]
 cmd[cmd.index('-include')+1]=str(r/'renderer/switch_videocore/include/t8_guest_memory.h')
 cmd[1:1]=['-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),'-I'+str(r/'renderer/switch_videocore/abi')]
 cmd[cmd.index('-MF')+1]=str(out/(name+'.d'))
 rel='renderer/switch_videocore/'+('abi/backend.cpp' if name.startswith('backend') else 'nro32/src/video_core/renderer_vulkan/vk_rasterizer.cpp')
 cmd[cmd.index('-c')+1]=str(r/rel);cmd[cmd.index('-o')+1]=str(out/(name+'.o'))
 with (out/(name+'.log')).open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=log)
 print(name,p.returncode,flush=True);results.append({'name':name,'rc':p.returncode,'command':cmd});p.check_returncode()
(r/'tests/t65/evidence/switch.json').write_text(json.dumps(results,indent=2))
