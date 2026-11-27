"""Build diagnostic per-operation GPU image readbacks from the preserved T593 binary."""
from pathlib import Path
import json,subprocess,sys
r=Path(__file__).resolve().parent
base=Path('/home/icasula/e3-t593-trace-build2');out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
jobs=json.loads((base/'commands.json').read_text());_,cmd,cwd=next(j for j in jobs if j[0]=='rasterizer');cmd=list(cmd)
s=(base/'rasterizer.cpp').read_text()
helper=(r/'gpu_probe.inc').read_text()
s=s.replace('namespace Vulkan {','namespace Vulkan {\n'+helper)
# Capture after all binding/upload work, before the draw, and after the draw.
marker='    pipeline->BindResources(set_writes, buffer_barriers, push_data);'
s=s.replace(marker,'    T603Buffers(instance,scheduler,buffer_infos);\n    T235Trace::Blob("push",0,&push_data,sizeof(push_data));\n    for(auto id:bound_images) T603Image(instance,scheduler,texture_cache.GetImage(id),"pre");\n'+marker)
s=s.replace('    ResetBindings();','    for(auto id:bound_images) T603Image(instance,scheduler,texture_cache.GetImage(id),"post");\n    ResetBindings();')
(out/'rasterizer.cpp').write_text(s);cmd[cmd.index('-c')+1]=str(out/'rasterizer.cpp');cmd[cmd.index('-o')+1]=str(out/'rasterizer.o')
with (out/'compile.log').open('w') as f:subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f,check=True)
_,link,cwd=jobs[-1];link=[str(out/'rasterizer.o') if x==str(base/'rasterizer.o') else x for x in link];link[link.index('-o')+1]=str(out/'replay')
with (out/'link.log').open('w') as f:subprocess.run(link,cwd=cwd,stdout=f,stderr=f,check=True)
(out/'commands.json').write_text(json.dumps([['rasterizer',cmd,cwd],['link',link,cwd]],indent=2))
