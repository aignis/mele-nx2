"""Incremental PC bootstrap using local shadPS4 sources and its existing COFF build."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--request',type=Path);p.add_argument('--constant',type=Path);p.add_argument('--fixture',type=Path);a=p.parse_args()
u=a.upstream.resolve();b=u/'build';out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1];ninja=(b/'build.ninja').read_text()
lines=ninja.splitlines();index=next(i for i,l in enumerate(lines) if l.startswith('build ') and 'vk_instance.cpp.obj:' in l)
variables={}
for l in lines[index+1:]:
 if not l.startswith(' '):break
 if ' = ' in l:
  key,v=l.strip().split(' = ',1);variables[key]=v
compiler=Path('C:/Program Files/LLVM/bin/clang-cl.exe');libtool=compiler.with_name('llvm-lib.exe');linker=compiler.with_name('lld-link.exe')
source=(u/'src/video_core/renderer_vulkan/vk_instance.cpp').read_text(encoding='utf-8')
start=source.index('    if (enable_validation)',source.index('Instance::Instance(Frontend::WindowSDL&'))
end=source.index('\nInstance::~Instance()')
body=source[start:end].rstrip();assert body.endswith('}')
old='physical_devices{EnumeratePhysicalDevices(instance)} {}'
assert source.count(old)==1
source=source.replace(old,'physical_devices{EnumeratePhysicalDevices(instance)} {\n    const s32 physical_device_index = -1;\n'+body)
source=source.replace('    ImGui::Core::Shutdown(GetDevice());','    // Offscreen bootstrap owns no ImGui device state.')
(out/'vk_instance_offscreen.cpp').write_text(source,encoding='utf-8')
include=out/'include/video_core/texture_cache';include.mkdir(parents=True,exist_ok=True)
header=(u/'src/video_core/texture_cache/tile_manager.h').read_text(encoding='utf-8')
header=header.replace('    void TileImage(', '    void TileLinearBuffer(const Buffer* linear,const Buffer* out_buffer,const ImageInfo& info);\n\n    void TileImage(')
(include/'tile_manager.h').write_text(header,encoding='utf-8')
tile=(u/'src/video_core/texture_cache/tile_manager.cpp').read_text(encoding='utf-8')
start=tile.index('    TilingInfo params{};',tile.index('void TileManager::TileImage'))
end=tile.index('\n} // namespace VideoCore',start)
method=tile[start:end]
method=method.replace('params.num_mips = static_cast<u32>(buffer_copies.size());','params.num_mips = 1;')
a0=method.index('    const auto staging =');a1=method.index('    runtime.FlushBarriers();',a0)
method=method[:a0]+method[a1:]
method=method.replace('out_offset','0').replace('staging.buffer->Handle()','linear->Handle()').replace('staging.offset','0').replace('staging.buffer,','linear,')
tile=tile[:end]+'\nvoid TileManager::TileLinearBuffer(const Buffer* linear,const Buffer* out_buffer,const ImageInfo& info) {\n'+method+tile[end:]
(out/'tile_manager_offscreen.cpp').write_text(tile,encoding='utf-8')
flags='/I"'+str(out/'include')+'" '+' '.join(variables[x] for x in ('DEFINES','INCLUDES','FLAGS'))
objects=[]
for src in [out/'vk_instance_offscreen.cpp',out/'tile_manager_offscreen.cpp',root/'renderer/offscreen/bootstrap.cpp']:
 obj=out/(src.stem+'.obj');rsp=out/(src.stem+'.rsp');rsp.write_text(flags+' /c "'+str(src)+'" /Fo"'+str(obj)+'" /I"'+str(root/'renderer/offscreen')+'"',encoding='utf-8');subprocess.run([str(compiler),'@'+str(rsp)],cwd=b,check=True);objects.append(obj)
original=[p for p in (b/'CMakeFiles/shadps4.dir').rglob('*.obj') if p.name not in ('main.cpp.obj','vk_instance.cpp.obj','tile_manager.cpp.obj')]
rsp=out/'archive.rsp';rsp.write_text('/OUT:"'+str(out/'upstream.lib')+'"\n'+'\n'.join('"'+str(p)+'"' for p in original));subprocess.run([str(libtool),'@'+str(rsp)],check=True)
index=next(i for i,l in enumerate(lines) if l.startswith('build shadps4.exe:'))
linkvars={}
for l in lines[index+1:]:
 if not l.startswith(' '):break
 if ' = ' in l:
  k,v=l.strip().split(' = ',1);linkvars[k]=v
rsp=out/'link.rsp';rsp.write_text('/OUT:"'+str(out/'f32-offscreen.exe')+'" /SUBSYSTEM:CONSOLE /OPT:REF /OPT:ICF '+ ' '.join('"'+str(p)+'"' for p in objects)+' "'+str(out/'upstream.lib')+'" '+linkvars['LINK_LIBRARIES'])
subprocess.run([str(linker),'@'+str(rsp)],cwd=b,check=True)
(out/'provenance.json').write_text(json.dumps({'upstream':str(u),'commit':subprocess.check_output(['git','-C',str(u),'rev-parse','HEAD'],text=True).strip(),'dirty':subprocess.check_output(['git','-C',str(u),'status','--short'],text=True),'instance_source_sha256':hashlib.sha256((u/'src/video_core/renderer_vulkan/vk_instance.cpp').read_bytes()).hexdigest(),'tile_manager_source_sha256':hashlib.sha256((u/'src/video_core/texture_cache/tile_manager.cpp').read_bytes()).hexdigest(),'generated_tile_manager_sha256':hashlib.sha256((out/'tile_manager_offscreen.cpp').read_bytes()).hexdigest(),'mode':'incremental original objects, offscreen compute; not production vendoring','objects':[{'path':str(p.relative_to(b)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in original]},indent=2))
command=[str(out/'f32-offscreen.exe')]
if a.fixture:command += [str(a.fixture.resolve())]
if a.request:
 if not a.constant:raise RuntimeError('--constant required with --request')
 command += [str(a.request.resolve()),str(a.constant.resolve())]
subprocess.run(command,cwd=out,check=True)
