"""Compile original video_core interfaces with devkitA64; report dependencies, no shims.
Run under WSL. Reuses include roots of the upstream build; never changes upstream.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
u=a.upstream.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
lines=(u/'build/build.ninja').read_text().splitlines();i=next(i for i,l in enumerate(lines) if l.startswith('build ') and 'vk_instance.cpp.obj:' in l)
includes=next(l.split(' = ',1)[1] for l in lines[i:i+8] if l.strip().startswith('INCLUDES ='))
def unix(s):
 s=s.replace(chr(92),'/');return '/mnt/'+s[0].lower()+s[2:] if len(s)>2 and s[1]==':' else s
inc=[]
for v in includes.split():
 v=re.sub(r'^(-I|-imsvc)','',v);inc+=['-I'+unix(v)]
# Vulkan-Hpp is header-only; OunceVK's package provides C headers only.
hpp=Path('/mnt/c/VulkanSDK/1.4.363.0/Include')
flags=['-std=gnu++23','-O0','-fsyntax-only','-D__SWITCH__','-DNDEBUG','-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-Wno-attributes','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-I'+str(hpp),*inc]
results=[]
for rel in ['amdgpu/liverpool.cpp','renderer_vulkan/vk_rasterizer.cpp','renderer_vulkan/vk_scheduler.cpp','renderer_vulkan/vk_runtime.cpp','buffer_cache/buffer_cache.cpp','texture_cache/texture_cache.cpp','renderer_vulkan/vk_pipeline_cache.cpp']:
 src=u/'src/video_core'/rel;cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++',*flags,str(src)]
 proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
 log=out/(src.stem+'.txt');log.write_bytes(proc.stdout)
 results.append({'source':rel,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'command':cmd,'exit':proc.returncode,'log':str(log)})
 (out/'results.json').write_text(json.dumps(results,indent=2));print(rel,proc.returncode,flush=True)
