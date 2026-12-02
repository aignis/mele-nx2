from pathlib import Path
import sys,subprocess,json,shutil,time
S=Path(sys.argv[1]);W=Path('/tmp/me1-build/t1756-tests');W.mkdir(parents=True,exist_ok=True);O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-lab/t1756');O.mkdir(exist_ok=True)
# Real Vulkan structs/PFN declarations, deterministic device-visibility adapter.
vk='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include'
base=(S/'scripts/t1749/frozen/1b8a65f11f31e734/t351_host_import.h').read_bytes();patch=(S/'scripts/t1756/generated/1b8a65f11f31e734/t351_host_import.h').read_bytes();plan=(S/'scripts/t1749/frozen/be89fd1ee4570984/t351_host_import_plan.h').read_bytes()
funcs=['GetPhysicalDeviceProperties2','GetMemoryHostPointerPropertiesEXT','GetDeviceProcAddr','CreateBuffer','GetBufferMemoryRequirements2','DestroyBuffer','GetPhysicalDeviceMemoryProperties','AllocateMemory','FreeMemory','BindBufferMemory','MapMemory','FlushMappedMemoryRanges','UnmapMemory','InvalidateMappedMemoryRanges']
stub='#pragma once\n#include <vulkan/vulkan.h>\nstruct TestDispatcher {\n'+''.join(' PFN_vk'+f+' vk'+f+'{};\n' for f in funcs)+'};\ninline TestDispatcher dispatcher;\n#define VULKAN_HPP_DEFAULT_DISPATCHER dispatcher\n'
results={}
for mode in ['reference','candidate','drop-mutant','retry-mutant']:
 D=W/mode;D.mkdir(exist_ok=True)
 for n in ('renderer_lab_impl.h','renderer_lab_state.h','renderer_lab_v1.h','differential.cpp'):shutil.copyfile(S/'scripts/t1756'/n,D/n)
 data=base if mode=='reference' else patch
 if mode=='drop-mutant':data=data.replace(b'RendererLab1756::RetainUncertified(local.size(),bytes);',b'RendererLab1756::RetainUncertified(local.size(),bytes); ranges.clear();')
 if mode=='retry-mutant':data=data.replace(b'pending_ranges.insert(pending_ranges.end(),local.begin(),local.end());return false;',b'return false;')
 (D/'t351_host_import.h').write_bytes(data);(D/'t351_host_import_plan.h').write_bytes(plan)
 (D/'vk_mem_alloc.h').write_text(stub);(D/'va1354.h').write_text('#pragma once\n#include <cstdint>\nnamespace VA1354 { inline void Retire(uint64_t) {} }\n');(D/'t376_metrics.h').write_text('#pragma once\n#include <atomic>\nnamespace T376 { inline std::atomic<uint64_t> flushes{},flush_bytes{},invalidates{}; }\n');(D/'t8_frame_profile.h').write_text('#pragma once\nnamespace T8::Profile {inline int cp_t351_flush_ns; struct CpScope { CpScope(int&){} };}\n')
 cmd=['g++','-std=c++20','-O2','-g','-pthread','-I'+vk,'-I'+str(D),str(D/'differential.cpp'),'-o',str(D/'test')]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'.build.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,p.stderr[-2500:]
 p=subprocess.run([str(D/'test')],capture_output=True,text=True);(O/(mode+'.run.log')).write_text(p.stdout+p.stderr);results[mode]={'returncode':p.returncode}
 if mode in ('reference','candidate'):assert p.returncode==0,p.stderr;results[mode].update(json.loads(p.stdout))
 else:assert p.returncode!=0,'mutant survived'
assert all(results['candidate'][k]==results['reference'][k] for k in ('digest','flushed_bytes','calls'))
D=W/'candidate'
for name,compiler,flags,runner in [('asan-ubsan','g++',['-fsanitize=address,undefined','-fno-omit-frame-pointer'],[]),('qemu','clang++-19',['--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-static','-nostdinc++','-isystem','/tmp/me1-build/t1756-cross/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/tmp/me1-build/t1756-cross/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-L/tmp/me1-build/t1756-cross/root/usr/lib/gcc-cross/aarch64-linux-gnu/13'],['qemu-aarch64-static'])]:
 cmd=[compiler,'-std=c++20','-O1','-g','-pthread','-I'+vk,'-I'+str(D),*flags,str(D/'differential.cpp'),'-o',str(D/name)]
 
 if not shutil.which(compiler):results[name]={'status':'UNAVAILABLE','reason':'C++ ARM cross compiler missing; no sysroot mutation'};continue
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'.build.log')).write_text(p.stdout+p.stderr)
 if p.returncode:results[name]={'status':'UNAVAILABLE','build_returncode':p.returncode};continue
 p=subprocess.run([*runner,str(D/name)],capture_output=True,text=True);(O/(name+'.run.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];results[name]={'returncode':0,**json.loads(p.stdout)}
 assert results[name]['digest']==results['reference']['digest']
# TSan is applicable to queue/state sharing; record environment blockers explicitly.
cmd=['g++','-std=c++20','-O1','-g','-pthread','-fsanitize=thread','-I'+vk,'-I'+str(D),str(D/'differential.cpp'),'-o',str(D/'tsan')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'tsan.build.log').write_text(p.stdout+p.stderr)
if p.returncode:results['tsan']={'status':'UNAVAILABLE','build_returncode':p.returncode}
else:
 p=subprocess.run([str(D/'tsan')],capture_output=True,text=True);(O/'tsan.run.log').write_text(p.stdout+p.stderr)
 if 'unexpected memory mapping' in p.stderr:results['tsan']={'status':'ENVIRONMENT_BLOCKED','reason':'ThreadSanitizer unexpected memory mapping','returncode':p.returncode}
 else:assert p.returncode==0,p.stderr[-2000:];results['tsan']={'returncode':0}
import hashlib
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
results['source_hashes']={str(p.relative_to(S)):sha(p) for p in (S/'scripts/t1756').glob('*') if p.is_file()}
results['toolchains']={n:subprocess.check_output([n,'--version'],text=True).splitlines()[0] for n in ('g++','clang++-19','qemu-aarch64-static')}
results['cross_package']={p.name:sha(p) for p in Path('/tmp/me1-build/t1756-cross').glob('*.deb')}
results['limits']=['Actual T351 QueueFlush/FlushPending/SubmitFailed/AlignRange/MergeRanges with Vulkan visibility adapter; no hardware Vulkan or game proof','Boundary helper with live modeled imported allocation; backend boundary placement source inspected only','No changed-only reduction: fallback preserves full merged ranges, zero bytes examined/omitted','detection_ns measures conservative rejection bookkeeping only, not a memory detector or physical flush']
(O/'tests.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2),flush=True)
