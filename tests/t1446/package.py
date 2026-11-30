from pathlib import Path
import hashlib,json,shutil,subprocess,difflib
R=Path(__file__).resolve().parents[2];O=R/'out/t1446';P=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-runtime');P.mkdir(parents=True,exist_ok=True)
B=Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve');identity=json.loads((B/'identity-effective.json').read_text())
hash=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert hash(B/'122-memory-recovery-ME1.nro')=='71d9e5353a10921b3475ec7eb00367c7c7d51a9de8f4dba938616f704dccb08f'
objects=['runtime_lift.o','lift_threads.o','lift_dispatch.o','lift_nro_io.o','crash_report.o','lift_log_paths.o','sw_trampoline.o','lift_terminal_record.o','lift_terminal_exit.o']
for folder in ['objects','source','tests','evidence']:(P/folder).mkdir(exist_ok=True)
for n in objects:shutil.copy2(O/n,P/'objects'/n)
for p in (R/'tests/t1446').rglob('*'):
 if p.is_file():
  dest=P/'tests'/p.relative_to(R/'tests/t1446');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
for n in ['terminal_record.h','lift_terminal_runtime.h']:
 shutil.copy2(R/'runtime/switch/source'/n,P/n);shutil.copy2(R/'runtime/switch/source'/n,P/'source'/n)
for n in objects:
 src=n.replace('.o','.S' if n=='sw_trampoline.o' else '.c');shutil.copy2(R/'runtime/switch/source'/src,P/'source'/src)
for n in ['compile-commands.json','baseline-equivalence.json','all-tests.log']:shutil.copy2(O/n,P/'evidence'/n)
for n in ['result.json','sanitized-result.json']:shutil.copy2(O/'tests'/n,P/'evidence'/n)
shutil.copy2(O/'tests/continuity/result.json',P/'evidence/continuity-result.json');shutil.copy2(O/'tests/fast/run.log',P/'evidence/fast-abi.log')
for platform in ['host','qemu','sanitized']:
 dest=P/'evidence'/platform;dest.mkdir(exist_ok=True)
 for p in (O/'tests'/platform).glob('*.log*'):shutil.copy2(p,dest/p.name)
for platform in ['host','qemu']:
 src=next((O/'tests/continuity'/(platform+'-runs')).rglob('terminal.log'));dest=P/'evidence'/('continuity-'+platform);dest.mkdir(exist_ok=True)
 for n in ['terminal.log','t8-telemetry.log']:shutil.copy2(src.parent/n,dest/n)
patch=[]
for n in objects:
 src=n.replace('.o','.S' if n=='sw_trampoline.o' else '.c');base=R/'tests/t1446/baseline'/src
 if base.exists():patch.extend(difflib.unified_diff(base.read_text().splitlines(True),(R/'runtime/switch/source'/src).read_text().splitlines(True),'a/'+src,'b/'+src))
(P/'instrumentation.patch').write_text(''.join(patch))
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(P/'liblift_terminal_runtime.a'),str(O/'lift_terminal_record.o'),str(O/'lift_terminal_exit.o')],check=True)
receipt={'task':'T1446 (registro terminal permanente)','commit':subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),'branch':'e1/t1446-terminal-runtime','worktree':str(R),'base_commit':'474b5ca6d3203dd9edf70b730bdb56584e59720d','base_build':'33571c7e6a31ff2b3d885eb54f5625e4','base_nro_sha256':hash(B/'122-memory-recovery-ME1.nro'),'replace_objects':{n:{'base_sha256':identity['runtime'][n],'new_sha256':hash(P/'objects'/n)} for n in objects[:-2]},'extra_objects':{n:hash(P/'objects'/n) for n in objects[-2:]},'extra_link_flags':['-Wl,--wrap=exit,--wrap=_exit,--wrap=svcBreak'],'gpu_provider':'/mnt/v/masseffect/me1-sw2/out/124-terminal-gpu/libshadps4_videocore_sw2.a','gpu_archive_sha256':hash(Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-gpu/libshadps4_videocore_sw2.a')),'unmodified_runtime':{n:h for n,h in identity['runtime'].items() if n not in objects},'switch_objects':len(objects),'baseline_allocated_sections_identical':7,'host_qemu_sdk_mock_cases':12,'host_sanitized_cases':6,'qemu_fast_abi':'PASS GPR/SP/NZCV and all SIMD lanes, fast/slow/fallback','real_profile_continuity':'PASS host and QEMU','heartbeat':{'period_ns':1000000000,'static_stack_bytes':16384,'record_capacity_bytes':3072,'payload_capacity_bytes':1536,'profile_independent':True},'console':False,'nro_composed':False,'semantics':'logging only; no memory quotas/GC/CPU/APM/profiler/unwinder changes; no 123 inputs','limits':['SDK operations are mocks in Linux fixtures; no Horizon visual/runtime claim','single bounded write and fsync attempts per record; OS/filesystem latency unbounded','short writes and IO failures counted; no durability claim when filesystem fails','critical stderr matching is per write chunk; truncated payload marked','last HLE snapshot interrupted during update marked invalid; no waiting','weak GPU fallback unavailable; final link must select strong GPU provider']}
(P/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
shutil.copy2(R/'tests/t1446/INTEGRATE.txt',P/'INTEGRATE.txt')
shutil.copy2(P.parent/'run122-analysis/conclusion.txt',P/'evidence/corrected-conclusion.txt')
(P/'SHA256SUMS').write_text(''.join(hash(p)+'  '+str(p.relative_to(P))+'\n' for p in sorted(P.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
print('Published',P,'objects',len(objects))
