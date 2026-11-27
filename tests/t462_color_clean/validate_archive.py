from pathlib import Path
import subprocess, hashlib, struct, json, tempfile, sys
b=Path(sys.argv[1] if len(sys.argv)>1 else '/home/icasula/e3-t462-color-clean')
lib=b/'libshadps4_videocore_sw2.a';base=Path('/home/icasula/e1-t408-nro40/libshadps4_videocore_sw2.a')
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def call(tool,*args):return subprocess.check_output([prefix+tool,*map(str,args)])
selected=sorted(f.name for f in b.glob('src__*.cpp.o.json'))
selected=[x[:-5] for x in selected]
tv=call('ar','tv',lib).decode();(b/'ar-tv.txt').write_text(tv)
assert not any(l.split()[-2]=='1970' for l in tv.splitlines() if l.split()[-1] in selected)
abi={}
critical={'pipeline_cache':'src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o','graphics_pipeline':'src__video_core__renderer_vulkan__vk_graphics_pipeline.cpp.o','serialization':'src__video_core__renderer_vulkan__vk_pipeline_serialization.cpp.o','export':'src__shader_recompiler__frontend__translate__export.cpp.o','spirv_emit_context':'src__shader_recompiler__backend__spirv__spirv_emit_context.cpp.o'}
for name,obj in critical.items():
 with tempfile.TemporaryDirectory() as tmp:
  raw=Path(tmp)/'abi';call('objcopy','--dump-section','.rodata.t462_abi_'+name+'='+str(raw),b/obj)
  abi[name]=struct.unpack('<QQ',raw.read_bytes())
 assert 'runtime_info_abi_sentinel' in call('nm',b/obj).decode(),obj
assert len(set(abi.values()))==1,abi
runtime_deps=[]
for obj in selected:
 deps=(b/obj).with_suffix('.d').read_text().replace('\\\n',' ').split()[1:]
 project=[x for x in deps if '/shader_recompiler/' in x or '/video_core/' in x]
 assert all(x.startswith(str(b/'tree')+'/') for x in project),(obj,project)
 hits=[x for x in deps if x.endswith('/shader_recompiler/runtime_info.h')]
 if hits:
  assert set(hits)=={str(b/'tree/shader_recompiler/runtime_info.h')},(obj,hits)
  runtime_deps.append(obj)
for obj in critical.values():assert obj in runtime_deps
nm=call('nm','-C',lib).decode();(b/'nm.txt').write_text(nm)
assert 'Shader::Optimization::SharedMemoryBarrierPass' in nm or 'SharedMemoryBarrierPass' in nm
assert 'Translator::ExportRenderTarget' in nm
export=(b/'tree/shader_recompiler/frontend/translate/export.cpp').read_text();assert 'runtime_info.fs_info.mrt_remap' in export
assert 'module-%04u.spv' not in (b/'tree/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text()
assert '0xcddb95e0' not in (b/'tree/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text()
unchanged=[]
for obj in call('ar','t',base).decode().splitlines():
 if obj not in selected:
  assert call('ar','p',base,obj)==call('ar','p',lib,obj),obj
  unchanged.append(obj)
report={'abi':abi,'rebuilt':len(selected),'runtime_info_deps':len(runtime_deps),'unchanged_members':len(unchanged),'critical_1970':0,'sha256':hashlib.sha256(lib.read_bytes()).hexdigest()}
(b/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
