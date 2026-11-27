from pathlib import Path
import json, shutil, subprocess, concurrent.futures, hashlib, sys
repo=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1] if len(sys.argv)>1 else '/home/icasula/e3-t462-color-clean')
out.mkdir(exist_ok=True); tree=out/'tree'; tree.mkdir(exist_ok=True)
old=json.loads(Path('/home/icasula/e3-t460-color/commands.json').read_text())
u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
# Each rebuild starts with a fresh snapshot; all project includes resolve here.
assert tree.resolve() == out.resolve()/'tree'
shutil.rmtree(tree)
shutil.copytree(u/'src',tree)
shutil.copytree(u.parent/'build/src/video_core/host_shaders/include/video_core/host_shaders',tree/'video_core/host_shaders',dirs_exist_ok=True)
overlay=Path('/home/icasula/e1-t448-all-in-one/overlay')
for layer in [overlay/'include', overlay/'src', repo/'renderer/switch_videocore/nro32/include', repo/'renderer/switch_videocore/nro32/src', Path('/home/icasula/e1-t408-nro40/include')]:
 shutil.copytree(layer,tree,dirs_exist_ok=True)
for layer in [repo/'runtime/switch/source',repo/'renderer/switch_videocore/diagnostics']:
 for f in layer.iterdir():
  if f.is_file() and f.suffix in ['.h','.inc','.cpp']: shutil.copy2(f,tree/f.name)
# The supplied overlay lacks the dirty-scanner ABI carried by NRO40/T460.
# Copy the exact previously resolved headers, without retaining historical -I paths.
legacy=Path('/home/icasula/e2-t135-combined/out/t135/overlay/include')
for rel in ['video_core/cache_storage.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h','video_core/texture_cache/texture_cache.h','video_core/texture_cache/image.h','t8_cache_identity.h']:
 shutil.copy2(legacy/rel,tree/rel)
for f in (repo/'renderer/switch_videocore/include').glob('*'):
 if f.is_file(): shutil.copy2(f,tree/f.name)
shutil.copy2(legacy.parent/'src/shader_recompiler/backend/spirv/emit_spirv_integer.cpp',tree/'shader_recompiler/backend/spirv/emit_spirv_integer.cpp')
# These four files carry the upstream-compatible shader fixes, not the separate vendored ABI.
patches=repo/'tests/t462_color_clean/switch-src'
for rel in ['shader_recompiler/runtime_info.h','shader_recompiler/frontend/translate/export.cpp','shader_recompiler/recompiler.cpp','shader_recompiler/ir/passes/shared_memory_barrier_pass.cpp']:
 shutil.copy2(patches/rel,tree/rel)
