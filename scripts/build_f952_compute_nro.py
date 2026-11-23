"""Build the coherent compute-cache experiment with devkitA64, entirely under its worktree.
Run in WSL. Guest GCN and host GLSL translate on ARM64; no precompiled guest SPIR-V input.
"""
from pathlib import Path
import argparse,concurrent.futures,difflib,hashlib,json,os,re,shutil,subprocess,sys,time
from f952_compute_cache_overlay import generate
from f952_checked_source import CheckedSource, AUDIT
from f952_compute_overlay_checks import verify_effective
from f952_inline_srt_portable import body
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=3);p.add_argument('--compile-only',action='store_true');p.add_argument('--only');p.add_argument('--generate-only',action='store_true');a=p.parse_args()
r=Path(__file__).resolve().parents[1];s=r/'out/e3-nonsparse-source/coherent';o=a.out.resolve();assert r/'out' in o.parents;o.mkdir(parents=True,exist_ok=True);inc,generated=generate(r,s,o)
u=Path('/mnt/c/src/shadPS4');dev=Path('/opt/devkitpro');cc=dev/'devkitA64/bin/aarch64-none-elf-g++'
os.environ['DEVKITPRO']=str(dev)
os.environ['DEVKITA64']=str(dev/'devkitA64')
def save(path,text):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(str(text))
def winpath(x):x=x.replace('\\','/');return '/mnt/'+x[0].lower()+x[2:] if len(x)>2 and x[1]==':' else x
# Resolve a Windows-created worktree gitdir before asking native WSL Git.
gitdir=r/'.git'
if gitdir.is_file():
 gitdir=Path(winpath(gitdir.read_text().split('gitdir: ',1)[1].strip()))
 if not gitdir.is_absolute():gitdir=r/gitdir
source_revision=subprocess.check_output(['git','--git-dir='+str(gitdir),'--work-tree='+str(r),'rev-parse','HEAD'],text=True).strip()
# The source snapshots and historical flag records contain absolute Windows paths;
# convert only include roots. Internal includes always come from the frozen f952 tree.
oldflags=CheckedSource((r/'out/e3-nonsparse-domain32/buffer.rsp').read_text(encoding='utf-8-sig'));externals=[Path(winpath(x)) for x in re.findall(r'-imsvc([^ ]+)',oldflags)]
externals=[x for x in externals if x.is_dir()];assert not any(str(x).endswith('/shadPS4/src') for x in externals)
flags=['-std=gnu++23','-O2','-g0','-DNDEBUG','-D__SWITCH__','-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-DSPDLOG_FUNCTION=__func__','-DZYDIS_STATIC_BUILD','-DZYCORE_STATIC_BUILD','-ffunction-sections','-fdata-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-Wno-attributes']
includes=[inc,r/'renderer/offscreen',r/'out/e3-nonsparse-domain32/include',s/'src',s,*externals,u/'externals/glslang',u/'build/include',dev/'portlibs/switch2/include',dev/'libounce/include',dev/'libnx/include']
flags += ['-I'+str(x) for x in includes]
# Reuse the existing headless Instance/Scheduler and Vulkan platform code, but no SDL/ImGui,
# surface creation or dynamic-loader on Horizon. Unsupported surface calls fail explicitly.
window=CheckedSource((s/'src/sdl_window.h').read_text(encoding='utf-8-sig'));save(inc/'sdl_window.h','#pragma once\n#include "common/types.h"\nnamespace Frontend {\n'+body(window,'enum class WindowSystemType')+';\nclass WindowSDL;\n}\n')
# No event queue implementation is used by SET_SH_REG/DISPATCH_DIRECT. Preserve the
# public ABI declarations from f952 without importing its unused Asio timer backend.
eq=CheckedSource((s/'src/core/libraries/kernel/equeue.h').read_text(encoding='utf-8-sig'))
start=eq.index('namespace Libraries::Kernel {');end=eq.index('struct EqueueEvent {',start)
save(inc/'core/libraries/kernel/equeue.h','#pragma once\n#include "common/types.h"\n'+eq[start:end]+'\n} // namespace Libraries::Kernel\n')
x=CheckedSource((o/'vk_instance.cpp').read_text(encoding='utf-8-sig'));x=x.replace('#include "imgui/renderer/imgui_core.h"','');start=x.index('Instance::Instance(Frontend::WindowSDL&');end=x.index('\nInstance::~Instance()',start);x=x[:start]+x[end:];save(o/'vk_instance.cpp',x)
x=CheckedSource((o/'vk_scheduler.cpp').read_text(encoding='utf-8-sig')).replace('#include "imgui/renderer/texture_manager.h"','');save(o/'vk_scheduler.cpp',x)
# Object names are optional diagnostics; do not call an unavailable extension entry.
header=CheckedSource((s/'src/video_core/renderer_vulkan/vk_platform.h').read_text(encoding='utf-8-sig'))
header=header.replace('    const vk::DebugUtilsObjectNameInfoEXT name_info = {','    if(!VULKAN_HPP_DEFAULT_DISPATCHER.vkSetDebugUtilsObjectNameEXT)return;\n    const vk::DebugUtilsObjectNameInfoEXT name_info = {')
save(inc/'video_core/renderer_vulkan/vk_platform.h',header)

