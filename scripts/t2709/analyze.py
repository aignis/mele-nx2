"""Reproducible F4-V1+T2592 wait/ownership map; no renderer mutation or acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

BASE = '1322890a6d28708e1c55879b2825b3227c39711c'
ANCHORS = {
 'renderer/base133/layers/01/backend.cpp': ['void wait_pending()', 'void drain()', 'template<class F> int invoke', 'static void run_on_gpu', 'static void apply_invalidations', 'c.pending.Enqueue', 'extern "C" int lift_vc_present', 'c.presents.Acquire'],
 'renderer/base133/layers/01/t2004_owned_submit.h': ['void Retire(', 'void Wait(', 'while (batches.size()', 'const int result=capture', 'batch.ticket=gpu.SubmitOwnedGfx', 'if(published)faulted=true', 'copy.assign'],
 'renderer/base133/base/video_core/amdgpu/liverpool.h': ['bool WaitSubmitTicket', 'void SendCommand', 'sem.acquire()'],
 'renderer/base133/layers/09/liverpool.cpp': ['void Liverpool::ProcessCommands()', 'u64 Liverpool::SubmitOwnedGfx(', 'queue.submits.emplace(handle)', 'Wrong PM4 type', 'ProcessGraphics(indirect_buffer'],
 'runtime/switch/source/lift_videocore_bridge.c': ['static void bridge_acquire', 'static int capture_pairs', 'static int bridge_capture_words', 'lift_vc_submit_gfx_capture(stage', 'static void bridge_sink', 'lift_vc_present('],
 'runtime/switch/source/lift_render_job.c': ['if (sink && job.guest) sink'],
 'runtime/switch/source/lift_videoout.c': ['Synchronous flip', 'label_set(index, 0)', 'lift_equeue_trigger_flip(handle'],
}

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--bank',action='store_true');a=p.parse_args()
 root=a.root;work=Path(__file__).resolve().parents[2];out=root/'out/t2709';out.mkdir(parents=True,exist_ok=True)
 git=['git','-C',str(root)];sources={}
 for path,needles in ANCHORS.items():
  b=subprocess.check_output(git+['show',BASE+':'+path]);lines=b.decode().splitlines()
  # Verify the currently checked-out code before running any base bank.
  assert (work/path).read_bytes().replace(b'\r\n',b'\n') == b.replace(b'\r\n',b'\n'),path
  sources[path]=dict(sha256=sha(b),anchors=[dict(line=i,text=line.strip()) for i,line in enumerate(lines,1) if any(n in line for n in needles)])
 evidence={}
 for rel in ['metadata/tasks/T2538/reproduction.json','metadata/tasks/T2538/bank.json','out/t2675/analysis.json']:
  path=(work/rel) if rel.startswith('metadata/') else (root/rel);r=json.loads(path.read_text());evidence[rel]=dict(sha256=sha(path.read_bytes()),status=r.get('status'))
  if rel.endswith('analysis.json'):
   evidence[rel].update(base=r['base'],loss=r['input']['lost'],groups=[g for g in r['groups'] if g.get('reason') in ('cp_pending','equeue','api_completion')],limits=r['limits'])
 result=dict(task='T2709',status='MAP_AND_CHANGE_PLAN_ONLY_PENDING_R0',base_commit=BASE,sources=sources,evidence=evidence,
  waits=[
   dict(path='submit_gfx -> apply_invalidations -> run_on_gpu -> SendCommand<true>',thread='principal on accepted synchronous base',condition='nonempty invalidation queue',lifetime='batch ranges and lambda references live until binary semaphore returns',meaning='synchronous callback to CP; ProcessCommands is serviced during PM4, so not necessarily previous-ticket completion'),
   dict(path='Queue::Enqueue admission',thread='caller',condition='four batches or 64MiB aggregate capacity reached',meaning='wait oldest CP ticket; already no previous-batch wait while capacity available'),
   dict(path='lift_videoout -> lift_render_flip_at -> bridge_sink -> lift_vc_present',thread='principal on accepted synchronous base',condition='every visible flip',meaning='apply invalidations, wait all pending CP tickets, WaitGpuIdle, acquire GPU present slot and output; event and label release happen only after synchronous sink returns'),
   dict(path='shutdown/drain',thread='shutdown caller',condition='close/error',meaning='CP tickets, SubmitDone and idle precede resource destruction; preserve'),
   dict(path='api_mutex and bridge_lock',thread='caller',condition='contention',meaning='serialized ABI admission; removing locks alone introduces races')],
  ownership=[
   dict(object='guest DCB/CCB',owner='bridge staging borrows guest words during call; bridge_capture_words mallocs/copies once before ABI return',reuse='caller may overwrite original roots after capture',retire='shared owner retained in Queue Batch until CP FIFO completion'),
   dict(object='indirect PM4/CE nested command data',owner='guest arena, not transitively owned by current CopyOwner',reuse='unsafe if guest overwrites before CP decode; T2538 controlled reproduction demonstrates',retire='root ticket retention alone does not freeze these bytes'),
   dict(object='partially published batch',owner='Queue retains ticketless owner and faults context',reuse='never release on enqueue error after first published handle',retire='join consumers before release'),
   dict(object='shaders/textures/buffers',owner='existing guest and GPU resource machinery',reuse='not protected by copying command roots',retire='existing scheduler/resource timelines; CP ticket is not GPU completion')],
  minimal_change_plan=[
   'Reuse existing ApiFifo/CapturedSubmit from coherent22 and completion callback from T2595; port only required behavior to exact accepted base, preserving V1 driver and layouts. Do not merge old renderer archives or T2693.',
   'Capture and validate root DCB/CCB on caller before returning, once; transfer owner and complete indexed pairs into bounded FIFO with original budget. API worker owns pending queue, Vulkan calls and invalidation ordering; callbacks execute outside admission locks.',
   'R0 must decide indirect policy: version immutable command descendants before caller reuse; retain live reads for PM4-generated command buffers and cross-submit producer dependencies. Reuse T2538 machinery only if actual frame3 replay demonstrates validity. Blind recursive snapshots can freeze pre-producer garbage.',
   'Make present enqueue-only on caller; enqueue after prior submissions, associate flip completion with CP ticket; release labels/status/equeue events after valid corresponding present, including blank flips, failure and shutdown. Early signal would break lifetime.',
   'Keep queue capacity backpressure, sticky worker failures, partial-publication retention, invalidations order and shutdown drain. Do not convert synchronous lambda captures by reference into dangling asynchronous captures.',
   'No need to remove a per-batch wait from current Enqueue: it already overlaps when capacity exists. The minimum effective change spans ABI scheduling, indirect ownership and flip completion, not a deletion of wait_pending.'
  ],
  r0_required=dict(base='F4-V1+T2592 with V1 libouncevk identity',input='persistent real PM4 frame3 plus resource/capture provenance and hashes',replay='same input must pass base and reproduce historical F4-22 abort before evaluating fix',checks=['decoded PM4 header/address at failure and owning root/indirect edge','per-ticket order and descendant versions','PM4 producer writes, nested CE/DE dependencies and cross-submit generated buffers','two in-flight root reuses, close/error, partial publication, allocation failure','measure principal/CP overlap using real production path; synthetic bank is insufficient'],gate='R0 reproduction then correction; QEMU/check_nro/ISA/unique review before any NRO upload'),
  limits=['No implementation or physical performance acceptance in this map. Historical flip trace uses OLD driver and has 41 dropped records; cannot transfer wait magnitudes or claim measured overlap for current base.','Owners banks model PM4 producers/decoder and GPU tail; sanitizer PASS is not production renderer correctness.','T2693 untouched. No console access or upload.'])
 if a.bank:
  assert str(root).startswith('/'), '--bank runs in Linux/WSL'
  # Reuse actual existing production-bridge/backend bank, isolating its temporary and output directories.
  script=(work/'scripts/t2004/run_bank.py').read_text().replace("'/tmp/me1-build/t2004/bank'","'/tmp/me1-build/t2709/bank'")
  bankout=out/'bank';bankout.mkdir(exist_ok=True)
  runner=out/'bank-runner.py';runner.write_text(script)
  subprocess.run(['python3',str(runner),str(work),str(bankout)],check=True)
  result['base_bank']=json.loads((bankout/'bank.json').read_text())
  repro=(work/'scripts/t2538/reproduce.py').read_text().replace("ROOT / 'out/t2538'", "ROOT / 'out/t2709/indirect-reproduction'").replace("'/tmp/me1-build/t2538-repro'", "'/tmp/me1-build/t2709/repro'").replace('6410f4daf9cfc3743f11567be9df98be431606c0', BASE).replace("task='T2538'", "task='T2709'")
  runner=out/'indirect-runner.py';runner.write_text(repro)
  subprocess.run(['python3',str(runner)],check=True)
  result['current_base_indirect_reproduction']=json.loads((out/'indirect-reproduction/reproduction.json').read_text())
 (out/'map.json').write_text(json.dumps(result,indent=2)+'\n')
 print('T2709',result['status'],'source files',len(sources),'bank',result.get('base_bank',{}).get('status','not run'))

if __name__=='__main__':main()
