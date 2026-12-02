"""Exercise the actual Switch scheduler retirement bodies against a fake driver."""
import pathlib, re, subprocess, json, sys
R=pathlib.Path(sys.argv[1]); O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
s=(R/'renderer/base133/layers/10/vk_scheduler.cpp').read_text().split('#else')[0] if False else (R/'renderer/base133/layers/10/vk_scheduler.cpp').read_text()
a=s.index('void Scheduler::PopPendingOperations()');b=s.index('void Scheduler::AllocateWorkerCommandBuffers()',a);bodies=s[a:b]
assert 'Refresh' not in bodies.split('void Scheduler::PopPendingOperationsCached()')[1]
r=(R/'renderer/base133/layers/01/vk_rasterizer.cpp').read_text()
assert r.count('scheduler.PopPendingOperationsCached();')==8 and 'scheduler.PopPendingOperations();' not in r
for line in r.splitlines():
 if line.lstrip().startswith(('T577Draw(', 'T577Mark(', 't537_work(')):raise AssertionError(line)
assert s.index('master_semaphore.Refresh();',s.index('void Scheduler::SubmitExecution(')) < s.index('PopPendingOperationsCached();',s.index('void Scheduler::SubmitExecution('))
for f in ['t32_drain.h','t249_oom_retry.h','t198_prealloc_drain.h']:
 t=(R/'renderer/base133/layers/10'/f).read_text();assert 'scheduler.PopPendingOperations()' in t or 'scheduler->PopPendingOperations()' in t
cpp=r'''
#include <cassert>
#include <functional>
#include <queue>
#include <mutex>
#include <stdexcept>
namespace T249 { int epochs=0,depth=0;void OnPop(){++epochs;}struct CallbackScope {CallbackScope(){++depth;}~CallbackScope(){--depth;}}; }
namespace T272 {struct Caller {Caller(const char*){}};}
struct Master {unsigned observed=0,device=0,queries=0;bool lost=false;void Refresh(){++queries;if(lost)throw std::runtime_error("DeviceLost");observed=device;}bool IsFree(unsigned t){return t<=observed;}};
struct Op {unsigned gpu_tick;std::function<void()> callback;};
struct Scheduler {Master master_semaphore;std::mutex pending_ops_mutex;std::queue<Op> pending_ops;void PopPendingOperations();void PopPendingOperationsCached();};
'''
cpp+=bodies
cpp+=r'''
int main(){Scheduler s;unsigned freed=0;
for(unsigned tick=1;tick<=1000;++tick)s.pending_ops.push({tick,[&]{assert(T249::depth==1);++freed;}});
s.master_semaphore.device=500;for(int i=0;i<10000;++i)s.PopPendingOperationsCached();assert(freed==0&&s.master_semaphore.queries==0);
s.PopPendingOperations();assert(freed==500&&s.master_semaphore.queries==1);
for(int i=0;i<10000;++i)s.PopPendingOperationsCached();assert(freed==500&&s.pending_ops.size()==500);
// A timeout does not advance the observed tick: no premature retirement.
s.master_semaphore.device=500;s.PopPendingOperations();assert(freed==500);
// Driver failure preserves queued resources and unwinds callback scope and mutex.
s.master_semaphore.lost=true;try{s.PopPendingOperations();assert(false);}catch(const std::runtime_error&){}assert(freed==500&&T249::depth==0);
assert(s.pending_ops_mutex.try_lock());s.pending_ops_mutex.unlock();
s.master_semaphore.lost=false;s.master_semaphore.device=1000;s.PopPendingOperations();assert(freed==1000&&s.pending_ops.empty());
s.PopPendingOperations();s.PopPendingOperationsCached();assert(freed==1000&&T249::depth==0);
}
'''
(O/'bank.cpp').write_text(cpp);subprocess.run(['g++','-std=c++20','-O2','-pthread',str(O/'bank.cpp'),'-o',str(O/'bank')],check=True);subprocess.run([str(O/'bank')],check=True)
result=dict(status='PASS',actual_scheduler_bodies=True,callbacks=1000,cached_pops=20001,cases=['stale tick','completed FIFO exactly once','empty queue','timeout/no progress','DeviceLost preserves queue','scope/mutex unwinding','explicit recovery refresh','submit refresh before cached drain','8 draw/dispatch sites cached','all per-object diagnostics gated'],limits=['Fake driver; no Vulkan execution or physical validation.'])
(O/'bank.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