x=CheckedSource((o/'vk_platform.cpp').read_text(encoding='utf-8-sig'));x=x[x.index('#include <vector>'):];x='#include "f952_compute_validation.h"\n'+x
surface=body(x,'vk::SurfaceKHR CreateSurface(');x=x.replace(surface,'vk::SurfaceKHR CreateSurface(vk::Instance,const Frontend::WindowSDL&){throw std::runtime_error("surface outside headless compute cut");}')
start=x.index('    static vk::detail::DynamicLoader dl;');end=x.index('\n\n',start);x=x[:start]+'    VULKAN_HPP_DEFAULT_DISPATCHER.init(&vkGetInstanceProcAddr);'+x[end:]
x=x.replace('namespace Vulkan {','extern "C" VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetInstanceProcAddr(VkInstance,const char*);\nnamespace Vulkan {',1);save(o/'vk_platform.cpp',x)
# Header-only xxhash implementation in exactly one local unit. No PC libraries linked.
x=CheckedSource((r/'renderer/offscreen/f952_compute_platform.cpp').read_text(encoding='utf-8-sig'));x='#define XXH_STATIC_LINKING_ONLY\n#define XXH_IMPLEMENTATION\n#include <xxhash.h>\n'+x
x=x.replace('return std::filesystem::current_path().string();','return "sdmc:/";');save(o/'f952_compute_platform.cpp',x)
# A dedicated target build identity, tied to source inputs and compile settings.
compiler_version=subprocess.check_output([str(cc),'--version'],text=True)
save(o/'compiler-version.txt',compiler_version)
save(o/'build-environment.json',json.dumps({name:os.environ[name] for name in ['DEVKITPRO','DEVKITA64']},indent=2))
inputs=[*sorted((r/'renderer/offscreen').glob('f952_compute*')),r/'renderer/offscreen/guest_memory.h',r/'renderer/replay/sha256.h',Path(__file__),r/'scripts/f952_compute_cache_overlay.py',r/'scripts/f952_checked_source.py',r/'scripts/f952_compute_overlay_checks.py',r/'scripts/f952_inline_srt_portable.py',r/'out/e3-nonsparse-source/source-manifest.json',u/'externals/sirit/src/CMakeLists.txt',u/'externals/spdlog/CMakeLists.txt',u/'externals/glslang/glslang/CMakeLists.txt',u/'externals/glslang/SPIRV/CMakeLists.txt']
h=hashlib.sha256(json.dumps(flags).encode())
for item in inputs:h.update((str(item.relative_to(r)) if item.is_relative_to(r) else 'external/'+str(item.relative_to(u))).encode()+b'\0'+hashlib.sha256(item.read_bytes()).digest())
identity='E3-F952-CACHE-ARM-v1-'+h.hexdigest()[:16];save(inc/'e3_cache_build_id.h','#define E3_CACHE_BUILD_ID "'+identity+'"\n')
x=CheckedSource((r/'renderer/offscreen/f952_compute_cache_probe.cpp').read_text(encoding='utf-8-sig'));x='#include "e3_cache_build_id.h"\n'+x;x=x.replace('build=E3-F952-CACHE-WIP-v1','build='+'%s').replace('GC=0 live_CPU_mutation=0\\n");','GC=0 live_CPU_mutation=0 host_arch=ARM64\\n",E3_CACHE_BUILD_ID);');
# A nonce binds the close record to this execution; an old marker cannot prove closure.
x=x.replace('    auto cs = req.cs();','    auto cs = req.cs();\n    req.r.f.close();if(req.r.f.fail())throw std::runtime_error("request close failed");')
x=x.replace('      Vulkan::Scheduler scheduler(instance);','      const auto queue_properties=instance.GetPhysicalDevice().getQueueFamilyProperties();\n      const auto queue_family=instance.GetGraphicsQueueFamilyIndex();\n      if(queue_family>=queue_properties.size()||!(queue_properties[queue_family].queueFlags & vk::QueueFlagBits::eCompute))throw std::runtime_error("selected queue lacks compute");\n      printf("QUEUE family=%u flags=0x%x\\n",queue_family,unsigned(queue_properties[queue_family].queueFlags));\n      Vulkan::Scheduler scheduler(instance);')
x=x.replace('  setvbuf(stdout, nullptr, _IONBF, 0);','  const unsigned long long e3_run_id=armGetSystemTick();\n  setvbuf(stdout, nullptr, _IONBF, 0);\n  printf("CACHE_RUN id=%llu build=%s\\n",e3_run_id,E3_CACHE_BUILD_ID);')
x=x.replace('    puts("CACHE_PASS");\n    fflush(stdout);\n    fflush(stderr);\n    return 0;','''    puts("CACHE_PASS");
    if(fflush(stdout)||fflush(stderr))throw std::runtime_error("log flush failed");
    const int stdout_closed=fclose(stdout);const int stderr_closed=fclose(stderr);
    if(stdout_closed||stderr_closed)return 4;
    FILE* marker=fopen("sdmc:/ME1-CACHE-F952-closed.tmp","w");if(!marker)return 4;
    fprintf(marker,"CACHE_CLOSE build=%s run=%llu backend_closed=1 stdout_closed=1 stderr_closed=1 backend_status=0 sd_unmount_pending=1\\n",E3_CACHE_BUILD_ID,e3_run_id);
    if(fclose(marker))return 4;
    if(rename("sdmc:/ME1-CACHE-F952-closed.tmp","sdmc:/ME1-CACHE-F952-closed.txt"))return 4;
    return fsdevUnmountDevice("sdmc")?4:0;''')
