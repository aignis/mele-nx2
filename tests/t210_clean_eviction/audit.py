#!/usr/bin/env python3
"""Record exact19 source/binary evidence for why clean eviction is not offered.
Read-only: no GC patch is applied. Run run.py first for deterministic controls.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for x in ['upstream','overlay','scheduler','elf','delivery','out']:p.add_argument('--'+x,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);r=Path(__file__).resolve().parents[2]
def sha(f):
 with f.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def evidence(f,token,lines):
 text=f.read_text();start=text.index(token);line=text[:start].count('\n')+1
 return dict(path=str(f),sha256=sha(f),line=line,excerpt='\n'.join(text[start:].splitlines()[:lines]))
sources=dict(
 writer=evidence(r/'runtime/switch/source/lift_fast_libc.c','uint64_t lift_fast_memcpy',4),
 hle_depth=evidence(r/'runtime/switch/source/lift_threads.c','static _Thread_local unsigned g_hle_depth',13),
 notifications=evidence(r/'renderer/switch_videocore/include/t8_invalidation_queue.h',' Attempt Push',16),
 session=evidence(r/'renderer/switch_videocore/include/t8_invalidation_queue.h',' void Open',1),
 mapped=evidence(r/'renderer/switch_videocore/include/t8_guest_memory.h','inline bool Mapped',5),
 arena_mapping=evidence(r/'renderer/switch_videocore/abi/backend.cpp','  T8::mapped={{',1),
 slot_id=evidence(a.upstream/'src/common/slot_vector.h','struct SlotId',13),
 cpu_flags=evidence(a.upstream/'src/video_core/buffer_cache/memory_tracker.h','    bool IsRegionCpuModified',9),
 gpu_flags=evidence(a.upstream/'src/video_core/buffer_cache/memory_tracker.h','    bool IsRegionGpuModified',9),
 delete=evidence(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp','void BufferCache::DeleteBuffer',15),
 unregister=evidence(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp','    } else {\n        total_used_memory -=',7),
 synchronize=evidence(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp','bool BufferCache::SynchronizeBuffer',17),
 deferred=evidence(a.upstream/'src/video_core/renderer_vulkan/vk_scheduler.h','    void DeferOperation',4),
 pending=evidence(a.scheduler/'src/video_core/renderer_vulkan/vk_scheduler.cpp','void Scheduler::PopPendingOperations',9))
assert 'memmove(' in sources['writer']['excerpt'] and 'lift_vc_invalidate_checked' in sources['writer']['excerpt']
assert 'u32 index' in sources['slot_id']['excerpt']
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
asm=subprocess.run([objdump,'-d','--disassemble=lift_fast_memcpy',str(a.elf)],check=True,capture_output=True,text=True).stdout
(a.out/'lift_fast_memcpy.asm').write_text(asm)
calls=[(i,line.strip()) for i,line in enumerate(asm.splitlines()) if re.search(r'\bbl\b',line)]
copy=next(i for i,line in calls if re.search(r'<mem(?:cpy|move)>',line))
notify=next(i for i,line in calls if '<lift_vc_invalidate_memory>' in line)
assert copy<notify
delivery=json.loads(a.delivery.read_text());assert delivery['elf']['sha256']==sha(a.elf), 'ELF differs from19 delivery'
result=dict(delivery=dict(build_id=delivery['build_id'],nro_sha256=delivery['nro']['sha256'],manifest_sha256=sha(a.delivery)),base='313d3753',decision='NO active clean-buffer eviction candidate',
 binary=dict(path=str(a.elf),sha256=sha(a.elf),copy_before_invalidation=True,calls=calls),sources=sources,
 guarantees_present=[
 'BufferCache mutation is GPU command-processor owned; no new collector thread should mutate its tables.',
 'DeleteBuffer unregisters BDA and ranges before deferring slot destruction to the current GPU tick.',
 'Scheduler PopPendingOperations refreshes the master semaphore and runs callbacks only for completed ticks.',
 'CPU/GPU dirty flags have tracker-local locks. These protect metadata; they do not exclude guest stores.'],
 guarantees_missing=[
 'No range writer admission/exclusion protocol visible before the first guest/HLE store; notifications follow the copy. Empty queue, a clean dirty flag, barriers or hash equality cannot establish no active writer.',
 'lift_hle_enter uses thread-local depth and progress accounting, not a collector-visible exclusion lease.',
 'NRO Mapped describes the contiguous arena, not logical mapping lifetime or permissions. The runtime unmap completion is a post-operation invalidation, not an allocation generation.',
 'SlotId is only an index. A saved ID/address/size tuple can match a replacement slot after destruction; add a lifetime nonce or pin against slot reuse.',
 'CP FIFO ownership alone does not park guest writers or CPU services; api_mutex is not acquired around their memory stores.'],
 conditions_before_any_future_candidate=[
 'Either implement fully covered range write/lifetime leases or establish a real all-producer quiescent boundary. Coverage must include lifted scalar/vector/atomic stores, HLE, IO and callback writers, not just fast libc.',
 'Acquire candidate admission and revalidate generation, slot, address, size, mapping and CPU/GPU dirty flags without a TOCTOU window. Exclude required/expanded merge union, current bindings and DMA/BDA users.',
 'Preserve GPU-authoritative data by refusing GPU-modified candidates. Any writeback design needs separate ordering with CPU writers and unmap/reuse.',
 'Reset CPU modification tracking/dirty-scanner state so the next newly allocated GPU buffer reloads guest RAM; deleting the buffer alone does not create an upload.',
 'Remove current bindings/BDA/tracking only on CP, fence the last use INCLUDING unsubmitted commands and removal commands, then destroy. Never wait with a lease that a GPU/guest callback needs.',
 'Do not count total_used_memory decrement or deferred logical retirement as physical recovery; measure allocator release/vkFreeMemory after the completion signal.',
 'Before console: run covered and uncovered writer negative controls, map/slot ABA, GPU-dirty exclusion, stalled-GPU last-use, deterministic content reload, and physical allocated/pending/freed accounting under reduced budget.'],
 scope='Read-only proof of missing preconditions and deterministic negative controls, not proof of an observed19 corruption. No buffers evicted; zero bytes reclaimed; no new NRO.',
 handoff='/home/icasula/e1-t210-evidence/shader-handoff.json')
(a.out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(decision=result['decision'],elf_sha256=result['binary']['sha256'],copy_before_invalidation=True,sources=len(sources))))
