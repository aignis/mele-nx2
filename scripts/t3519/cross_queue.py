"""Extend T2004/T3352 fake-PM4 worker bank: delayed cross-queue image producer."""
from pathlib import Path
import sys
r=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
s=(r/'scripts/t2004/worker_bank.py').read_text()
s=s.replace("/tmp/me1-build/t2004/worker", "/tmp/me1-build/t3519/worker")
# Preserve generator and production extraction; replace only test fixtures/main.
s=s.replace("(W/'worker.cpp').write_text(cpp)",r'''
cpp=cpp[:cpp.index('int main()')]+r"""
int main(){using AmdGpu::Liverpool;u32 a=1;Liverpool::CmdBuffer one{{&a,1},{}};
 Liverpool gpu;Rasterizer raster;gpu.rasterizer=&raster;bool published=false;
 auto ticket=gpu.SubmitOwnedGfx({&one,1},published);assert(published);
 // Queue 1 models a suspended ASC image writer, deliberately outside GFX ticket.
 {std::scoped_lock q(gpu.mapped_queues[1].m_access);
  auto task=gpu.Leaf(std::span<const u32>(&a,1));
  gpu.mapped_queues[1].submits.emplace(task.Detach());++gpu.num_submits;}
 gpu.num_mapped_queues=2;allowed[1]=true;gpu.Start();
 assert(gpu.WaitSubmitTicket(ticket));
 unsigned observed=99;bool premature_release=false;
 gpu.SendCommand<true>([&]{observed=image_value.load();premature_release=writer_live.load();});
 assert(observed==0 && premature_release); // mutation detector: ticket-only reads stale image
 assert(!gpu.IsGpuIdle());
 allow_writer=true;gpu.WaitGpuIdle();
 gpu.SendCommand<true>([&]{observed=image_value.load();premature_release=writer_live.load();});
 assert(observed==42 && !premature_release); // retained global drain closes producer
 puts("PASS: own ticket + synchronous callback consumes before ASC writer; releasing image then is premature; global drain closes writer");
}
"""
cpp=cpp.replace('#include <atomic>','#include <atomic>\n#include <functional>\n#include <semaphore>')
cpp=cpp.replace('namespace Common {','namespace Common {template<class T>using UniqueFunction=std::function<T()>;')
cpp=cpp.replace('std::atomic<bool> allowed[4]{};', 'std::atomic<bool> allow_writer{},writer_live{};std::atomic<unsigned> image_value{};std::atomic<bool> allowed[4]{};')
cpp=cpp.replace('std::array<Queue,1>', 'std::array<Queue,2>')
cpp=cpp.replace('void ProcessCommands(){}', 'std::queue<Common::UniqueFunction<void>> command_queue;\n'+block(h,'    void WaitGpuIdle()')+'\n'+block(h,'    bool IsGpuIdle()')+'\n template<bool wait_done=false>\n'+block(h,'    void SendCommand(')+'\n void ProcessCommands();')
cpp=cpp.replace('Task Leaf(std::span<const u32> d){Probe probe;', 'Task Leaf(std::span<const u32> d){Probe probe;if(curr_qid==1){writer_live=true;while(!allow_writer)co_yield Task::promise_type::empty{};image_value=42;writer_live=false;co_return;}')
cpp=cpp.replace(worker,block(s_source,'void Liverpool::ProcessCommands()')+'\n'+worker)
# No-op diagnostic APIs; production scheduling and synchronization remain verbatim.
cpp=cpp.replace('namespace AmdGpu {', 'namespace T2736 {template<class...T>void Emit(T...){} template<class T>auto Id(T p){return uintptr_t(p);} template<class...T>void Enter(T...){} template<class...T>void Leave(T...){} }\nnamespace T3018 {void Leave(){}template<class...T>void Enter(T...){} }\ntemplate<class T>auto r0p_ticket(T t){return t;}\n#define RV_CP_DONE 0\n#define RV_BIND 0\nnamespace AmdGpu {')
(W/'worker.cpp').write_text(cpp)
''')
# Keep source text separate from generator variable s.
s=s.replace("task=block(h,", "s_source=s\ntask=block(h,")
s=s.replace("limits='Fake PM4 body and queue allocation injection; production worker, publication, coroutine ownership and ticket code verbatim.'", "limits='Fake image/PM4; production Process/ProcessCommands/SendCommand/tickets/drain. Counterexample capability, not evidence that game ASC writes this image; no Vulkan execution.'")
exec(compile(s,str(r/'scripts/t2004/worker_bank.py'),'exec'))

