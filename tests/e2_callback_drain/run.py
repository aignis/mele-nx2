"""Exercise real generated completion methods and real backend drain/shutdown bodies."""
import importlib.util,json,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
spec=importlib.util.spec_from_file_location('overlay',r/'scripts/t8_callback_drain_overlay.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def take(s,marker):
 a=s.index(marker);b=s.index('{',a);e=b+1;depth=1
 while depth:
  if s[e]=='{':depth+=1
  elif s[e]=='}':depth-=1
  e+=1
 return s[a:e]
new=(r/'renderer/switch_videocore/abi/backend.cpp').read_text();old=subprocess.check_output(['git','-C',str(r),'show','97bc1794:renderer/switch_videocore/abi/backend.cpp'],text=True)
base=Path('/home/icasula/e2-integration-09-b5-2c0-oom/out/callback-drain-build-20261124')
h=(base/'include/video_core/renderer_vulkan/vk_scheduler.h').read_text()
cpp=(base/'src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text();assert m.NORMAL in cpp and m.PRIORITY in cpp
submit=take(cpp,'void Scheduler::SubmitExecution(SubmitInfo& info)');assert submit.index('} // release submit_mutex before callbacks')<submit.index('PopPendingOperations();')
methods=take(h,'    void DeferOperation(')+take(h,'    void DeferPriorityOperation(')
fixture=r'''#include <atomic>
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <future>
#include <memory>
#include <mutex>
#include <queue>
#include <stdexcept>
#include <thread>
#include "t8_frame_profile.h"
#include "t8_shutdown_guard.h"
using u64=uint64_t;
using namespace std::chrono_literals;
namespace Common {template<class R>using UniqueFunction=std::function<R()>;void SetCurrentThreadName(const char*){} namespace Log {void Flush(){}}}
namespace vk {enum class Result {eSuccess};}
namespace Vulkan {
struct Scheduler {
 struct Master {std::atomic<bool> ready{true};void Refresh(){}bool IsFree(u64){return ready.load();}void Wait(u64){while(!ready.load())std::this_thread::yield();}} master_semaphore;
 struct PendingOp {Common::UniqueFunction<void> callback;u64 gpu_tick,ticket;};
 std::queue<PendingOp> pending_ops,priority_pending_ops;
 std::recursive_mutex pending_ops_mutex;
 std::mutex priority_pending_ops_mutex;
 std::condition_variable_any pending_ops_cv,priority_pending_ops_cv;
 u64 pending_ops_submitted{},pending_ops_completed{},priority_pending_ops_submitted{},priority_pending_ops_completed{};
 bool pending_ops_running{},pending_ops_failed{},negative_gc_callback_hold{},priority_pending_ops_stopped{},priority_pending_ops_failed{};
 std::thread::id pending_ops_owner;
 std::jthread priority_pending_ops_thread;
 static std::mutex submit_mutex;
 Scheduler(){priority_pending_ops_thread=std::jthread([this](std::stop_token s){PriorityPendingOpsThread(s);});}
 ~Scheduler(){priority_pending_ops_thread.request_stop();priority_pending_ops_cv.notify_all();priority_pending_ops_thread.join();}
 u64 CurrentTick(){return 1;}
 void Finish(){master_semaphore.ready=true;PopPendingOperations();}
 void PopPendingOperations();void PopPendingOperationsThrough(u64);void CheckDownloadDrainThread();void DrainCompletedDownloadOperations();void DrainAllDownloadOperations();void PriorityPendingOpsThread(std::stop_token);
''' + methods+r'''
};
std::mutex Scheduler::submit_mutex;
''' +m.NORMAL+'\n'+m.PRIORITY+r'''
}
static std::atomic<unsigned> destroyed{};
static std::atomic<uint64_t> drain_ns{};
struct Gpu {bool idle=true;void SubmitDone(){}void WaitGpuIdle(){}bool IsGpuIdle(){return idle;}};
struct Device {vk::Result waitIdle(){return vk::Result::eSuccess;}};
struct Instance {Device d;Device& GetDevice(){return d;}};
struct Pipeline {void Sync(){}};
struct Rasterizer {Vulkan::Scheduler *scheduler;Pipeline pc;void Finish(){scheduler->Finish();}Pipeline& GetPipelineCache(){return pc;}};
struct Context {
 void sample_memory(bool=false){}
 bool faulted=false;
 std::unique_ptr<Gpu> gpu=std::make_unique<Gpu>();
 std::unique_ptr<Vulkan::Scheduler> scheduler=std::make_unique<Vulkan::Scheduler>();
 std::unique_ptr<Rasterizer> rasterizer=std::make_unique<Rasterizer>(Rasterizer{scheduler.get()});
 std::unique_ptr<Instance> instance=std::make_unique<Instance>();
 DRAIN_BODY
 ~Context(){destroyed++;}
};
static std::unique_ptr<Context> context;
static std::mutex api_mutex;
using ApiLock=std::unique_lock<std::mutex>;
static void apply_invalidations(Context&,bool){}
static void require(bool x,const char *m){if(!x)throw std::runtime_error(m);}
static void clear_arena(){}
static void log_error(const char*,const char*){}
struct FatalExit{};
[[noreturn]]static void test_abort(){throw FatalExit{};}
SHUTDOWN_BODY
static void wait(std::atomic<bool>& v){auto until=std::chrono::steady_clock::now()+3s;while(!v.load()){assert(std::chrono::steady_clock::now()<until);std::this_thread::yield();}}
int main(int argc,char** argv){int mode=argc>1?std::atoi(argv[1]):0;Context c;auto& s=*c.scheduler;
 std::atomic<bool> entered{false},release{false};std::atomic<int> guest{0};
 auto callback=[&]{entered=true;while(!release.load())std::this_thread::yield();guest=73;};
 if(mode<=2){
  std::future<void> pump;
  if(mode==1)s.DeferPriorityOperation(callback);else s.DeferOperation(callback);
  if(mode==2)pump=std::async(std::launch::async,[&]{s.PopPendingOperations();});
  auto drained=std::async(std::launch::async,[&]{c.drain();});wait(entered);
  // Callback runs outside both queue mutexes; another thread can acquire them.
  assert(s.pending_ops_mutex.try_lock());s.pending_ops_mutex.unlock();assert(s.priority_pending_ops_mutex.try_lock());s.priority_pending_ops_mutex.unlock();assert(Vulkan::Scheduler::submit_mutex.try_lock());Vulkan::Scheduler::submit_mutex.unlock();
  assert(drained.wait_for(20ms)==std::future_status::timeout);assert(guest==0);release=true;drained.get();if(pump.valid())pump.get();assert(guest==73);assert(!c.faulted);
 }
 if(mode==3){c.gpu->idle=false;try{c.drain();assert(false);}catch(const std::runtime_error&){}assert(c.faulted);}
 if(mode==4||mode==5){std::atomic<bool> rejected{false};auto self=[&]{try{s.DrainCompletedDownloadOperations();}catch(const std::logic_error&){rejected=true;}};if(mode==4)s.DeferOperation(self);else s.DeferPriorityOperation(self);c.drain();assert(rejected);}
 if(mode==6){
  context=std::make_unique<Context>();auto *s2=context->scheduler.get();std::atomic<bool> n{false},p{false},rn{false},rp{false};std::atomic<int> ng{0},pg{0};
  s2->DeferOperation([&]{n=true;while(!rn.load())std::this_thread::yield();ng=11;});s2->DeferPriorityOperation([&]{p=true;while(!rp.load())std::this_thread::yield();pg=22;});
  auto pump=std::async(std::launch::async,[&]{s2->PopPendingOperations();});wait(n);wait(p);
  auto close=std::async(std::launch::async,[]{lift_vc_shutdown();});assert(close.wait_for(20ms)==std::future_status::timeout);assert(!destroyed);rn=true;pump.get();assert(close.wait_for(20ms)==std::future_status::timeout);rp=true;close.get();assert(ng==11&&pg==22&&!context&&destroyed==1);
 }
 if(mode==7){s.DeferPriorityOperation([]{throw std::runtime_error("callback failed");});try{c.drain();assert(false);}catch(const std::runtime_error&){}assert(c.faulted);}
 if(mode==8){context=std::make_unique<Context>();auto *raw=context.get();raw->gpu->idle=false;try{lift_vc_shutdown();assert(false);}catch(const FatalExit&){}assert(!context&&!destroyed);LiftVcShutdownStatus status{};assert(T8::Profile::snapshots.ReadShutdown(status)&&status.resources_abandoned&&status.drain_failed);delete raw;}
 // No buffer-cache victim selection is invoked in any case (zero victims).
 std::printf("CALLBACK_DRAIN_PASS mode=%d zero_gc_victims=1\n",mode);
}
'''
shut=take(new,'extern "C" void lift_vc_shutdown(){').replace('std::abort();','test_abort();')
commands=[]
def run(cmd,label,negative=False):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,cwd=r,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/(label+'.log')).write_text(p.stdout);commands.append({'command':cmd,'rc':p.returncode,'negative':negative});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert (p.returncode in (-6,134) and "Assertion" in p.stdout if negative else p.returncode==0),p.stdout[-3000:]
for tag,body in [('before',old),('after',new)]:
 code=fixture.replace('DRAIN_BODY',take(body,' void drain(){')).replace('SHUTDOWN_BODY',shut);file=out/(tag+'.cpp');file.write_text(code)
 run(['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),file,'-o',out/tag],tag+'-build')
 for mode in ([1,2] if tag=='before' else range(9)):run(['timeout','20',out/tag,str(mode)],tag+'-'+str(mode),tag=='before')
print('CALLBACK_DRAIN_REGRESSIONS_PASS',flush=True)
