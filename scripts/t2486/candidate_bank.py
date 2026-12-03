"""Exercise the candidate's actual FIFO, capture and ABI submit/present wait path."""
import pathlib,subprocess,sys,json,hashlib
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2486-candidate');W.mkdir(parents=True,exist_ok=True)
commit=sys.argv[3] if len(sys.argv)>3 else None
if commit:
 import tarfile,io
 R.mkdir(parents=True,exist_ok=True)
 data=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','archive',commit,'renderer/base133','scripts/t2004/worker_bank.py'])
 with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(R,filter='data')
b=(R/'renderer/base133/layers/01/backend.cpp').read_text();h=(R/'renderer/base133/base/video_core/amdgpu/liverpool.h').read_text();l=(R/'renderer/base133/layers/09/liverpool.cpp').read_text()
if commit:
 for path in ['renderer/base133/layers/01/backend.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','renderer/base133/layers/09/liverpool.cpp','scripts/t2004/worker_bank.py','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/t2217_trace.h','renderer/base133/layers/01/lift_videocore_abi.h','renderer/base133/layers/01/t8_invalidation_queue.h']:
  assert (R/path).read_bytes()==subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',commit+':'+path]),path
def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
fixture=(R/'scripts/t2004/worker_bank.py').read_text().split("(W/'worker.cpp').write_text(cpp)")[0]
ns={'__name__':'candidate_fixture'};exec(fixture,ns)
cpp=ns['cpp'].split('int main()')[0]
cpp='#include "t2217_trace.h"\n#include "t2004_owned_submit.h"\n#include "t8_invalidation_queue.h"\n#include <functional>\n#include <optional>\n#include <semaphore>\n'+cpp
cpp=cpp.replace('void ProcessCommands(){}', 'std::queue<std::function<void()>> command_queue;\n'+block(l,'void Liverpool::ProcessCommands()').replace('void Liverpool::ProcessCommands()', 'void ProcessCommands()').replace('Common::UniqueFunction<void>','std::function<void()>'))
cpp=cpp.replace('while(!allowed[d[0]])co_yield Task::promise_type::empty{};', 'while(!allowed[d[0]])std::this_thread::yield();co_yield Task::promise_type::empty{};')
cpp=cpp.replace(' void Start(){',block(h,'    void WaitGpuIdle()')+'\n'+block(h,'    bool IsGpuIdle()')+'\n'+block(h,'    template <bool wait_done = false>')+'\n u64 SubmitDone(){bool p=false;return SubmitOwnedGfx({},p);}\n void Start(){')
cpp=cpp.replace('std::atomic<unsigned> submits{},flushes{};', 'std::atomic<unsigned> submits{},flushes{},invalidates{};void InvalidateMemory(u64,size_t){++invalidates;}')
cpp+=r'''
namespace T8::Profile {
inline uint64_t Now(){return std::chrono::steady_clock::now().time_since_epoch().count();}
struct Scope{explicit Scope(std::atomic<uint64_t>&){}};
struct Snapshots{std::atomic<unsigned> errors{};void Error(const char*,const char*){++errors;}} snapshots;
}
std::atomic<uint64_t> api_fail{},api_wait{},wait_gpu_idle_ns{},finish_ns{};
void require(bool v,const char* s){if(!v)throw std::runtime_error(s);}
bool range(u64 a,u64 n){return a>=0x400000 && n<=0x1000000 && a+n<=0x2000000;}
'''
cpp+=block(b,'class ApiFifo {')+';\n'+block(b,'struct CapturedSubmit {')+';\n'
cpp+=r'''
struct Context {
 std::unique_ptr<AmdGpu::Liverpool> gpu=std::make_unique<AmdGpu::Liverpool>();
 T2004::Queue<AmdGpu::Liverpool> pending;
 std::array<std::optional<int>,3> buffers{1,1,1};
 Rasterizer raster;Rasterizer* rasterizer=&raster;bool faulted=false,cache_boundary=false;
 std::unique_ptr<ApiFifo> work=std::make_unique<ApiFifo>();
 void wait_pending(){pending.Wait(*gpu);}
 ~Context(){work->Close();gpu.reset();}
};
std::unique_ptr<Context> context;
'''
cpp+=block(b,'struct ApiLock {')+';\nstd::mutex api_mutex;\n'
cpp+=block(b,'Context& active()')+'\n'+block(b,'template<class F> int invoke(')+'\n'
cpp+=block(b,'static void run_on_gpu(')+'\nT8::InvalidationQueue invalidations;\n'+block(b,'static void apply_invalidations(')+'\n'
cpp+=block(b,'extern "C" int lift_vc_submit_gfx_capture(')+'\n'+block(b,'extern "C" int lift_vc_submit_gfx(')+'\n'
present=block(b,'extern "C" int lift_vc_present(')
start=present.index('  output_buffer(');end=present.index(' }catch(const std::exception& error){ptr->faulted')
cpp+='std::atomic<unsigned> presented{};\n'+present[:start]+'  ++presented;\n'+present[end:]+'\n'
cpp+=r'''
using namespace std::chrono_literals;
void until(auto pred){auto end=std::chrono::steady_clock::now()+3s;while(!pred()){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}}
void reset(){context=std::make_unique<Context>();allowed[1]=false;allowed[2]=false;invalidations.Open(0x400000,0x2000000);context->gpu->Start();presented=0;}
int submit(u32 id){u32 source=id;LiftVcSpan d{0x500000,&source,1};auto rc=lift_vc_submit_gfx(&d,1,nullptr,0);source=3;d={};return rc;}
int main(){T2217::Arm();
 reset();assert(submit(1)==0);until([]{return probes.load()>0;});
 assert(lift_vc_present(0,123)==0);assert(submit(2)==0);
 assert(presented==0 && !context->gpu->IsSubmitComplete(1));
 assert(api_mutex.try_lock());api_mutex.unlock();
 puts("PASS producer returned N+1 while CP_N busy and present_N pending; API unlocked");
 allowed[1]=true;until([]{return presented==1;});until([]{return probes.load()>0;});
 assert(!context->gpu->IsSubmitComplete(2));
 auto inv=std::async(std::launch::async,[]{return invoke("invalidation",[]{invalidations.Push(0x500000,4);apply_invalidations(*context);});});
 assert(inv.wait_for(40ms)==std::future_status::timeout);allowed[2]=true;assert(inv.get()==0);
 assert(context->raster.invalidates==1);context->work->Run([]{context->wait_pending();});
 assert(context->pending.empty());context.reset();
 puts("PASS FIFO submit1-present1-submit2-invalidation; caller source/descriptors reused immediately");
 reset();assert(submit(1)==0);until([]{return probes.load()>0;});assert(lift_vc_present(0,0)==0);
 auto close=std::async(std::launch::async,[]{context->work->Close();});assert(close.wait_for(40ms)==std::future_status::timeout);
 allowed[1]=true;assert(close.wait_for(3s)==std::future_status::ready);close.get();assert(presented==1);context.reset();
 puts("PASS close drains accepted FIFO before CP/owner teardown");
 reset();fail_enqueue=2;assert(submit(1)==0);
 until([]{return T8::Profile::snapshots.errors.load()>0;});
 assert(invoke("barrier",[]{})==-EIO);assert(submit(2)==-EIO);
 assert(context->pending.Size()==1 && context->faulted);allowed[1]=true;context.reset();fail_enqueue=-1;
 puts("PASS partial publication retained in pending; failure sticky and propagated; join before owner release");
 {ApiFifo fifo;std::atomic<bool> entered{},release{};fifo.Post([&]{entered=true;while(!release)std::this_thread::yield();});until([&]{return entered.load();});
  fifo.Post([]{});fifo.Post([]{});fifo.Post([]{});
  auto extra=std::async(std::launch::async,[&]{fifo.Post([]{});});assert(extra.wait_for(40ms)==std::future_status::timeout);release=true;extra.get();fifo.Close();}
 puts("PASS admission bounded to four executing/queued tasks");
 T2217::Stop();T2217::Event event{};std::array<uint64_t,8> tids{};unsigned nt=0;uint64_t batches=0;
 for(uint64_t i=0;i<T2217::Reserved();++i){assert(T2217::Read(i,event));if(!event.tid)std::abort();bool seen=false;for(unsigned k=0;k<nt;++k)seen|=tids[k]==event.tid;if(!seen&&nt<tids.size())tids[nt++]=event.tid;if(event.batch)batches++;
  if(event.kind==T2217::CommandWaitBegin||event.kind==T2217::CpEnter||event.kind==T2217::CommandEnter)printf("TRACE tid=%llu batch=%llu frame=%llu kind=%llu\n",(unsigned long long)event.tid,(unsigned long long)event.batch,(unsigned long long)event.frame,(unsigned long long)event.kind);
 }
 assert(nt>=3 && batches>0 && T2217::Lost()==0 && probes==0);
 printf("PASS trace real TIDs=%u attributed_batch_events=%llu; no physical performance claim\n",nt,(unsigned long long)batches);
}
'''
(W/'bank.cpp').write_text(cpp);(O/'candidate-bank.cpp').write_text(cpp)
rows=[]
for san,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined']),('tsan',['-fsanitize=thread'])]:
 for phase,cmd in [('compile',['clang++-19','-std=c++23','-O1','-g','-pthread','-DT2217_TRACE=1','-I'+str(R/'renderer/base133/layers/01'),*flags,str(W/'bank.cpp'),'-o',str(W/san)]),('run',[str(W/san)])]:
  run=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/f'candidate-{san}-{phase}.log').write_text(run.stdout+run.stderr);print(san,phase,run.returncode,(run.stdout.split('TRACE')[0]+run.stderr)[-1500:],flush=True);rows.append(dict(sanitizer=san,phase=phase,returncode=run.returncode,command=cmd))
  if run.returncode:raise SystemExit(run.returncode)
(O/'candidate-bank.json').write_text(json.dumps(dict(status='PASS',commit=commit,commands=rows,generated_sha256=hashlib.sha256(cpp.encode()).hexdigest(),backend_sha256=hashlib.sha256(b.encode()).hexdigest(),limits=['Actual FIFO/capture/submit functions, present prerequisite path; controlled PM4 and Vulkan tail excluded','No physical CPU/memory/performance claim; indirect lifetime bank separately required']),indent=2))
