"""Record scoped F1 dependency and conditional overlap, without building a candidate."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');W=Path.cwd();O=R/'out/t3519'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=json.loads((R/'out/t3518/proposal.json').read_text());old=json.loads((R/'out/t3352/receipt.json').read_text())
for name,h in old['banks'].items():assert sha(R/'out/t3352/owners'/name)==h
sources=[]
for path in ['renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','renderer/base133/layers/01/backend.cpp','renderer/base133/layers/10/vk_scheduler.cpp']:
 b=subprocess.check_output(['git','show','a4bee97:'+path]);sources.append(dict(path=path,baseline_sha256=hashlib.sha256(b).hexdigest(),bank_source_sha256=sha(W/path),same_as_baseline=b==(W/path).read_bytes()))
result=dict(task='T3519',status='DEPENDENCY_PREVENTS_DRAIN_REMOVAL',proposal_sha256=sha(R/'out/t3518/proposal.json'),sources=sources,historical_banks_verified=old['banks'],directed_bank=json.loads((O/'worker-bank.json').read_text()),trace=[
 'WaitGpuIdle: all mapped submissions, queued callbacks, submit_done and active CP tail; cp_stopped is cancellation, not successful GPU completion.',
 'Owned GFX marker: nested CE/indirect tasks destroyed, OnSubmit/Flush, cp_submit_completed under submit_mutex; ticket does not close external SubmitGfx or SubmitAsc.',
 'SubmitAsc: detached task on mapped_queues[gnm_vqid], increments num_submits, no owned completion ticket; no selected-image producer association.',
 'ProcessCommands runs before round-robin task.resume; SendCommand<true> semaphore protects callback captures only, not completion of suspended tasks.',
 'prepare_output: TextureCache UpdateImage, Image::Transit TransferSrc, blit to slot; slot Wait protects previous slot GPU use only.',
 'Scheduler Flush queues recorded commands and timeline signal; image barriers and WSI semaphores order already recorded GPU work, not future CP recording.',
 'T3352 ownership banks protect command buffers; they do not prove image producer closure. New bank adds suspended queue-1 producer, stale read detector and premature release detector; retained drain passes. Fake image/PM4, not native Vulkan or game incidence proof.'
],replacement_required=[
 'At publication freeze a complete per-image producer set including aliasing, GFX/CE/indirect, ASC, external GFX and callbacks; prevent later unregistered writes until snapshot.',
 'Per-queue completion/fence for all those producers including callbacks after their final recording; ASC currently lacks the owned-ticket path. Wait relevant producers before enqueueing consumption.',
 'Order each final GPU write to image transfer read via the existing scheduler timeline/barriers, or explicit semaphore/ownership transfer if using a distinct Vulkan queue; CPU ticket is not GPU completion.',
 'Retain guest backing, cache image and command owners through their last actual consumers; retain destination slot until its submitted timeline tick. Test actual resource aliasing and dirty/cache cases before removal.'
],estimate=dict(credited_gain_ms_per_publication=0,measured_removable_wait_ms=None,conditional='Only independent producers excluded by a proven image dependency set can be overlapped. Required image-producer CP work remains before copy; synchronous output callback still occupies the same CP worker. Main-thread work can overlap only after API return.',model='Bound attributable saved wall time by independent CP tail hidden under subsequent useful main work, minus new dependency/recording stalls. Need same-publication timestamps and producer identity; no numerical positive estimate available.',residual_93_38_is_not_bound=True),no_production_changes=True,no_candidate_build=True,no_hosrun=True)
(O/'closure.json').write_text(json.dumps(result,indent=2));print(result['status'])
