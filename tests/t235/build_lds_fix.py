"""Reproduce T603's profile/pass-only PC build; preserves T593 trace ABI and inputs."""
from pathlib import Path
import json,re,subprocess,sys
r=Path(__file__).resolve().parents[2];base=Path('/home/icasula/e3-t593-trace-build2');out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
jobs=json.loads((base/'commands.json').read_text());build=[]
assert (r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text().count('.needs_lds_barriers = true,')==2
for key in ['pipeline_cache','rasterizer']:
 _,cmd,cwd=next(x for x in jobs if x[0]==key);cmd=list(cmd);s=(base/(key+'.cpp')).read_text()
 if key=='pipeline_cache':
  s,n=re.subn(r'\.needs_lds_barriers\s*=\s*[^,]+,','.needs_lds_barriers = true,',s);assert n==2
 elif len(sys.argv)>2 and sys.argv[2]=='translation-only':
  s='#include <cstdlib>\n'+s;s=s.replace('    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();','    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();\n    if(T235Trace::current==70){std::fflush(nullptr);std::_Exit(0);}')
 p=out/(key+'.cpp');p.write_text(s);cmd[cmd.index('-c')+1]=str(p);cmd[cmd.index('-o')+1]=str(out/(key+'.o'));build.append((key,cmd,cwd))
u=json.loads(Path('/home/icasula/e1-t427-pc-bank/uniform-jobs.json').read_text());_,cmd,cwd=next(x for x in u if x[0].endswith('/ir/passes/shared_memory_barrier_pass.cpp.o'));cmd=list(cmd);cmd[cmd.index('-c')+1]=str(r/'renderer/switch_videocore/patches/t106_shared_memory_barrier_pass.cpp');cmd[cmd.index('-o')+1]=str(out/'shared_memory_barrier_pass.o');build.append(('shared_memory_barrier_pass',cmd,cwd))
for name,cmd,cwd in build:
 with (out/(name+'.log')).open('w') as f:subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f,check=True)
_,link,cwd=jobs[-1];mapping={str(base/'pipeline_cache.o'):str(out/'pipeline_cache.o'),str(base/'rasterizer.o'):str(out/'rasterizer.o'),'/home/icasula/e1-t427-pc-bank/uniform-extra/shared_memory_barrier_pass.o':str(out/'shared_memory_barrier_pass.o')};link=[mapping.get(x,x) for x in link];link[link.index('-o')+1]=str(out/'replay')
with (out/'link.log').open('w') as f:subprocess.run(link,cwd=cwd,stdout=f,stderr=f,check=True)
(out/'commands.json').write_text(json.dumps(build+[['link',link,cwd]],indent=2))
print('PASS T603 profile + uniform LDS pass; no added copies/Finish/readbacks')
