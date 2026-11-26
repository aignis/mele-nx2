import argparse,json,hashlib,subprocess,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args();a.output.mkdir(exist_ok=a.resume)
r=Path(__file__).resolve().parents[1];base=Path('/home/icasula/e2-t272-nro27/out/t272/library-final');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(base/'libshadps4_videocore_sw2.a')=='d17cba6b9ccb312c9c94efa9d3229c3f99d88f759cc6a59a6308c27808edb2bb'
m=json.loads((base/'manifest.json').read_text());flags=m['objects'][0]['command'];flags=flags[1:flags.index('-c')];flags=['-I'+str(r/'runtime/switch/source'),'-I'+str(r/'renderer/switch_videocore/diagnostics'),*flags]
rels=['buffer_cache/buffer.cpp','renderer_vulkan/vk_instance.cpp','texture_cache/image.cpp','texture_cache/tile_manager.cpp','renderer_vulkan/vk_shader_util.cpp','renderer_vulkan/vk_pipeline_cache.cpp']
receipts=[];objects=[]
def once(s,old,new):
 assert s.count(old)>=1,old
 return s.replace(old,new,1)
for rel in rels:
 candidates=[base/'overlay/src/video_core'/rel,Path('/home/icasula/e2-t180-nro18/out/t180/final-overlay/src/video_core')/rel,Path('/home/icasula/e2-t180-nro18/out/t180/overlay/src/video_core')/rel,Path('/home/icasula/e3-t5-f952-20261123/upstream/src/video_core')/rel]
 source=next(p for p in candidates if p.exists());s=source.read_text();s='#include "t276_memory_scope.h"\n'+s
 if rel.endswith('buffer_cache/buffer.cpp'):
  s=once(s,'    const bool with_bda =','    T276::Scope logical_request("UniqueBuffer",buffer_ci.size,1,-1,0,0,"unknown",t249_scheduler?t249_scheduler->CurrentTick():0);\n    const bool with_bda =')
  s=once(s,'                                            attempt, wait);','                                            attempt, wait);\n    logical_request.End(result);')
 elif rel.endswith('vk_instance.cpp'):
  s='#include "t276_vk_dispatch.h"\n'+s
  s=s.replace('    auto [device_result, dev] = physical_device.createDeviceUnique(device_chain.get());','    T276::Scope device_creation("Vulkan.device",0,0);\n    auto [device_result, dev] = physical_device.createDeviceUnique(device_chain.get());\n    device_creation.End(static_cast<int32_t>(device_result));')
  s=once(s,'    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);','    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);\n    T276::Install(VULKAN_HPP_DEFAULT_DISPATCHER);')
 elif rel.endswith('image.cpp'):
  s=once(s,'    VkResult result = vmaCreateImage','    T276::Origin memory_origin{"UniqueImage"};\n    VkResult result = vmaCreateImage')
 elif rel.endswith('tile_manager.cpp'):
  s=once(s,'    const auto result = vmaCreateBuffer','    T276::Origin memory_origin{"TileManager::GetScratchBuffer"};\n    const auto result = vmaCreateBuffer')
 elif rel.endswith('vk_presenter.cpp'):
  s=once(s,'    VkResult result = vmaCreateImage','    T276::Origin memory_origin{"Presenter::PrepareFrame"};\n    VkResult result = vmaCreateImage')
 elif rel.endswith('vk_shader_util.cpp'):
  s=once(s,'    if (!InitializeCompiler()) {','    T276::Scope cpu_compile("CPU.glslang",code.size());\n    if (!InitializeCompiler()) {')
  # Scope remains active across GPU module creation, whose dispatcher marks its own attempt.
  s=s.replace('    return CompileSPV(out_code, device);','    auto compiled=CompileSPV(out_code, device);\n    cpu_compile.End(compiled?0:-1);\n    return compiled;',1)
 elif rel.endswith('vk_pipeline_cache.cpp'):
  s=once(s,'    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);','    T276::Scope translation("CPU.TranslateProgram",code.size_bytes());\n    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);\n    translation.End(0);')
  s=once(s,'    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);','    T276::Scope emit("CPU.EmitSPIRV",0,0);\n    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);\n    emit.End(0,spv.size()*sizeof(u32),1);')
 dest=a.output/'overlay/src/video_core'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(s)
 member='src__video_core__'+rel.replace('/','__')+'.o';obj=a.output/member;c=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++',*flags,'-c',str(dest),'-o',str(obj)]
 with (a.output/(member+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 objects.append(obj);receipts.append(dict(source=str(dest),origin=str(source),source_sha256=sha(dest),object_sha256=sha(obj),command=c))
source=r/'renderer/switch_videocore/diagnostics/t276_vma_trace.cpp';obj=a.output/'t276_vma_trace.o';c=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++',*flags,'-c',str(source),'-o',str(obj)]
with (a.output/'vma-wrap.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
objects.append(obj);receipts.append(dict(source=str(source),source_sha256=sha(source),object_sha256=sha(obj),command=c))
lib=a.output/'libshadps4_videocore_sw2.a';shutil.copyfile(base/lib.name,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'r',str(lib),*map(str,objects)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
names=subprocess.check_output([ar,'t',str(base/lib.name)],text=True).splitlines();newnames=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert newnames==names+['t276_vma_trace.o']
changed=[n for n in names if subprocess.check_output([ar,'p',str(lib),n])!=subprocess.check_output([ar,'p',str(base/lib.name),n])];assert len(changed)==6
(a.output/'manifest.json').write_text(json.dumps(dict(base_archive_sha256=sha(base/lib.name),archive_sha256=sha(lib),changed_members=changed,added_members=['t276_vma_trace.o'],objects=receipts,headers={p.name:sha(p) for p in (r/'renderer/switch_videocore/diagnostics').glob('*.h')}),indent=2))
print('PASS library',sha(lib))
