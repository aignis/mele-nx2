"""Link a new Switch2 frozen-capture driver to the exact rebuilt release archive."""
from pathlib import Path
import subprocess,json,hashlib,shutil,os,re
project=Path(__file__).resolve().parents[1];base=Path.home()/'e3-t8-videocore-20261123';libroot=Path.home()/'e3-t8b-nodrain-library-20261123';out=Path(os.environ.get('T8B_DIAG_BUILD_DIR',str(Path.home()/'e3-t8b-driver-diag-members-20261123')));out.mkdir(exist_ok=False)
config=json.loads((base/'toolchain-flags.json').read_text());summary=json.loads((libroot/'summary.json').read_text());expected=summary['archive_sha256'];dist=libroot/'libshadps4_videocore_sw2.a';assert hashlib.sha256(dist.read_bytes()).hexdigest()==expected
archive=out/dist.name;shutil.copy2(dist,archive);assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
backend=project/'renderer/switch_videocore/abi/backend.cpp';backend_hash=hashlib.sha256(backend.read_bytes().replace(b'\r\n',b'\n')).hexdigest();assert expected=='c1a5eb18d01b7c2f58b963b1a59083c9b2249d96e76b39b4addd2d84414b630e'
source=out/'src';source.mkdir()
for rel in ['renderer/switch_videocore/abi/driver_nro.cpp','renderer/switch_videocore/abi/backend.cpp','renderer/switch_videocore/abi/switch_diag.cpp','renderer/switch_videocore/abi/switch_diag.h','renderer/switch_videocore/abi/lift_videocore_abi.h','renderer/replay/pm4_alloc_probe.h','renderer/replay/capture.h','runtime/switch/source/lift_diag.h']:
 dest=source/(Path(rel).name if '/abi/' in rel else rel);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(project/rel,dest)