x=x.replace('      Vulkan::Scheduler scheduler(instance);','''      const auto caps=instance.GetPhysicalDevice().getFeatures2<vk::PhysicalDeviceFeatures2,vk::PhysicalDeviceVulkan12Features,vk::PhysicalDeviceVulkan13Features>();
      const auto c12=caps.get<vk::PhysicalDeviceVulkan12Features>();const auto c13=caps.get<vk::PhysicalDeviceVulkan13Features>();
      if(!c12.bufferDeviceAddress||!c12.timelineSemaphore||!c13.synchronization2)throw std::runtime_error("required compute feature absent");
      printf("CACHE_CAPS queried_bda=%u queried_timeline=%u queried_sync2=%u queried_subgroup_control=%u requested_subgroup=%u effective_subgroup_unobserved=1\\n",unsigned(c12.bufferDeviceAddress),unsigned(c12.timelineSemaphore),unsigned(c13.synchronization2),unsigned(c13.subgroupSizeControl),instance.IsSubgroupSize64Supported()?64u:0u);
      Vulkan::Scheduler scheduler(instance);''')
save(o/'f952_compute_cache_probe.cpp',x)
# Source the glslang closure from its own CMake source sets; no HLSL/optimizer selected.
gl=u/'externals/glslang';cm=CheckedSource((gl/'glslang/CMakeLists.txt').read_text(encoding='utf-8-sig'))
def cmset(text,name):
 block=re.search(r'set\('+re.escape(name)+r'\s+(.*?)\)',text,re.S).group(1)
 return [v for v in block.split() if v.endswith('.cpp')]
