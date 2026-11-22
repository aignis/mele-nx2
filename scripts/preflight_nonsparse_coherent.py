"""Compile-only old BufferCache closure with one source revision; never link modern COFF."""
import argparse,hashlib,json,re,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--domain-bits',type=int,choices=[32,40],default=32);p.add_argument('--source',type=Path,required=True);p.add_argument('--historical-flags',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
s=a.source.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
# One domain declaration is seen by cache and every shader consumer in this build.
header=(s/'src/video_core/buffer_cache/buffer_cache.h').read_text()
header=header.replace('CACHING_NUMPAGES = u64{1} << (40 - CACHING_PAGEBITS)',f'CACHING_NUMPAGES = u64{{1}} << ({a.domain_bits} - CACHING_PAGEBITS)')
header=header.replace('AddressSpaceBits = 40',f'AddressSpaceBits = {a.domain_bits}')
target=out/'include/video_core/buffer_cache/buffer_cache.h';target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(header.encode())
# Generate the old shaders with the old template and recursive include rule.
shaders=s/'src/video_core/host_shaders';template=(shaders/'source_shader.h.in').read_text()
def expand(path):
 text=path.read_text()
 return re.sub(r'\n#include +"([^"]+)"',lambda m:'\n'+expand(path.parent/m[1]),text)
for shader in shaders.rglob('*'):
 if not shader.is_file() or shader.suffix not in ['.comp','.frag','.vert']:continue
 rel=shader.relative_to(shaders);name=shader.name.replace('.','_').upper()
 dest=out/'include/video_core/host_shaders'/rel.with_name(rel.name.replace('.','_')+'.h');dest.parent.mkdir(parents=True,exist_ok=True)
 dest.write_bytes(template.replace('@CONTENTS_NAME@',name).replace('@CONTENTS@',expand(shader)).encode())
flags=a.historical_flags.read_text();flags=flags[:flags.index(' /c ')]
# Remove every modern internal source/generated-header include. Keep external dependencies explicit.
flags=re.sub(r'^/I"[^"]+"\s*','',flags)
flags=re.sub(r'-IC:\\src\\shadPS4(?:\\src|\\build\\src[^ ]*|\\build\\shadnet_proto_gen|\\build\\_cmrc\\include)?(?=\s|$)','',flags,flags=re.I)
flags='/I"'+str(out/'include')+'" /I"'+str(s/'src')+'" /I"'+str(s)+'" '+flags+' /Zs /showIncludes'
units=['video_core/buffer_cache/buffer.cpp','video_core/buffer_cache/buffer_cache.cpp','video_core/buffer_cache/fault_manager.cpp','video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_rasterizer.cpp','video_core/renderer_vulkan/vk_compute_pipeline.cpp','shader_recompiler/backend/spirv/spirv_emit_context.cpp','shader_recompiler/ir/passes/shader_info_collection_pass.cpp']
results=[]
for rel in units:
 src=s/'src'/rel;name=src.stem;rsp=out/(name+'.rsp');rsp.write_bytes((flags+' /c "'+str(src)+'"').encode())
 cmd=['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(rsp)];started=time.perf_counter();proc=subprocess.run(cmd,cwd=out,capture_output=True,text=True,timeout=120);text=proc.stdout+proc.stderr;(out/(name+'.txt')).write_text(text)
 mixed=bool(re.search(r'Note: including file:.*C:[/\\]src[/\\]shadPS4[/\\]src[/\\]',text,re.I))
 errors=[x for x in text.splitlines() if 'error:' in x][:6]
 results.append(dict(source=rel,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),command=cmd,response_sha256=hashlib.sha256(rsp.read_bytes()).hexdigest(),exit=proc.returncode,modern_internal_headers=mixed,seconds=time.perf_counter()-started,errors=errors))
 (out/'results.json').write_text(json.dumps(results,indent=2));print(rel,'exit',proc.returncode,'mixed',mixed,'errors',errors[:1],flush=True)
