"""Build a directed wait-path bank from committed production method bodies.
PM4 and post-wait presentation/Vulkan work are controlled fixtures; no performance claim.
"""
import argparse, hashlib, json, pathlib, subprocess
p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--out',required=True);a=p.parse_args()
R=pathlib.Path(a.repo); O=pathlib.Path(a.out);O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2486');W.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','rev-parse','e1/t2486-cp-overlap']).decode().strip()
def blob(path):return subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',f'{commit}:{path}']).decode()
def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:
  n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
b=blob('renderer/base133/layers/01/backend.cpp');h=blob('renderer/base133/base/video_core/amdgpu/liverpool.h');l=blob('renderer/base133/layers/09/liverpool.cpp')
source_paths=['renderer/base133/layers/01/backend.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','renderer/base133/layers/09/liverpool.cpp','scripts/t2004/worker_bank.py','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/t2217_trace.h','renderer/base133/layers/01/t8_invalidation_queue.h','renderer/base133/layers/01/lift_videocore_abi.h']
sources={}
for path in source_paths:
 committed=blob(path);current=(R/path).read_text()
 assert current==committed, f'checkout differs from committed source: {path}'
 sources[path]=hashlib.sha256(committed.encode()).hexdigest()

# Reuse T2004's real worker fixture generator; do not execute its old tests or compiler.
ns={'__name__':'t2486_reuse','sys':__import__('sys')}
oldargv=__import__('sys').argv;__import__('sys').argv=['worker_bank',str(R),str(O)]
exec(blob('scripts/t2004/worker_bank.py').split("(W/'worker.cpp').write_text(cpp)")[0],ns)
__import__('sys').argv=oldargv
cpp=ns['cpp'].split('int main()')[0]
cpp='#include "t2217_trace.h"\n#include "t2004_owned_submit.h"\n#include "t8_invalidation_queue.h"\n#include <semaphore>\n#include <cstring>\n'+cpp
cpp=cpp.replace('void ProcessCommands(){}', 'std::queue<std::function<void()>> command_queue;\n'+block(l,'void Liverpool::ProcessCommands()').replace('void Liverpool::ProcessCommands()', 'void ProcessCommands()').replace('Common::UniqueFunction<void>','std::function<void()>'))
cpp=cpp.replace('#include <atomic>','#include <atomic>\n#include <functional>')
# Fixture PM4 body deliberately occupies CP until the test releases it.
cpp=cpp.replace('while(!allowed[d[0]])co_yield Task::promise_type::empty{};', 'while(!allowed[d[0]])std::this_thread::yield();co_yield Task::promise_type::empty{};')
cpp=cpp.replace(' void Start(){',block(h,'    void WaitGpuIdle()')+'\n'+block(h,'    bool IsGpuIdle()')+'\n'+block(h,'    template <bool wait_done = false>')+'\n u64 SubmitDone(){bool p=false;return SubmitOwnedGfx({},p);}\n void Start(){')
# Source bodies are extracted verbatim. Surrounding Vulkan presentation and shutdown
# tails are intentionally excluded: this bank identifies their prerequisite waits.
present_start=b.index(' return invoke("present"',b.index('extern "C" int lift_vc_present'))
present_end=b.index('  output_buffer',present_start)
present=b[present_start:present_end]
shutdown_start=b.index(' {ApiLock lock(api_mutex);',b.index('extern "C" void lift_vc_shutdown(){'))
shutdown_end=b.index('  shutdown=T8::PrepareShutdown',shutdown_start)
shutdown=b[shutdown_start:shutdown_end]
cpp+=r'''
namespace T8::Profile {
inline uint64_t Now(){return std::chrono::steady_clock::now().time_since_epoch().count();}
struct Scope{explicit Scope(std::atomic<uint64_t>&){}};
struct Snapshots{void Error(const char*,const char*){}} snapshots;
}
std::atomic<uint64_t> api_fail{},api_wait{},wait_gpu_idle_ns{},finish_ns{};
void require(bool v,const char* s){if(!v)throw std::runtime_error(s);}
struct Context {
 std::unique_ptr<AmdGpu::Liverpool> gpu=std::make_unique<AmdGpu::Liverpool>();
 T2004::Queue<AmdGpu::Liverpool> pending;
 std::array<std::optional<int>,3> buffers{1,1,1};
 std::jthread cache_writer;bool faulted=false;
 void wait_pending(){pending.Wait(*gpu);}
 // The first drain wait is verbatim; Vulkan tail is excluded from this bank.
 void drain(){wait_pending();gpu->SubmitDone();gpu->WaitGpuIdle();}
 ~Context(){gpu.reset();}
};
std::unique_ptr<Context> context;
'''
cpp=cpp.replace('#include <cstring>','#include <cstring>\n#include <optional>')
cpp+=block(b,'struct ApiLock {')+';\nstd::mutex api_mutex;\n'
cpp+=block(b,'Context& active()')+'\n'+block(b,'template<class F> int invoke(')+'\n'
cpp+=block(b,'static void run_on_gpu(')+'\nT8::InvalidationQueue invalidations;\nbool range(u64 a,u64 n){return a>=0x400000 && n<=0x1000000 && a+n<=0x2000000;}\n'
cpp+=block(b,'static void apply_invalidations(')+'\n'
# Fake rasterizer for actual invalidation method.
cpp=cpp.replace('std::atomic<unsigned> submits{},flushes{};', 'std::atomic<unsigned> submits{},flushes{},invalidates{};void InvalidateMemory(u64,size_t){++invalidates;}')
cpp=cpp.replace('std::jthread cache_writer;bool faulted=false;', 'Rasterizer raster;Rasterizer* rasterizer=&raster;std::jthread cache_writer;bool faulted=false;')
cpp+='int present_probe(uint32_t index){\n'+present+'return;\n });\n}\n'
cpp+='void shutdown_probe(){\n'+shutdown+'apply_invalidations(*context,true);context->drain();\n}\n}\n}\n'
cpp+=r'''
using namespace std::chrono_literals;
std::atomic<bool> command_entered{},command_release{};
void until(auto pred){auto end=std::chrono::steady_clock::now()+3s;while(!pred()){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}}
void reset(){context=std::make_unique<Context>();allowed[1]=false;allowed[2]=false;command_entered=false;command_release=false;invalidations.Open(0x400000,0x2000000);context->gpu->Start();}
void enqueue(u32 word=1){u32 source=word;LiftVcSpan d{0x500000,&source,1};context->pending.Enqueue(*context->gpu,context->faulted,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,range);source=3;}
void blocked(auto& f,const char* name){
 assert(f.wait_for(40ms)==std::future_status::timeout);
 assert(!api_mutex.try_lock()); // observer is a distinct thread from API caller
 assert(context->gpu->submit_mutex.try_lock());context->gpu->submit_mutex.unlock();
 printf("PASS %s: API caller blocked; api_mutex retained; submit_mutex available\n",name);
}
int main(){
 reset();enqueue();until([]{return probes.load()>0;});
 // A second batch is accepted while CP is executing the first one.
 auto submit=std::async(std::launch::async,[]{return invoke("submit",[]{enqueue(2);});});
 assert(submit.wait_for(1s)==std::future_status::ready&&submit.get()==0);assert(context->pending.Size()==2);
 puts("PASS submit: two owned batches admitted while first CP body occupied; no admission wait");
 auto p=std::async(std::launch::async,[]{return present_probe(0);});
 until([]{return !api_mutex.try_lock() ? true : (api_mutex.unlock(),false);});blocked(p,"present/ticket");
 allowed[1]=true;allowed[2]=true;assert(p.wait_for(3s)==std::future_status::ready&&p.get()==0);assert(context->pending.empty());context.reset();
 reset();allowed[1]=true;enqueue();assert(context->gpu->WaitSubmitTicket(1));
 context->gpu->SendCommand<false>([]{command_entered=true;while(!command_release)std::this_thread::yield();});until([]{return command_entered.load();});
 auto idle=std::async(std::launch::async,[]{return present_probe(0);});until([]{return !api_mutex.try_lock()?true:(api_mutex.unlock(),false);});blocked(idle,"present/CP-command-idle");
 command_release=true;assert(idle.wait_for(3s)==std::future_status::ready&&idle.get()==0);context.reset();
 reset();enqueue();until([]{return probes.load()>0;});assert(invalidations.Push(0x500000,4).state==T8::InvalidationQueue::State::Accepted);
 auto inv=std::async(std::launch::async,[]{return invoke("invalidate",[]{apply_invalidations(*context);});});until([]{return !api_mutex.try_lock()?true:(api_mutex.unlock(),false);});blocked(inv,"invalidation/SendCommand-true");
 // A second API caller demonstrably waits for api_mutex, not for its own CP ticket.
 const auto failures=api_fail.load();auto contender=std::async(std::launch::async,[]{return invoke("contender",[]{});});until([&]{return api_fail.load()>failures;});assert(contender.wait_for(20ms)==std::future_status::timeout);
 allowed[1]=true;assert(inv.wait_for(3s)==std::future_status::ready&&inv.get()==0);assert(contender.get()==0);assert(context->raster.invalidates==1);context.reset();
 reset();enqueue();until([]{return probes.load()>0;});auto close=std::async(std::launch::async,[]{shutdown_probe();});until([]{return !api_mutex.try_lock()?true:(api_mutex.unlock(),false);});blocked(close,"shutdown/drain-ticket");allowed[1]=true;assert(close.wait_for(3s)==std::future_status::ready);close.get();assert(context->pending.empty());context.reset();
 assert(probes==0);printf("PASS API contention observed: %llu waits; observer tid=%zu\n",(unsigned long long)api_fail.load(),std::hash<std::thread::id>{}(std::this_thread::get_id()));puts("PASS all wait-path scenarios; fixture only, no physical attribution");
}
'''
(W/'bank.cpp').write_text(cpp)
(O/'bank.cpp').write_text(cpp)
rows=[]
for sanitizer in ['plain','asan-ubsan','tsan']:
 flags={'plain':[],'asan-ubsan':['-fsanitize=address,undefined'],'tsan':['-fsanitize=thread']}[sanitizer]
 cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-I'+str(R/'renderer/base133/layers/01'),*flags,str(W/'bank.cpp'),'-o',str(W/sanitizer)]
 for phase,command in [('compile',cmd),('run',[str(W/sanitizer)])]:
  run=subprocess.run(command,capture_output=True,text=True,timeout=90)
  (O/f'{sanitizer}-{phase}.log').write_text(run.stdout+run.stderr)
  print(sanitizer,phase,run.returncode,(run.stdout+run.stderr)[-3500:],flush=True)
  rows.append(dict(sanitizer=sanitizer,phase=phase,command=command,returncode=run.returncode))
  if run.returncode:raise SystemExit(run.returncode)
(O/'bank.json').write_text(json.dumps(dict(status='PASS',commit=commit,sources=sources,commands=rows,generated_sha256=hashlib.sha256(cpp.encode()).hexdigest(),limits='Production publication/worker/ticket/command methods and backend wait prefixes; controlled PM4, no Vulkan/presentation tail; no physical attribution'),indent=2))
