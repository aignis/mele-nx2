"""Read-only T3604 source/ownership/progress assessment; no executable builds.
python scripts/t3604/assess.py --root V:/masseffect/me1-sw2
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--root',default='V:/masseffect/me1-sw2');a=ap.parse_args()
R=Path(a.root);O=R/'out/t3604';O.mkdir(exist_ok=True)
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda p:json.loads(p.read_text(encoding='utf-8'))
blob=lambda c,p:subprocess.check_output(['git','-C',str(R),'show',c+':'+p])
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
prior=J(R/'out/t3603/analysis.json');previous=blob('4c9d6e11','scripts/t3603/design.json')
assert H((R/'out/t3603/design.json').read_bytes())==prior['design_sha256']
assert json.loads(previous)==J(R/'out/t3603/design.json')
archive='/mnt/v/masseffect/me1-sw2/out/t3490/libvideocore-t3490.a'
selection=J(R/'out/t3597/link-selection.json');assert selection['archive']['archive']==archive
assert H(win(archive).read_bytes())==selection['archive']['archive_sha256']
base=J(R/'out/t3490/link-selection.json');sources={};evidence=[]
def receipt(path,member=None):
 p=win(path);r=J(p);obj=p.with_name(p.name.replace('.receipt.json',''));raw=obj.read_bytes()
 assert H(raw)==r['object']['sha256']
 if member:
  linked=subprocess.check_output(['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',archive,member])
  assert H(linked)==H(raw),member
 for e in r['sources']:
  b=blob(e['commit'],e['git_path']);assert H(b)==e['sha256_after'];sources[e['git_path']]=b.decode()
  evidence.append(dict(receipt=str(p),receipt_sha256=H(p.read_bytes()),member=member,object_sha256=H(raw),commit=e['commit'],path=e['git_path'],source_sha256=H(b)))
 return r
# Actual selected Liverpool is a later rebuild of the same source, not the historical object.
l=receipt(str(R/'out/t3204/src__video_core__amdgpu__liverpool.cpp.o.receipt.json'),'src__video_core__amdgpu__liverpool.cpp.o')
assert l['sources'][0]['sha256_after']=='dbe1f3935798384e13dab786d037dab9c676b4832248cc1fdf46a37095354b8f'
for e in base['blackbox_consumers']:
 if any(e['member'].endswith(t) for t in ['buffer_cache.cpp.o','vk_rasterizer.cpp.o','texture_cache.cpp.o','vk_scheduler.cpp.o']):
  r=receipt(e['receipt'],e['member']);assert H(win(e['receipt']).read_bytes())==e['receipt_sha256']
  if 'buffer_cache.cpp' in e['member']:
   assert '-DME1_HOST_IMPORT_BUFFERS=1' in r['command']
   for h in r['headers']:
    if h.get('git_path','').endswith(('t351_host_import.h','t1285_snapshot.h','t8_guest_memory.h')):
     b=blob(h['commit'],h['git_path']);assert H(b)==h['sha256_after'];sources[h['git_path']]=b.decode()
     evidence.append(dict(path=h['git_path'],commit=h['commit'],source_sha256=H(b),kind='selected_header'))
# Runtime is selected directly, backend is exact source continuity already checked in T3603.
for s in prior['historical_sources']:
 if s.get('receipt','').startswith('out/t2309-f3/'):
  receipt(str(R/s['receipt']))
  name=Path(s['receipt']).name.replace('.receipt.json','')
  assert selection['selected']['switch']['/mnt/v/masseffect/me1-sw2/out/t2309-f3/'+name]==s['object_sha256']
 for_path=s.get('source_path')
 if for_path=='renderer/base133/layers/01/backend.cpp':
  b=blob(s['source_commit'],for_path);assert H(b)==s['source_sha256'];sources[for_path]=b.decode()
for p in ['renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/base/video_core/amdgpu/liverpool.h']:
 b=blob('a4bee97e',p);sources[p]=b.decode();evidence.append(dict(commit='a4bee97e',path=p,source_sha256=H(b),kind='supporting_blob_matches_prior_assessment'))
# Keep prior banks as evidence only, never execute/recompile them.
old=[]
for p in ['out/t3519/closure.json','out/t3528/coverage.json']:
 b=(R/p).read_bytes();old.append(dict(path=p,sha256=H(b),executed=False))
assert J(R/'out/t3519/closure.json')['status']=='DEPENDENCY_PREVENTS_DRAIN_REMOVAL'
assert 'does NOT guarantee' in J(R/'out/t3528/coverage.json')['correction_to_T3525']
for u in prior['upstream']:
 name={'src/video_core/renderer_vulkan/vk_presenter.cpp':'presenter','src/video_core/amdgpu/liverpool.cpp':'up_liverpool','src/video_core/amdgpu/liverpool.h':'up_header','src/core/libraries/videoout/driver.cpp':'up_videoout'}[u['path']]
 b=(R/'out/t3603'/f'{name}.txt').read_bytes();assert H(b)==u['sha256'];sources[u['path']]=b.decode()
terms=['capture_pairs(', 'bridge_capture_words(', 'memcpy(next,span->words', 'LiftRenderJob job;', 'LiftRenderSpan spans[', 'job.spans = spans', 'static uint64_t vo_flip(', 'label_set(', 'lift_equeue_trigger_flip(handle', 'SubmitAsc(', 'ProcessCompute(', 'ProcessCeUpdate(', 'IndirectBuffer', 'WaitRegMem', 'YIELD_ASC', 'queue.read_addr', 'ProcessCommands()', 'SendCommand<false>', 'scheduler.DeferPriorityOperation', 'packet.SignalFence', 'batch.owner=', 'batches.pop_front()', 'ObtainBuffer(', 'SynchronizeBuffer(', 'imported_hit', 'QueueFlush(', 'GuestToHost(', 'Untouched(', 'frame->ready_tick =', 'info.AddWait(frame->ready_semaphore', 'waitForFences(frame->present_done', 'VideoOutDriver::SubmitFlip(', 'VideoOutDriver::SubmitFlipInternal(', 'VideoOutDriver::Flip(', 'SetVoPort(', 'c.buffers[start+i]=', 'c.presents.Acquire(']
refs=[]
for p,s in sources.items():
 for n,l in enumerate(s.splitlines(),1):
  if any(t in l for t in terms):refs.append(dict(path=p,line=n,text=l.strip()))
contract=J(Path(__file__).with_name('contract.json'));assert contract['bound']['ticket_envelope_ms_per_presentation']==prior['bound']['upper_envelope_ms_per_presentation']
out=dict(task='T3604',status=contract['status'],contract_sha256=H(Path(__file__).with_name('contract.json').read_bytes()),actual_selected_sources=evidence,upstream=prior['upstream'],prior_banks=old,source_references=refs,base_selection_sha256=H((R/'out/t3597/link-selection.json').read_bytes()),ticket_envelope_ms_per_presentation=61.3722304,production_changes=False,compiled=False,limitations=['Source capability and missing ownership contract, not evidence of actual guest overwrite or observed deadlock.','New CP repair and diagnostic ABI are outside scope; archive selection used only for analyzed production paths.'])
(O/'analysis.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(O/'contract.json').write_bytes(Path(__file__).with_name('contract.json').read_bytes())
print('PASS: selected archive members + receipts/blobs, imported-memory define, runtime selection, T3534 cached sources and prior ASC evidence')
print('Proven: root ownership. Unproven: general early return memory and producer closure. Ticket envelope 61.3722304ms/presentation; no global gain.')
