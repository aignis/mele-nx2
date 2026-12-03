from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2632');d=O/'layout';d.mkdir(exist_ok=True)
s=d/'sizes.cpp';s.write_text('#include "video_core/renderer_vulkan/vk_pipeline_common.h"\nextern "C" { char r3_pipeline_size[sizeof(Vulkan::Pipeline)]; char r3_plan_size[sizeof(Vulkan::Pipeline::BindingPlan)]; char r3_optional_size[sizeof(std::optional<Vulkan::Pipeline::BindingPlan>)]; }\n')
r=json.loads((O/'recipe.json').read_text());cmd=next(x['command']for x in r['units']if 'vk_pipeline_common.cpp.o'==x['unit'].split('__')[-1]).copy()
for flag in ['-MF']:
 i=cmd.index(flag);del cmd[i:i+2]
if '-MD'in cmd:cmd.remove('-MD')
cmd[cmd.index('-c')+1]=str(s);cmd[cmd.index('-o')+1]=str(d/'sizes.o')
p=subprocess.run(cmd,capture_output=True,text=True);(d/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-S',str(d/'sizes.o')],text=True);sizes={l.split()[-1]:int(l.split()[1],16)for l in nm.splitlines()if l.split()[-1].startswith('r3_')}
(d/'result.json').write_text(json.dumps(dict(command=cmd,sizes=sizes,source_sha256=hashlib.sha256(s.read_bytes()).hexdigest()),indent=2)+'\n');print(sizes)
