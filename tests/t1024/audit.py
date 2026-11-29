from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1024'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# These execution/coherence/audio/memory paths remain byte-identical to exact 84.
protected=['renderer/switch_videocore/diagnostics/t514_budget.h','renderer/switch_videocore/diagnostics/t32_drain.h','renderer/switch_videocore/diagnostics/t198_prealloc_drain.h','renderer/switch_videocore/include/t662_eos.h','runtime/switch/source/lift_audio_diag.c','renderer/switch_videocore/include/t8_dirty_scanner.h','runtime/bare/libc_shims.c','runtime/switch/source/lift_sync.c','runtime/switch/source/lift_heap.c','runtime/switch/source/lift_heap_core.c','runtime/switch/source/lift_job_memory.c','runtime/switch/source/lift_audio_sw2.c','runtime/switch/source/lift_audio_core.c','runtime/switch/source/lift_audio3d.cpp','runtime/switch/source/lift_audio_cadence.inc','runtime/switch/source/lift_audio_timing.inc','runtime/switch/source/lift_pm4_queue.c']
for f in protected:assert (R/f).read_bytes()==subprocess.check_output(['git','show','f3d2e32a:'+f],cwd=R),f
# Verify unchanged functional lifetime accounting and option policies.
def block(text,start,end):
 a=text.index(start);return text[a:text.index(end,a)]
f='renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp';cur=(R/f).read_text();base_text=subprocess.check_output(['git','show','f3d2e32a:'+f],cwd=R,text=True)
assert block(cur,'extern "C" void t196_lifetime','extern "C" void t196_vma_begin')==block(base_text,'extern "C" void t196_lifetime','extern "C" void t196_vma_begin')
f='renderer/switch_videocore/diagnostics/t8_diag_switches.cpp';cur=(R/f).read_text();base_text=subprocess.check_output(['git','show','f3d2e32a:'+f],cwd=R,text=True)
assert block(cur,'void t8_diag_reset','uint32_t t8_diag_get')==block(base_text,'void t8_diag_reset','uint32_t t8_diag_get')
# Verify unchanged functional query-pool teardown and Switch error/progress probes.
f='renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp';new=(R/f).read_text();old=subprocess.check_output(['git','show','f3d2e32a:'+f],cwd=R,text=True)
normalized=new.replace('    if(!lift_instrumentation_full()){unsigned expected=1;T577::state.compare_exchange_strong(expected,5,std::memory_order_acq_rel);return;}\n','')
for begin,end in [('void ProgressMark','} // namespace'),('void DestroyTimestamps','} // namespace')]:
 a=old.index(begin);b=old.index(end,a);c=normalized.index(begin);d=normalized.index(end,c);assert old[a:b]==normalized[c:d],begin
assert new.index('ring.progress->Poll') < new.index('if (!ring.pool || (ring.active_generation&1)) return;')
subprocess.run(['git','diff','--check'],cwd=R,check=True)
lib=O/'libshadps4_videocore_sw2.a';receipt=json.loads((O/'delivery.json').read_text());assert sha(lib)==receipt['sha256']
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';base=Path('/home/icasula/e3-t964-graphics72-import/out/t964/libshadps4_videocore_sw2.a');names=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(base)],text=True).splitlines()
changed={p['object'] for p in receipt['objects']}
manifest=json.loads((O/'source-tree.json').read_text());tree=O/'tree'
for key,entry in manifest.items():
 assert sha(tree/key)==entry['sha256'],key
 origin=entry['origin']
 if origin.startswith(('renderer/','runtime/')):
  source=(R/origin).read_text()
  if (tree/key).parent==tree and key.endswith('.cpp'):
   source=source.replace('../../../runtime/switch/source/','')
   for prefix in ['/home/icasula/e3-t881-graphics72/runtime/switch/source/','/home/icasula/e2-t72-all-in-one/runtime/switch/source/']:source=source.replace(prefix,'')
  assert hashlib.sha256(source.encode()).hexdigest()==entry['sha256'],origin
for obj in receipt['objects']:
 assert sha(O/obj['object'])==obj['sha256']
 stamp=json.loads((O/(obj['object']+'.deps.json')).read_text());assert stamp['object_sha256']==obj['sha256'] and stamp['command']==obj['command']
 for path,digest in stamp['dependencies'].items():
  q=Path(path).resolve()
  if q.is_relative_to(tree.resolve()):assert digest==manifest[str(q.relative_to(tree.resolve()))]['sha256'],path

for name in names:
 if name not in changed:assert subprocess.check_output([ar,'p',str(lib),name])==subprocess.check_output([ar,'p',str(base),name]),name
runtime=json.loads((O/'runtime/objects.json').read_text());assert 'lift_audio_diag.o' not in {x['object'] for x in runtime}
native=json.loads((O/'thor.json').read_text());assert all('PASS' in native[x] for x in ['alternation','queries','waits','queue','capture','statistics','progress','history','logging','memory','allocation'])
result=dict(base='f3d2e32a',renderer='4f10f627',protected=protected,archive_members=len(names),rebuilt=len(changed),unchanged=len(names)-len(changed),library_sha256=sha(lib),native_scope=native['scope'],native_serial=native['serial'],pending='Full guest Thor performance validation; fixtures are not proof of game speedup')
(O/'audit.json').write_text(json.dumps(result,indent=2));print('AUDIT PASS',len(names),'members;',len(changed),'rebuilt; protected paths identical')