backend_copy=source/'backend.cpp';backend_copy.write_text(backend_copy.read_text().replace('  DIAG_MARK("BEGIN Rasterizer");','  DIAG_MARK("BEGIN Rasterizer");\n  t8b_diag_stack("Rasterizer");'))
cc=config['cc'];prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64');(out/'compiler-temp').mkdir();env['TMPDIR']=str(out/'compiler-temp');results=[]
def run(cmd,label):
 with (out/(label+'.log')).open('w') as log:r=subprocess.run([str(x) for x in cmd],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
 results.append(dict(command=[str(x) for x in cmd],exit=r.returncode));(out/'commands.json').write_text(json.dumps(results,indent=2));print(label,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
flags=config['flags']+['-DT8B_SWITCH_DIAGNOSTICS']+['-D__SWITCH2__','-I'+str(source),'-DT8B_LIBRARY_SHA256="'+expected+'"','-include',str(base/'include/t8_guest_memory.h')]
up=Path.home()/'e3-t5-f952-20261123/upstream'
units=['src/video_core/renderer_vulkan/vk_instance.cpp','src/video_core/buffer_cache/buffer_cache.cpp',
 'src/video_core/buffer_cache/fault_manager.cpp','src/video_core/buffer_cache/buffer.cpp',
 'src/video_core/renderer_vulkan/vk_shader_util.cpp','src/video_core/texture_cache/texture_cache.cpp',
 'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp']
# f952 defines StreamBuffer in buffer.cpp, not a separate stream_buffer.cpp.
labels=['Vulkan::Instance::CreateDevice(', 'Vulkan::Instance::CreateAllocator(',
 'Vulkan::Instance::CollectImageFormatInfo(', 'Vulkan::Instance::CollectToolingInfo(',
 'Vulkan::Instance::CollectPhysicalMemoryInfo(', 'VideoCore::BufferCache::BufferCache(',
 'VideoCore::FaultManager::FaultManager(', 'VideoCore::UniqueBuffer::Create(',
 'VideoCore::Buffer::Buffer(', 'VideoCore::StreamBuffer::StreamBuffer(', 'Vulkan::Compile(',
 'VideoCore::TextureCache::TextureCache(', 'Vulkan::PipelineCache::PipelineCache(']
probes={};objects=[];inventory=[]
for rel in units:
 name=rel.replace('/','__')+'.o';original=base/'objects'/name
 nm=subprocess.run([prefix+'nm','-g','--defined-only','-P',str(original)],capture_output=True,text=True,check=True).stdout
 names=[l.split()[0] for l in nm.splitlines() if len(l.split())>1 and l.split()[1]=='T']
 demangled=subprocess.run([prefix+'c++filt',*names],capture_output=True,text=True,check=True).stdout.splitlines()
 for symbol,demangled_name in zip(names,demangled):
  for label in labels:
   if demangled_name.startswith(label):probes[symbol]=label[:-1]
 chosen=base/rel if (base/rel).exists() else up/rel
 inventory.append(dict(source=str(chosen),sha256=hashlib.sha256(chosen.read_bytes()).hexdigest(),object=name))
 objects.append(out/name)
assert set(probes.values())=={x[:-1] for x in labels},set(labels)-set(probes.values())
(source/'diag_probes.inc').write_text(''.join('T8B_PROBE('+symbol+','+json.dumps(label)+')\n' for symbol,label in probes.items()))
(out/'probes.json').write_text(json.dumps(dict(symbols=probes,units=inventory,stream_buffer='implemented in buffer.cpp in f952'),indent=2))
run([cc,*flags,'-c',source/'driver_nro.cpp','-o',out/'driver.o'],'compile-driver')
run([cc,*flags,'-c',source/'switch_diag.cpp','-o',out/'switch_diag.o'],'compile-diag')
run([cc,*flags,'-c',source/'backend.cpp','-o',out/'backend.cpp.o'],'compile-backend')
for item,obj in zip(inventory,objects):
 run([cc,*flags,'-finstrument-functions','-finstrument-functions-exclude-file-list=/include/,externals/',
  '-c',item['source'],'-o',obj],'probe-'+Path(item['source']).stem)
run([prefix+'ar','rD',archive,out/'backend.cpp.o',*objects],'replace-diag-objects')
run([prefix+'ranlib','-D',archive],'index-diag-archive')
crash=project/'runtime/switch/source/crash_report.c'
run([prefix+'gcc','-std=gnu11','-O0','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-D__SWITCH2__',
 '-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-c',crash,'-o',out/'crash_report.o'],'compile-crash')

target=out/'me1-t8b-backend-replay-diag';elf=Path(str(target)+'.elf');patched=Path(str(target)+'-patched.elf');nro=Path(str(target)+'.nro')
run([cc,'-specs=/opt/devkitpro/libounce/switch.specs','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-Wl,-Map,'+str(target)+'.map','-Wl,--wrap=abort,--wrap=raise,--wrap=_exit,--wrap=diagAbortWithResult','-o',elf,out/'driver.o',out/'switch_diag.o',out/'crash_report.o','-Wl,--whole-archive',archive,'-Wl,--no-whole-archive','-L/opt/devkitpro/portlibs/switch2/lib','-L/opt/devkitpro/libounce/lib','-lkaihen','-lvulkan','-lnx','-lm'],'link')
run([prefix+'nm','-u',elf],'undefined-before-patch');assert not (out/'undefined-before-patch.log').read_text().strip()
run(['python3',project/'scripts/patch_replay_libgcc.py',elf,patched],'patch-libgcc')
run([prefix+'nm','-u',patched],'undefined-final');assert not (out/'undefined-final.log').read_text().strip()
run(['/opt/devkitpro/tools/bin/nacptool','--create','ME1 T8b backend replay','me1-sw2','0.2',str(target)+'.nacp'],'nacp')
run(['/opt/devkitpro/tools/bin/elf2nro',patched,nro,'--nacp='+str(target)+'.nacp'],'elf2nro')
run(['python3',project/'scripts/check_nro.py',nro,patched],'check-nro')
dis=subprocess.run([prefix+'objdump','-d',str(patched)],capture_output=True,text=True,check=True).stdout;counts={word:len(re.findall(r'\b'+word+r'\b',dis)) for word in ['axflag','xaflag','cntvct_el0','gcspr_el0','tpidr2_el0']};(out/'instruction-counts.json').write_text(json.dumps(counts,indent=2));assert not any(counts.values()),counts
symbols=subprocess.run([prefix+'nm','--defined-only',str(patched)],capture_output=True,text=True,check=True).stdout;assert not re.search(r'\bconsoleInit$',symbols,re.M);heap_calls=[];owner=None
for line in dis.splitlines():
 match=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
 if match:owner=match.group(1)
 if re.search(r'\b(?:bl|b)\s+[0-9a-f]+\s+<svcSetHeapSize>',line):heap_calls.append(owner)
assert heap_calls==['__libnx_initheap'],heap_calls
# SDK fallback predates this change and is bypassed by envHasHeapOverride (hardware override=1).
initheap=dis.split('<__libnx_initheap>:',1)[1].split('\n\n',1)[0]
assert '<envHasHeapOverride>' in initheap and '<envGetHeapOverrideAddr>' in initheap
required=['lift_vc_init','lift_vc_register_buffers','lift_vc_submit_gfx','lift_vc_present','lift_vc_invalidate_memory','lift_vc_shutdown'];assert all(re.search(r'\bT '+name+r'$',symbols,re.M) for name in required)
accepted=base/'nro/me1-t8-videocore-replay.nro';old_hash=hashlib.sha256(accepted.read_bytes()).hexdigest();assert old_hash=='eb31624024471fb87f42b947194be419326d8f20df44e51b241ba560948fbc0f'
result=dict(base_commit='13433aad73030e740a13d0170a7e182427e99505',backend_normalized_sha256=backend_hash,library_dist=str(dist),library_bytes=dist.stat().st_size,library_sha256=expected,archive_copied_to_ext4=str(archive),diagnostic_archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),upstream_instance_sha256=hashlib.sha256((up/'src/video_core/renderer_vulkan/vk_instance.cpp').read_bytes()).hexdigest(),instance_adapter_sha256=hashlib.sha256((base/'src/video_core/renderer_vulkan/vk_instance.cpp').read_bytes()).hexdigest(),compiler_probes=probes,probed_units=inventory,wrappers=['abort','raise','_exit','diagAbortWithResult'],consoleInit=0,svcSetHeapSize_project_calls=0,svcSetHeapSize_sdk_fallback_callers=heap_calls,svcSetHeapSize_sdk_stub_present=bool(re.search(r'\bsvcSetHeapSize$',symbols,re.M)),nro_bytes=nro.stat().st_size,nro_sha256=hashlib.sha256(nro.read_bytes()).hexdigest(),elf_sha256=hashlib.sha256(patched.read_bytes()).hexdigest(),instructions=counts,undefined_final=[],six_real_functions=required,capture='sdmc:/me1/flip_1686.me1cap',log='sdmc:/me1/t8b-replay-diag.log',viewer_timeout_seconds=30,readback='not available via the six-symbol release ABI; no synthetic GPU hash',accepted_standalone_sha256=old_hash,executed_on_switch=False,driver_source_sha256=hashlib.sha256((source/'driver_nro.cpp').read_bytes()).hexdigest(),driver_source_normalized_sha256=hashlib.sha256((source/'driver_nro.cpp').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),compile_flags=flags)
(out/'summary.json').write_text(json.dumps(result,indent=2));(project/'dist').mkdir(exist_ok=True);previous=project/'dist'/nro.name;previous.rename(previous.with_suffix('.fd5ca9e9.nro')) if previous.exists() and not previous.with_suffix('.fd5ca9e9.nro').exists() else None;shutil.copy2(nro,project/'dist'/nro.name);assert hashlib.sha256((project/'dist'/nro.name).read_bytes()).hexdigest()==result['nro_sha256']
evidence=Path('/mnt/v/masseffect/me1-sw2/out/e3-t8b-driver-diag-members-20261123');evidence.mkdir(exist_ok=True)
for f in out.iterdir():
 if f.is_file() and f.suffix in ['.json','.log']:shutil.copy2(f,evidence/f.name)
print(json.dumps(result,indent=2),flush=True)
