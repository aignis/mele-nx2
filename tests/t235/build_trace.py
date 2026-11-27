"""Instrument actual f952 modules/stages/draws in a diagnostic-only PC replay."""
from pathlib import Path
import json,sys,subprocess,shutil,concurrent.futures
r=Path(__file__).resolve().parents[2];b=Path('/home/icasula/e1-t427-pc-bank');base=Path('/home/icasula/e3-t588-pc');out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
shutil.copytree(base/'include',out/'include');shutil.copyfile(r/'tests/t235/draw_trace.h',out/'include/t235_draw_trace.h')
commands=json.loads((base/'commands.json').read_text());jobs=[]
# Preserve all compiler, profile, ABI and native-format inputs. Instrumentation does
# not rewrite cache identities or blobs and changes no shader translator semantics.
for name in ['pipeline_cache','pipeline_serialization','cache_storage']:
 _,cmd,cwd=next(x for x in commands if x[0]==name);cmd=list(cmd);cmd=[x.replace(str(base/'include'),str(out/'include')) for x in cmd]
 source=Path(cmd[cmd.index('-c')+1]);text=source.read_text()
 if name=='pipeline_cache':
  text='#include "t235_draw_trace.h"\n'+text
  old='        program->AddPermut(module, std::move(spec));\n        return std::make_tuple';new='        program->AddPermut(module, std::move(spec));\n        T235Trace::Stage(module,program->info,program->modules[0].spec,params.code,params.user_data);\n        return std::make_tuple';assert text.count(old) in (1,2);text=text.replace(old,new)
  old='    return std::make_tuple(&program->info, module,\n                           program->modules[perm_idx].spec.fetch_shader_data, perm_hash);';new='    T235Trace::Stage(module,program->info,program->modules[perm_idx].spec,params.code,params.user_data);\n'+old;assert text.count(old) in (1,2);text=text.replace(old,new)
 dest=out/(name+'.cpp');dest.write_text(text);cmd[cmd.index('-c')+1]=str(dest);cmd[cmd.index('-o')+1]=str(out/(name+'.o'));jobs.append((name,cmd,cwd))
uniform=json.loads((b/'uniform-jobs.json').read_text())
for name,relative in [('rasterizer','video_core/renderer_vulkan/vk_rasterizer.cpp'),('shader_util','video_core/renderer_vulkan/vk_shader_util.cpp')]:
 candidates=[x for x in uniform if x[0].endswith('/'+relative+'.o')];_,cmd,cwd=candidates[0] if candidates else next(x for x in uniform if x[0].endswith('/video_core/renderer_vulkan/vk_pipeline_cache.cpp.o'));cmd=list(cmd);
 if not candidates:cmd[cmd.index('-c')+1]='/home/icasula/e3-t5-f952-20261123/upstream/src/'+relative
 cmd=[x.replace(str(b/'pc-include'),str(out/'include')) for x in cmd];cmd[1:1]=['-I'+str(out/'include')]
 text=Path(cmd[cmd.index('-c')+1]).read_text();text='#include "t235_draw_trace.h"\n'+text
 if name=='shader_util':
  old='    return module;';assert text.count(old)==1;text=text.replace(old,'    T235Trace::Module(module,code);\n'+old)
 else:
  import re
  text,n=re.subn(r'(void Rasterizer::(Draw|DrawIndirect|DispatchDirect|DispatchIndirect)\([^{}]*\) \{)',lambda m:m[0]+'\n    T235Trace::Scope trace_scope{"'+m[2]+'",liverpool->regs};',text);assert n in (4,8),n
  old='    if (is_indexed) {\n        buffer_cache.BindIndexBuffer(index_offset, buffer_barriers);'
  new='    if (is_indexed) {\n        const auto& r=liverpool->regs;auto width=r.index_buffer_type.index_type==AmdGpu::IndexType::Index16?2u:4u;T235Trace::Resource("index",0,0,r.index_base_address.Address<VAddr>()+uint64_t(index_offset)*width,uint64_t(r.num_indices)*width);\n        buffer_cache.BindIndexBuffer(index_offset, buffer_barriers);';text=text.replace(old,new)
  old='    const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();'
  # Indirect arguments are recorded where their address/extent is known.
  marker='    const auto& [buffer, base] =\n        buffer_cache.ObtainBuffer(arg_address + offset, stride * max_count, false);'
  text=text.replace(marker,'    T235Trace::Resource("indirect",0,0,arg_address+offset,uint64_t(stride)*max_count);if(count_address)T235Trace::Resource("indirect_count",0,0,count_address,4);\n'+marker)
 dest=out/(name+'.cpp');dest.write_text(text);cmd[cmd.index('-c')+1]=str(dest);cmd[cmd.index('-o')+1]=str(out/(name+'.o'));jobs.append((name,cmd,cwd))
def go(job):
 name,cmd,cwd=job
 with (out/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f)
 assert p.returncode==0,name
 return name
print(list(concurrent.futures.ThreadPoolExecutor(3).map(go,jobs)),flush=True)
_,link,cwd=commands[-1];mapping={str(base/(name+'.o')):str(out/(name+'.o')) for name,_,_ in jobs};mapping[str(b/'uniform-extra/rasterizer.o')]=str(out/'rasterizer.o')
# Shader util is an ordinary coherent object in the existing link.
link=[str(out/'shader_util.o') if x.endswith('/src/video_core/renderer_vulkan/vk_shader_util.cpp.o') else mapping.get(x,x) for x in link];link[link.index('-o')+1]=str(out/'replay')
with (out/'link.log').open('w') as f:subprocess.run(link,cwd=cwd,stdout=f,stderr=f,check=True)
(out/'commands.json').write_text(json.dumps(jobs+[['link',link,cwd]],indent=2))
