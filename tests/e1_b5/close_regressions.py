
from pathlib import Path
import subprocess,json,sys,os
p=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False);commands=[]
def run(cmd,label,negative=False):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,cwd=p,capture_output=True,text=True)
 (out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,label=label,rc=r.returncode,negative=negative));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,flush=True)
 assert (r.returncode!=0 if negative else r.returncode==0),(r.stdout+r.stderr)[-4000:]
for old in [True,False]:
 tag='before' if old else 'after'
 s=subprocess.check_output(['git','show','c0a15465:renderer/switch_videocore/abi/backend.cpp'],cwd=p,text=True) if old else (p/'renderer/switch_videocore/abi/backend.cpp').read_text()
 actual_invoke=s[s.index('template<class F> int invoke'):s.index('void clear_arena')]
 apply=s[s.index('static void apply_invalidations'):s.index('static void output_buffer')]
 entry=s[s.index('extern "C" void lift_vc_invalidate_memory'):s.index('extern "C" int lift_vc_profile_error_snapshot')]
 # Include new public status wrappers when present, without duplicating implementation.
 shut=s[s.index('extern "C" void lift_vc_shutdown_set_fatal_sink') if not old else s.index('extern "C" void lift_vc_shutdown(){'):s.index('\n#endif // !T8B_SUBMIT_TEST')]
 shut=shut.replace('std::abort();','test_abort();')
 fixture=r'''#include <atomic>
#include <cassert>
#include <cstdint>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <new>
#include <cstdio>
#include <cerrno>
#include "t8_frame_profile.h"
#include "t8_shutdown_guard.h"
#include "t8_invalidation_queue.h"
using u64=uint64_t;
namespace vk {enum class Result {eSuccess};}
static unsigned apply_calls,drain_calls,destroyed,cleared,run_calls,fail_at;
static bool pending,throw_drain,fatal_called,throw_sink,expect_apply_error=true;
static int throw_apply;
static std::mutex api_mutex;
using ApiLock=std::unique_lock<std::mutex>;
T8::InvalidationQueue invalidations;
struct Scanner {void NotifyExternalChange(){}};
struct Pipeline {void Sync(){}};
struct Rasterizer {Scanner scanner;Pipeline pc;void InvalidateMemory(u64,u64){apply_calls++;if(throw_apply==2)throw 42;if(throw_apply)throw std::runtime_error("apply exception");}auto& GetDirtyScanner(){return scanner;}auto& GetPipelineCache(){return pc;}};
struct Device {auto waitIdle(){return vk::Result::eSuccess;}};
struct Instance {Device d;auto& GetDevice(){return d;}};
struct Context {bool faulted=false;Rasterizer r;Instance i;Rasterizer* rasterizer=&r;Instance* instance=&i;
 void drain(){drain_calls++;if(throw_drain)throw std::runtime_error("drain exception");pending=false;}
 ~Context(){assert(!pending);assert(drain_calls);destroyed++;}
};
static std::unique_ptr<Context> context;
static auto& active(){if(!context||context->faulted)throw std::runtime_error("faulted");return *context;}
static bool range(u64 a,u64 n){return a<10000&&n<=10000-a;}
static void require(bool b,const char* m){if(!b)throw std::runtime_error(m);}
static void log_error(const char*,const char*){}
static void clear_arena(){cleared++;}
namespace Common::Log {static void Flush(){}}
struct FatalExit{};
[[noreturn]]static void test_abort(){fatal_called=true;throw FatalExit{};}
template<class F> void run_on_gpu(Context&,F f){if(++run_calls==fail_at)throw std::bad_alloc();f();}
'''+actual_invoke+apply+entry+shut+r'''
static void reset(){assert(!context);apply_calls=drain_calls=destroyed=cleared=run_calls=fail_at=0;pending=true;throw_apply=throw_drain=fatal_called=false;invalidations.Open(0,10000);T8::Profile::snapshots.Reset();context=std::make_unique<Context>();}
static void sink(const LiftVcShutdownStatus* s,void*){
 assert(s->resources_abandoned&&s->drain_failed&&bool(s->apply_failed)==expect_apply_error);
 assert(!destroyed&&pending&&context==nullptr);assert(api_mutex.try_lock());api_mutex.unlock();
 LiftVcShutdownStatus read;assert(T8::Profile::snapshots.ReadShutdown(read));assert(bool(read.apply_failed)==expect_apply_error&&read.drain_failed);if(throw_sink)throw std::bad_alloc();
}
int main(int argc,char** argv){int test=argc>1?std::atoi(argv[1]):0;reset();
 if(test==0){invalidations.Push(UINT64_MAX-1,4);lift_vc_shutdown();assert(drain_calls==1&&destroyed==1&&!pending);}
 if(test==1){invalidations.Push(8,4);throw_apply=true;lift_vc_shutdown();assert(drain_calls==1&&destroyed==1&&!pending);}
 if(test==2){
  invalidations.Push(UINT64_MAX-1,4);throw_drain=true;Context* raw=context.get();T8::Profile::snapshots.SetFatalSink(sink,nullptr);
  try{lift_vc_shutdown();assert(0);}catch(const FatalExit&){}
  assert(fatal_called&&drain_calls==1&&destroyed==0&&pending&&!context);
  LiftVcShutdownStatus status;assert(T8::Profile::snapshots.ReadShutdown(status));assert(status.apply_error[0]&&status.drain_error[0]);
  assert(api_mutex.try_lock());api_mutex.unlock();pending=false;delete raw; // only test harness reclaims the mock after proving no production destructor
 }
 if(test==6){invalidations.Push(8,4);throw_apply=2;lift_vc_shutdown();assert(drain_calls==1&&destroyed==1&&!pending);LiftVcShutdownStatus s;assert(T8::Profile::snapshots.ReadShutdown(s)&&s.apply_failed&&s.apply_error[0]);}
 if(test==7||test==8){throw_sink=test==8;throw_drain=true;expect_apply_error=false;Context* raw=context.get();T8::Profile::snapshots.SetFatalSink(sink,nullptr);
  try{lift_vc_shutdown();assert(0);}catch(const FatalExit&){}assert(fatal_called&&pending&&!destroyed&&!context);pending=false;delete raw;}
 if(test==3){invalidations.Push(8,4);fail_at=1;assert(invoke("submit",[&]{apply_invalidations(*context);})!=0);
  assert(context->faulted);LiftVcProfileError e{};assert(T8::Profile::snapshots.ReadError(e)&&e.count==1);assert(!invalidations.Take().count);assert(api_mutex.try_lock());api_mutex.unlock();fail_at=0;lift_vc_shutdown();assert(destroyed==1&&drain_calls==1&&!pending);}
 if(test==4||test==5){for(int i=0;i<64;i++)invalidations.Push(i*8,4);fail_at=test==4?1:2;
  lift_vc_invalidate_memory(512,4);assert(context->faulted);LiftVcProfileError e{};assert(T8::Profile::snapshots.ReadError(e)&&e.count==1);assert(api_mutex.try_lock());api_mutex.unlock();(void)invalidations.Take();fail_at=0;lift_vc_shutdown();assert(drain_calls==1&&destroyed==1&&!pending);}
}
'''
 # Old shutdown lacks status guards; its two real missed-drain cases must fail via destructor assertion.
 (out/(tag+'.cpp')).write_text(fixture)
 run(['clang++-19','-std=c++20','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(p/'renderer/switch_videocore/include'),'-I'+str(p/'runtime/switch/source'),out/(tag+'.cpp'),'-o',out/tag],tag+'-build')
 for n in (range(2) if old else range(9)):run(['timeout','20',out/tag,str(n)],tag+'-'+str(n),old)
run(['clang-19','-O1','-g','-pthread','-fsanitize=address,undefined','-DLIFT_2C0_TEST','-I'+str(p/'tests/e1_b5/affinity_mock'),'-I'+str(p/'runtime/switch/source'),p/'tests/e1_b5/affinity.c',p/'runtime/switch/source/lift_2c0.c','-Wl,--wrap=abort','-o',out/'affinity'],'affinity-build')
run(['timeout','30',out/'affinity'],'affinity-run')
