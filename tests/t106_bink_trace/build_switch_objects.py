from pathlib import Path
import subprocess,json,sys,concurrent.futures
root=Path(sys.argv[1]);old=Path('/home/icasula/e3-t8-videocore-20261123');config=json.loads((old/'toolchain-flags.json').read_text());flags=[x.replace(str(old),str(root)) for x in config['flags']];flags=['-O2' if x=='-O0' else x for x in flags];flags+=['-D__SWITCH2__','-include',str(root/'include/t8_guest_memory.h')];results=[]
sources=['video_core/renderer_vulkan/vk_rasterizer.cpp','video_core/renderer_vulkan/vk_pipeline_cache.cpp','shader_recompiler/backend/spirv/emit_spirv_integer.cpp','shader_recompiler/ir/passes/shared_memory_barrier_pass.cpp']
def build(rel):
 source=root/'src'/rel;name=source.stem;cmd=[config['cc'],*flags,'-c',str(source),'-o',str(root/(name+'.o'))]
 with (root/(name+'.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=f)
 return dict(source=rel,exit=r.returncode,command=cmd)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for item in pool.map(build,sources):results.append(item);print(item['source'],item['exit'],flush=True)
(root/'cross-build.json').write_text(json.dumps(results,indent=2));assert all(x['exit']==0 for x in results)