# Add the ABI marker to the Switch overlay implementation, preserving its shader patches.
f=tree/'shader_recompiler/backend/spirv/spirv_emit_context.cpp'
marker=(repo/'third_party/shadps4_shader/src/shader_recompiler/backend/spirv/spirv_emit_context.cpp').read_text().split('\n#include <cstddef>')[-1].replace('HwFragmentRuntimeInfo','FragmentRuntimeInfo')
f.write_text(f.read_text()+'\n#include <cstddef>'+marker)
abi='\n#include <cstddef>\n#include "shader_recompiler/runtime_info.h"\nextern "C" { extern const unsigned long long t462_abi_serialization[] = {offsetof(Shader::FragmentRuntimeInfo, color_buffers), sizeof(Shader::RuntimeInfo)}; }\n'
f=tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp';f.write_text(f.read_text()+abi+'\nextern \"C\" const unsigned long long runtime_info_abi_sentinel[2] __attribute__((weak, alias(\"t462_abi_serialization\")));\n')
# T471: rebuild all dependent TU from this one materialized tree.
shutil.copy2(repo/'renderer/switch_videocore/abi/backend.cpp',tree/'backend.cpp')
shutil.copy2(repo/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp',tree/'t8_diag_switches.cpp')
import sys
sys.path.insert(0,str(repo/'scripts'))
from t8_drain_overlay import generate
bridge=out/'drain-overlay'; bridge.mkdir(exist_ok=True)
for name in ['include','src']:
 link=bridge/name
 if not link.exists(): link.symlink_to(tree,target_is_directory=True)
generate(bridge,u)
f=tree/'video_core/amdgpu/liverpool.h'
f.write_text(f.read_text().replace('    void SubmitGfx(', '    bool IsOnGpuThread() const noexcept { return std::this_thread::get_id() == process_thread.get_id(); }\n    void SubmitGfx(',1))
from t419_eop_overlay import transform
f=tree/'video_core/amdgpu/liverpool.cpp'; f.write_text(transform(f.read_text()).replace('num_mapped_queues = std::max(num_mapped_queues, gnm_vqid + 1);','num_mapped_queues.store(std::max(num_mapped_queues.load(), gnm_vqid + 1),std::memory_order_release);'))

# Relocated diagnostic sources include the runtime headers from this same tree.
for f in tree.glob('*.cpp'):
 f.write_text(f.read_text().replace('"../../../runtime/switch/source/', '"'))
flags=[];skip=False
for x in old[0][1:old[0].index('-c')]:
 if skip: skip=False;continue
 if x=='-include':skip=True;flags+=['-include',str(tree/'t8_guest_memory.h')];continue
 if x.startswith('-I'):
  if '/externals/' in x or '/build/' in x or x.startswith('-I/opt/'): flags.append(x)
 else:flags.append(x)
(tree/'src').symlink_to('.', target_is_directory=True) if not (tree/'src').exists() else None
# Vulkan-Hpp and C headers must come from the same revision.
if (tree/'vulkan').exists(): shutil.rmtree(tree/'vulkan')
flags+=['-DXBYAK_DONT_USE_MMAP']
flags.insert(0,'-I'+str(tree))
flags.insert(0,'-I'+str(u/'externals/vulkan-headers/include'))
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';cc=old[0][0]
base=Path('/home/icasula/e1-t408-nro40/libshadps4_videocore_sw2.a')
members=subprocess.check_output([ar,'t',str(base)],text=True).splitlines()
selected=[m for m in members if m.startswith(('src__shader_recompiler__','src__video_core__renderer_vulkan__')) or m.startswith(('src__video_core__texture_cache__','src__video_core__buffer_cache__')) or 'liverpool.cpp.o' in m]
backend_member=next(m for m in members if m.endswith('backend.cpp.o') and not m.startswith('src__shader'))
selected += ['src__video_core__page_manager.cpp.o',backend_member,'t8_diag_switches.cpp.o','platform.o','src__video_core__cache_storage.cpp.o']
shutil.copy2(repo/'renderer/switch_videocore/platform.cpp',tree/'platform.cpp')
def build(m):
 src=tree/('backend.cpp' if m==backend_member else 'platform.cpp' if m=='platform.o' else '/'.join(m[:-2].split('__')[1:]) if m.startswith('src__') else m[:-2]);obj=out/m
 cmd=[cc,*flags,'-MD','-MF',str(obj.with_suffix('.d')),'-c',str(src),'-o',str(obj)]
 (out/(m+'.json')).write_text(json.dumps(cmd))
 with (out/(m+'.log')).open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=log)
 print(m,r.returncode,flush=True)
 return r.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(build,selected))
assert not any(results), 'Compilation failed; see individual logs'
lib=out/'libshadps4_videocore_sw2.a';shutil.copy2(base,lib)
subprocess.run([ar,'rU',str(lib),*[str(out/m) for m in selected]],check=True)
(out/'ar-tv.txt').write_text(subprocess.check_output([ar,'tv',str(lib)],text=True))
(out/'nm.txt').write_text(subprocess.check_output([cc.replace('g++','nm'),'-C',str(lib)],text=True))
print('SHA256',hashlib.sha256(lib.read_bytes()).hexdigest(),flush=True)
