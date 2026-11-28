#!/usr/bin/env python3
"""Accredit T718 recovery bounds, preserving uncertainty about the failed image."""
from pathlib import Path
import hashlib,json,re,subprocess
root=Path(__file__).resolve().parents[2]
raw=Path('/home/icasula/e4-ftp-20261128/nro67-build-4abe23229653034e2f0bdc56129dd92e/d926166547d3e4f1491cb4f221583ae5')
up=Path('/home/icasula/e3-t5-f952-20261123/upstream')
out=root/'out/t718';out.mkdir(parents=True,exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fields(l):return dict(re.findall(r"([A-Za-z0-9_]+)=([^ ]+)",l))
lines=(raw/'t8-buffer.log').read_text().splitlines()
retry=fields(lines[-1]);sample=fields(next(l for l in reversed(lines) if 'event=memory_sample ' in l))
assert retry['first']==retry['retry']=='-2' and retry['wait']=='0'
assert retry['suballocations_freed']=='64' and retry['returned_to_driver']=='0'
assert retry['blocks_before']==retry['blocks_after']=='38'
denials=[fields(l) for l in lines if 'event=vkAllocateMemory ' in l][-12:]
assert all(r['admitted']=='0' and r['global_bytes']=='2337636352' and r['limit_bytes']=='2361393152' for r in denials)
sizes=sorted(set(int(r['size']) for r in denials));assert sizes==[44761088,67108864]
margin=2361393152-2337636352
files=['renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp',
       'renderer/switch_videocore/nro32/src/video_core/texture_cache/image.cpp',
       'renderer/switch_videocore/diagnostics/t249_oom_retry.h',
       'renderer/switch_videocore/diagnostics/t198_prealloc_drain.h',
       'renderer/switch_videocore/diagnostics/t514_budget.h']
for n in files:
 original=subprocess.check_output(['git','-C',str(root),'show','06e4f26d:'+n])
 assert hashlib.sha256(original).hexdigest()==sha(root/n)
tex=(root/files[0]).read_text().split('#else',1)[0] # active Switch constructor branch
assert '1900ULL' in tex and '2050ULL' in tex and '2200ULL' in tex
tex=(root/files[0]).read_text()
assert 'size_t remaining = 64;' in tex and 'old.tick_accessed_last >= scheduler.CurrentTick()' in tex
assert 'True(old.flags & ImageFlagBits::GpuModified)' in tex
assert 'T249::retiring_old ? 0 : T249::Epoch()' in tex
prior_path=Path('/home/icasula/e1-t514-evidence/m1-admission/results.json')
prior=json.loads(prior_path.read_text())
assert prior['summary']['same_tick']['returned']==[1048576]
fixture=root/'renderer/switch_videocore/tests/t249_oom_fixture.cpp'
assert 'VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT' in fixture.read_text()
uimage=up/'src/video_core/texture_cache/image.cpp'
uvma=up/'externals/vma/include/vk_mem_alloc.h'
assert 'Failed allocating image' in uimage.read_text() and 'T249' not in uimage.read_text()
assert '(hadEmptyBlockBeforeFree || budgetExceeded) && canDeleteBlock' in uvma.read_text()
bank=json.loads((out/'bank.json').read_text());assert bank['status']=='PASS'
runs={r['mode']:r for r in bank['runs']}
assert runs['batch64']['freed']=='64' and runs['batch64']['returned']=='0' and runs['batch64']['result']=='-2'
assert runs['all_eligible']['returned']=='16777216' and runs['all_eligible']['result']=='0'
assert runs['empty_retained']['after_allocations']=='0' and runs['empty_retained']['retained_empty_bytes']=='8388608'
result={
 'status':'PASS','base':'06e4f26d','run':raw.name,'evidence':'Physical log analysis + native real Vulkan/VMA image bank; no Switch validation of proposed policy',
 'allocation':{'requested_vkAllocateMemory_bytes':sizes,'margin_bytes':margin,'minimum_new_capacity_deficit_bytes':sizes[0]-margin,
               'margin_MiB':margin/1048576,'sizes_MiB':[s/1048576 for s in sizes],
               'caveat':'These are physical block/dedicated allocation requests, not a captured image descriptor or guest image size; size=0 in image T249 call is a telemetry placeholder.'},
 'recovery':retry,
 'failure_point':'After successful wait and pending-operation drain, 64 fewer VMA suballocations but same 38 blocks and same 2337636352 committed bytes. Both attempts denied before driver on types 0/1/2. First-return and single-retry policy ends with -2.',
 'memory_scopes':{
  'buffer_active_pending':'active_bytes=0/pending_bytes=0 measure BufferCache counters, not all texture allocations or image deferred destructions. Imported arena is separate. They do not establish no live GPU resources.',
  'actual_resident':'38 VMA blocks remain, 435 suballocations after drain. No return to driver, no credit to T514; kept_young=0 excludes that guard as the counted obstruction for this recovery.',
  'last_sample':sample,
  'sample_unallocated_inside_blocks_bytes':int(sample['vma_block_bytes'])-int(sample['type0_used'])-int(sample['type1_used'])-int(sample['type2_used']),
  'sample_caveat':'Last sample precedes final recovery. Slack is not certified contiguous, compatible with requested memory type/alignment, empty blocks or returnable capacity. tex_image_bytes uses guest_size rounding, not physical residency.',
  'unknowns':'64 freed suballocations are not proof of 64 image evictions, collector quota exhaustion or empty blocks. Need eligible/evicted/skipped counts and block occupancy.'},
 'current_policy':{
  'Switch_GC_default_MiB':[1900,2050,2200],
  'note':'2600/2850/3100 source constants are in inactive non-Switch branch. GC overlay scales thresholds; do not infer mode from source defaults.',
  'normal':'Age-based GC with 10/20/40 deletions, downloads only for supported linear images under pressure. Actual run tex_visited=446, skipped=166, evicted=280 by last sample: GC did execute.',
  'emergency':'One collector pass, at most64 eligible images older than gc_tick; excludes current scheduler tick, GpuModified and overlap candidates. Flush unless vertex-state bound; wait500ms, drain, single retry. No capacity/deficit or compatible-hole target.',
  'allocator':'T514 global2252MiB independent of VMA per-heap budget. VMA may keep first empty block per memory-type/pool unless its own budgetExceeded; fragmented nonempty blocks cannot be released. This is mechanism evidence, not proof that an empty block existed in run67.'},
 'upstream_comparison':{
  'tree':str(up),'revision':subprocess.check_output(['git','-C',str(up),'rev-parse','HEAD'],text=True).strip(),
  'image':'Upstream UniqueImage::Create directly vmaCreateImage then ASSERT_MSG: no post-OOM image retry. Reuse existing GC/download/deferred deletion + VMA block/suballocation reuse and dedicated/block-size fallbacks; no new unsafe destruction or moving live images.',
  'prior_bank':{'path':str(prior_path),'sha256':sha(prior_path),'limitation':'T514 six-case bank used dedicated buffers. It credits1MiB release for1 free; does not cover fragmented image suballocations or retained empty blocks.'},
  'upstream_hashes':{str(p):sha(p) for p in [uimage,uvma,up/'src/video_core/texture_cache/texture_cache.cpp']}},
 'minimal_generic_proposal':{
  'status':'Candidate policy proved only in controlled bank; not implemented in runtime, not a claim it fixes run67.',
  'change':'Replace the emergency64 object cutoff with one bounded snapshot of eligible old clean images, respecting the existing exclusions and epoch guard. Bound collection by snapshot length and a shared recovery time budget; drain once and retry once. Count actual frees/returned blocks and record whether snapshot or budget was exhausted.',
  'why':'Object count alone has no relation to the compatible hole or physical block capacity needed. A single64 pass may free only scattered suballocations. More safe candidates can empty blocks without raising global cap.',
  'boundaries':'Do not download GPU-modified images inside OOM callback, call whole GC recursively, defragment live images, free current draw resources, bypass VMA budgets/cap or remove assertion. Preserve callback/nesting/bound-vertex safety. If eligible snapshot exhausted with no room, return same OOM.',
  'request_awareness':'Capture exact requirements and denied block size; judge recovery by retry success and compatible space/actual returned blocks, not guest bytes. Lowering normal GC thresholds alone is not accredited by this run.',
  'falsifier':'If all safe candidates are exhausted or excluded live images pin blocks, this proposal cannot recover; pinned bank remains -2. Physical64 cutoff was reached only if new counters prove it.'},
 'bank':bank,
 'bounded_capture_needed':{
  'trigger':'First image OOM and final retry only; fixed TLS context, atomic sequence ID, no allocation, VMA statistics or I/O inside vkAllocateMemory/VMA callbacks.',
  'descriptor':'From Image constructor before Create: image ID/UID, guest address+guest_size, VkImageCreateInfo extent/format/mips/layers/samples/tiling/usage/flags. Query vkGetDeviceImageMemoryRequirements into stack data on OOM outside VMA lock (size/alignment/memoryTypeBits + dedicated requirements).',
  'correlation':'Pass seq through T249 report and reserve wrapper; copy last denied size/type/admitted/committed/limit into fixed context, publish after call returns. Keep primary VkResult.',
  'collector':'Before/after eligible and scanned counts, freed count, quota/budget exhausted; disjoint skip counts current-tick/overlap/GpuModified/not-old; image retirement queue counts/ticks separate from BufferCache.',
  'layout':'Use fixed64-entry ledger of real VkDeviceMemory allocations/frees (handle/type/size, overflow counts), fed by existing hooks with no heap or I/O. Outside VMA lock, capture up to512 live image backings via vmaGetAllocationInfo (deviceMemory/offset/size/ID/eligibility), and vmaCalculateStatistics per-type blockBytes/allocationBytes/unusedRangeSizeMax. Include other allocation coverage counts. Partial ledgers cannot prove blocks empty; mark unknown. Avoid vmaBuildStatsString because it allocates.',
  'publication':'One <=64KiB failure batch per recovery, explicit overflow/truncation and source clocks; no per-frame dump or unbounded JSON allocation. Capture cannot guarantee completeness beyond caps; mark unavailable. Reuse t196/T537 fatal batch.'
 },
 'source_hashes':{n:sha(root/n) for n in files},
 'raw_hashes':{n:sha(raw/n) for n in ['t8-buffer.log','t272-stages.log','t8-fatal.log']}}
(out/'analysis.json').write_text(json.dumps(result,indent=2)+chr(10))
print('PASS T718 evidence + upstream comparison + falsifiable proposal: '+str(out/'analysis.json'))