gls=[gl/'glslang'/v for name in ['GENERICCODEGEN_SOURCES','MACHINEINDEPENDENT_SOURCES','GLSLANG_SOURCES'] for v in cmset(cm,name)]
gls += [gl/'SPIRV'/v.replace('${CMAKE_CURRENT_SOURCE_DIR}/','') for v in cmset(CheckedSource((gl/'SPIRV/CMakeLists.txt').read_text(encoding='utf-8-sig')),'SPIRV_SOURCES')]
gls += [gl/'glslang/OSDependent/Unix/ossource.cpp']
source_units=[*sorted((s/'src/video_core/buffer_cache').glob('*.cpp')),*sorted((s/'src/video_core/texture_cache').glob('*.cpp')),*sorted((s/'src/video_core/renderer_vulkan').glob('*.cpp')),s/'src/video_core/page_manager.cpp',s/'src/video_core/amdgpu/liverpool.cpp']
exclude={'vk_presenter.cpp','vk_swapchain.cpp','vk_pipeline_serialization.cpp'}
source_units=[next((y for y in generated if y.name==x.name),x) for x in source_units if x.name not in exclude]
source_units += [o/'f952_compute_cache_probe.cpp',o/'f952_compute_platform.cpp',r/'out/e3-gcn-f952-full/compiler_platform.cpp']
srt=s/'src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp';source_units += [x for x in sorted((s/'src/shader_recompiler').rglob('*.cpp')) if x!=srt]
source_units += [o/'srt_inline_portable.cpp',s/'src/video_core/amdgpu/pixel_format.cpp',s/'src/video_core/amdgpu/tiling.cpp',s/'src/video_core/amdgpu/regs.cpp',s/'src/common/number_utils.cpp',s/'src/common/spin_lock.cpp',s/'src/common/recursive_lock.cpp']
# Follow the actual dependency CMake closures, not a guessed two-file Sirit subset.
sirit=u/'externals/sirit';sirit_cmake=(sirit/'src/CMakeLists.txt').read_text()
sirit_block=re.search(r'add_library\(sirit\s+(.*?)\)',sirit_cmake,re.S).group(1)
sirit_units=[sirit/'src'/v for v in sirit_block.split() if v.endswith('.cpp')]
spdlog=u/'externals/spdlog';spd_cmake=(spdlog/'CMakeLists.txt').read_text()
spd_block=re.search(r'set\(SPDLOG_SRCS\s+(.*?)\)',spd_cmake,re.S).group(1)
spd_units=[spdlog/v.strip('"') for v in spd_block.split() if v.strip('"').endswith('.cpp')]
spd_units += [spdlog/'src/details/os_unix.cpp',spdlog/'src/sinks/ansicolor_sink.cpp']
source_units += [*sirit_units,*spd_units,*gls]
if a.only:
 assert a.compile_only,'a source subset cannot produce an accepted NRO'
 selected=set(a.only.split(','));source_units=[x for x in source_units if x.name in selected];assert len(source_units)==len(selected)
common=hashlib.sha256(json.dumps(flags).encode())
for header in [*[x for x in sorted(inc.rglob('*.h')) if x.name!='e3_cache_build_id.h'],*sorted((r/'renderer/offscreen').glob('f952_compute*.h')),r/'renderer/offscreen/guest_memory.h',r/'renderer/replay/sha256.h']:common.update(header.read_bytes())
common=common.digest();before={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in source_units}
def one(src):
 name=hashlib.sha256(str(src).encode()).hexdigest()[:12]+'-'+src.stem;obj=o/(name+'.o');rsp=o/(name+'.rsp');key=hashlib.sha256(src.read_bytes()+common+((inc/'e3_cache_build_id.h').read_bytes() if src.name=='f952_compute_cache_probe.cpp' else b'')).hexdigest();key=hashlib.sha256(key.encode()+b'sirit-private-src-v1').hexdigest() if src.parent==u/'externals/sirit/src/instructions' else key;stamp=o/(name+'.sha256');cached=obj.exists() and stamp.exists() and CheckedSource(stamp.read_text(encoding='utf-8-sig'))==key;unit_flags=flags+(['-I'+str(u/'externals/sirit/src')] if src.parent==u/'externals/sirit/src/instructions' else []);cmd=[str(cc),*unit_flags,'-c',str(src),'-o',str(obj)]
 if not cached:
  proc=subprocess.run(cmd,capture_output=True,text=True);save(o/(name+'.txt'),proc.stdout+proc.stderr)
  if proc.returncode:return dict(source=str(src),exit=proc.returncode,command=cmd,error=(proc.stdout+proc.stderr)[-1600:])
  save(stamp,key)
 return dict(source=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),object=str(obj),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),exit=0,command=cmd,cached=cached)
