#!/usr/bin/env python3
"""Record the bounded exact104 callback audit; fail on new IRQ registrations.
Evidence complements queue tests. It does not claim whole guest-memory coherence.
"""
import hashlib
import json
from pathlib import Path
import argparse

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
    files={};sites=[];registrations=[]
    commands=[x['original_command'] for x in plan if 'original_command' in x]
    runtime=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1214-compose/runtime-commands.json').read_text())
    commands+=list(runtime.values())
    for c in commands:
        p=Path(c[c.index('-c')+1]);s=p.read_text(errors='replace');files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
        for i,l in enumerate(s.splitlines()):
            if 'DeferPriorityOperation(' in l: sites.append(dict(path=str(p),line=i+1,text=l.strip()))
            if 'IrqC::Instance()->Register' in l: registrations.append(dict(path=str(p),line=i+1))
    # The remaining 104 runtime objects are inherited from 84. Its sealed source
    # snapshot must also have no user of the C++ IRQ controller.
    sealed=Path('/home/icasula/e2-t1214-profiler/out/t1214/effective84/home/icasula/e2-t72-all-in-one/runtime')
    assert sealed.is_dir()
    inherited_runtime=[]
    for p in sealed.rglob('*'):
        if p.suffix not in ['.c','.cpp','.h'] or not p.is_file(): continue
        files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest();inherited_runtime.append(str(p))
        assert 'IrqC::' not in p.read_text(errors='replace'),str(p)
    assert not registrations,registrations
    base=Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree')
    headers=['core/memory.h','core/platform.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_scheduler.h','t662_eos.h']
    for n in headers:
        p=base/n;files[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(dict(
        task='T1259 (retorno de publicaciones)',sources=files,priority_sites=sites,irq_registrations_in_compiled_sources=registrations,inherited_runtime_sources=inherited_runtime,
        proof=[
            'Scheduler::PriorityPendingOpsThread is the sole consumer; pop under mutex, release mutex, wait exact op.gpu_tick, invoke callback to return, then next pop.',
            'Witness inserted after publication in the same FIFO before Flush; extracted predecessors finish on sole consumer before witness can execute.',
            'CP Process releases submit_mutex and queue.m_access before task.handle.resume; SendCommand<false> only enqueues invalidation and never waits on CP.',
            'Switch MemoryManager::TryWriteBacking is a bounds check and memcpy, with no CP dispatch/wait.',
            'EOP/RELEASE_MEM callback publishes label and signals IRQ synchronously; no IRQ registrations in the 101 compiled graphics sources or five rebuilt104 runtime sources.',
            'Other FIFO predecessors: texture readbacks call TryWriteBacking; backend/EOP/GDS sentinels only release semaphores; screenshot callbacks use readback/PNG/filesystem/notification, not CP execution.',
            'All predecessor ticks are <= witness tick on recording owner, and are submitted by the existing Flush; the witness adds no Finish.',
            'Shared witness lifetime includes timeout path; timeout journals explicit failure and aborts, never accepted as completion.'
        ],
        covered='Return of prior priority callbacks on the same scheduler, including extracted callbacks; publication CPU label write and IRQ handler return; prior queued texture readback copies.',
        excluded=[
            'InvalidateMemory commands queued by EOP/RELEASE_MEM with SendCommand<false>: enqueued before publication callback returns, execution remains after CP resumes.',
            'Regular pending_ops FIFO and callbacks on other schedulers, presenter work, later callbacks and future submissions.',
            'Direct guest/HLE/CPU label writers, immediate no-rasterizer EOP, immediate EOS, GDS RELEASE_MEM fallback, DMA/WRITE_DATA writers.',
            'Arbitrary shader writes into imported guest arena, host noncoherent invalidation, buffer cache/download visibility beyond existing callbacks and batch barriers.',
            'Screenshot/readback callbacks may block on filesystem; explicit witness timeout is fatal, not evidence of a CP dependency.'
        ],
        limitations='Closed exact104 producer; any new priority callback or IRQ registration requires re-audit. QEMU validates CPU FIFO only; Horizon/Vulkan and physical DeviceLost outcome remain unvalidated.'
    ),indent=2)+'\n')
    print('PASS callback audit:',len(commands),'compiled sources,',len(sites),'priority call sites; no IRQ registrations')
if __name__=='__main__':main()
