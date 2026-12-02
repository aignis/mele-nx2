from pathlib import Path
import hashlib,json,subprocess,difflib
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/t1917-profiler133'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def item(n):
 p=r/n;return dict(path=n,sha256=sha(p),bytes=p.stat().st_size)
def load(n):return json.loads((r/n).read_text())
base=load('out/133-savedata-names-prepared/receipt.json');old=load('out/variant-C-profiler-only/compose-recipe.json');a=load('out/128c-crash-ab/compose-A.json');owner=load('out/profile-owner-fix/compose-recipe.json')
for n in ['profiler','switch_capture']:
 d=load('out/t1917-profiler133/'+n+'-compile-receipt.json')
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in d['sources']+d['headers'])
 assert d['object']['sha256']==sha(o/(n+'.c.o'))
 assert not any('pf_bind_trace' in line for line in subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(o/(n+'.c.o'))],text=True).splitlines())
for member in ['capture.c.o','bridge.S.o']:
 expected=old['archive']['member_hashes'][member]
 data=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(o/'libguest_profiler_switch.a'),member]);assert hashlib.sha256(data).hexdigest()==expected
archive=a['archive'];archive_path=r/archive['path'];assert sha(archive_path)==archive['sha256'];assert archive['base_sha256'] in base['effective_archives'].values()
assert sha(r/'out/profile-owner-fix/runtime_lift.o')==owner['object_sha256']
# A is the requested informational correction, against the recovered effective session.
s=(r/'out/128c-crash-ab/A/runtime/switch/source/lift_session.c').read_text();before=(r/'out/profile-lifecycle-fix/recovered/lift_session.c').read_text();assert s.replace('int lift_session_record_write(const char *data,unsigned long size);\n','').replace('pf_switch_failure();return lift_session_record_write(data,size);}','pf_switch_failure();').replace('\nint lift_session_record_write(const char *data,unsigned long size){','')==before
bank=load('out/t1917-profiler133/bank-results.json');assert bank['status']=='PASS' and bank['owner_generation_retirement_reentry']=='PASS'
changed=['runtime_lift.o','lift_session.o'];preserve={k:v for k,v in base['runtime'].items() if k not in changed}
recipe=dict(task='T1917',status='PARTIAL_DIAGNOSTIC_OBJECTS_ONLY',ready_for_E2=True,base=item('out/133-savedata-names-prepared/receipt.json'),base_NRO=base['NRO'],base_ELF=base['ELF'],source_commit=load('out/t1917-profiler133/profiler-compile-receipt.json')['sources'][0]['commit'],deltas=['Existing runtime owner retirement before runtime thread creation (T1693); no CPU optimization','Registry-lock prior-current deactivation from C; remove optional bind trace storage/calls/accessor and writer dump','C first fatal caller/owner/time retained; START uses compare-exchange from zero, preserving earlier authentic fatal','Existing A session informational sink plus T351 success->record/failure->fatal; no renderer optimization'],runtime_replace={'runtime_lift.o':item('out/profile-owner-fix/runtime_lift.o'),'lift_session.o':item('out/128c-crash-ab/A/lift_session.o')},profiler_archive=item('out/t1917-profiler133/libguest_profiler_switch.a'),profiler_archive_base=item('out/128b-driver-profile/libguest_profiler_switch.a'),profiler_changed_members=['profiler.c.o','switch_capture.c.o'],renderer_archive=item(archive['path']),renderer_base=item(archive['base']),renderer_changed_members=archive['changed_members'],renderer_note='Reuse existing A archive only; identical133 base hash checked; sole inherited T351 informational correction',preserve_runtime=preserve,preserve_corpus=base['corpus'],preserve_other_archives={k:v for k,v in base['effective_archives'].items() if 'libguest_profiler_switch' not in k and 'libshadps4_videocore' not in k},config=dict(PF_BUILD_ENABLE=1,PF_DELAY_SECONDS=30,PF_DURATION_SECONDS=30,PF_DEPTH=512,PF_RECORDS=8192,hz=100,mark_policy='base133/128b unchanged; no visible-mark subset from B'),evidence=[item('out/t1917-profiler133/bank-results.json'),item('out/t1917-profiler133/profiler-compile-receipt.json'),item('out/t1917-profiler133/switch_capture-compile-receipt.json'),item('out/profile-owner-fix/compile-receipt.json'),item('out/128c-crash-ab/A/lift_session-compile-receipt.json'),item('out/128c-crash-ab/A/buffer_cache-compile-receipt.json')],limitations=['No final link, ISA, NRO, FTP or physical validation','Inherited objects retained by hash; no global source-to-object PASS','Host bank uses mocked Horizon/GPU, accelerated45s; physical configuration30s/30s','Dynamic bank executes actual session-end body with mocked sinks, asserts both joins before locks and RUN_END','Owner runtime object reused with existing receipt; guest-context shim used in host bank','Physical profiler HUD/marker visibility remains base policy; no B status/mark fixes ported'],pending=['E2 link exact133 with explicit selected-object provenance','Single review and ISA after final link','Physical acceptance and live visibility check'])
import zipfile
with zipfile.ZipFile(o/'bank.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(o.glob('mode-*/*')):
  if p.is_file():z.write(p,p.relative_to(o))
 for p in sorted(o.glob('build-*.log')):z.write(p,p.name)
recipe['evidence'].append(item('out/t1917-profiler133/bank.zip'))
recipe['bank']=bank
(o/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('READY_FOR_E2',sha(o/'compose-recipe.json'))