save(o/'effective-overlay-checks.json',json.dumps(verify_effective(o),indent=2))
save(o/'source-rewrite-audit.json',json.dumps(AUDIT,indent=2))
if a.generate_only:sys.exit(0)
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
 for row in pool.map(one,source_units):
  rows.append(row);save(o/'compile-results.json',json.dumps(rows,indent=2));print(Path(row['source']).name,row['exit'],row.get('error','')[-700:],flush=True)
assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest()==sha for path,sha in before.items()),'source changed during build'
if any(x['exit'] for x in rows):raise RuntimeError('ARM64 closure failed; no NRO accepted')
if a.compile_only:sys.exit(0)
cmd=[str(cc),'-specs='+str(dev/'libnx/switch.specs'),'-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-Wl,--gc-sections,-Map,'+str(o/'ME1-CACHE-F952.map'),*[x['object'] for x in rows],'-L'+str(dev/'portlibs/switch2/lib'),'-L'+str(dev/'libounce/lib'),'-L'+str(dev/'libnx/lib'),'-lvulkan','-lkaihen','-lnx','-o',str(o/'ME1-CACHE-F952.elf')]
link_command=cmd.copy()
proc=subprocess.run(cmd,capture_output=True,text=True);save(o/'link.txt',proc.stdout+proc.stderr);save(o/'link-command.json',json.dumps(cmd,indent=2));print('LINK',proc.returncode,proc.stderr[-1800:]);proc.check_returncode()
for cmd in [[sys.executable,str(r/'scripts/patch_replay_libgcc.py'),str(o/'ME1-CACHE-F952.elf'),str(o/'ME1-CACHE-F952-patched.elf')],[str(dev/'tools/bin/nacptool'),'--create','ME1-CACHE-F952','me1-sw2','0.1',str(o/'ME1-CACHE-F952.nacp')],[str(dev/'tools/bin/elf2nro'),str(o/'ME1-CACHE-F952-patched.elf'),str(o/'ME1-CACHE-F952.nro'),'--nacp='+str(o/'ME1-CACHE-F952.nacp')]]:
 proc=subprocess.run(cmd,capture_output=True,text=True)
 with (o/'post-link.txt').open('a') as log:log.write(json.dumps(cmd)+'\n'+proc.stdout+proc.stderr)
 proc.check_returncode()
cmd=[sys.executable,str(r/'scripts/check_nro.py'),str(o/'ME1-CACHE-F952.nro'),str(o/'ME1-CACHE-F952-patched.elf')];proc=subprocess.run(cmd,capture_output=True,text=True);save(o/'static.txt',proc.stdout+proc.stderr);proc.check_returncode()
manifest=dict(build_id=identity,upstream_revision='f952ac205b8b31f52e47c37a15e0b22b9558f2aa',switch_executed=False,guest_translation_on_ARM64=True,compile_units=rows,compiler_version=compiler_version,source_revision=source_revision,link_command=link_command,files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in [*inputs,o/'ME1-CACHE-F952.nro',o/'ME1-CACHE-F952.elf',o/'ME1-CACHE-F952-patched.elf',o/'static.txt',o/'post-link.txt',o/'link-command.json',o/'build-environment.json',dev/'portlibs/switch2/lib/libouncevk.a']]);save(o/'results.json',json.dumps(manifest,indent=2));print('NRO_STATIC_PASS',identity,flush=True)
