"""Bind T2492 borrowed-graph contract to the real T2486 FIFO and capture path."""
import pathlib,subprocess,sys,tarfile,io,json,hashlib
G='/mnt/v/masseffect/me1-sw2/.git';W=pathlib.Path('/tmp/me1-build/t2486-frontier');R=W/'source';R.mkdir(parents=True,exist_ok=True)
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2486/frontier');O.mkdir(parents=True,exist_ok=True)
candidate=sys.argv[1];contract='97241d312e4a88e1fb3894b32856280e29088aac'
for revision,paths in [(candidate,['renderer/base133','scripts/t2004/worker_bank.py']),(contract,['scripts/t2484/frontier.py','scripts/t2484/frontier_check.py'])]:
 data=subprocess.check_output(['git','--git-dir='+G,'archive',revision,*paths])
 with tarfile.open(fileobj=io.BytesIO(data)) as a:a.extractall(R,filter='data')
sys.argv=['frontier',str(R),str(O)];ns={}
f=(R/'scripts/t2484/frontier.py').read_text();exec(f.split("(W/'frontier.cpp').write_text(cpp)")[0],ns)
cpp=ns['cpp'];block=ns['block'];b=(R/'renderer/base133/layers/01/backend.cpp').read_text()
cpp=cpp.replace(' void Start(){',block(ns['h'],'    void WaitGpuIdle()')+'\n void Start(){')
# Observe actual completion before retirement, including Retire's nonblocking path.
cpp=cpp.replace('std::atomic<unsigned> boundary[1000]{};', 'std::atomic<unsigned> boundary[1000]{};std::atomic<bool> noted[16]{};\nvoid Note(unsigned t){if(t&&!noted[t].exchange(true))Event("ticket",t,0,0);}')
cpp=cpp.replace('return cp_submit_completed >= ticket;', 'bool complete=cp_submit_completed >= ticket;if(complete)Note(ticket);return complete;')
start=cpp.index('T8::InvalidationQueue invalidations;');end=cpp.index('void Until(',start)
cpp=cpp[:start]+r'''
T8::InvalidationQueue invalidations;
bool range(uint64_t a,uint64_t n){return (a<1000&&n<=1000-a)||(a>=0x400000&&a+n<=0x2000000);}
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
void Invalidate(unsigned a,unsigned n){for(unsigned i=a;i<a+n;++i)Event("invalidate",boundary[i],i,0);}
namespace T8::Profile {
inline uint64_t Now(){return std::chrono::steady_clock::now().time_since_epoch().count();}
struct Snapshots{void Error(const char*,const char*){}} snapshots;
}
std::atomic<uint64_t> api_fail{},api_wait{};
'''+block(b,'class ApiFifo {')+';\n'+block(b,'struct CapturedSubmit {')+r''';
struct Context {
 AmdGpu::Liverpool* gpu;Rasterizer* rasterizer;bool faulted=false,cache_boundary=false;
 std::array<std::optional<int>,3> buffers{1,1,1};
 T2004::Queue<AmdGpu::Liverpool> pending;
 std::unique_ptr<ApiFifo> work=std::make_unique<ApiFifo>();
 void wait_pending(){pending.Wait(*gpu);}
};
std::unique_ptr<Context> context;
'''+block(b,'struct ApiLock {')+';\nstd::mutex api_mutex;\n'+block(b,'Context& active()')+'\n'+block(b,'template<class F> int invoke(')+'\n'+block(b,'static void run_on_gpu(')+'\n'+block(b,'static void apply_invalidations(')+'\n'+block(b,'extern "C" void lift_vc_invalidate_memory(')+'\n'+block(b,'extern "C" int lift_vc_submit_gfx_capture(')+'\n'+cpp[end:]
cpp='#include <optional>\n'+cpp
# Real present admission and prerequisite path; only Vulkan/telemetry tail replaced.
present=block(b,'extern "C" int lift_vc_present(');start=present.index('  output_buffer(');end=present.index(' }catch(const std::exception& error){ptr->faulted')
present=present[:start]+'  ++present_count;\n'+present[end:]
present=present.replace('c.wait_pending();c.gpu->WaitGpuIdle();','present_wait_started=true;c.wait_pending();c.gpu->WaitGpuIdle();')
idx=cpp.index('void Until(')
cpp=cpp[:idx]+r'''
std::atomic<bool> present_wait_started{};std::atomic<unsigned> present_count{},captured{};
struct ObservedCopy {T2004::CopyOwner copy;unsigned batch;};
int CaptureObserved(void*,LiftVcSpan* d,uint32_t nd,LiftVcSpan* c,uint32_t nc,void** out){
 auto p=std::make_unique<ObservedCopy>();p->batch=++captured;p->copy.words.resize(nd+nc);
 for(unsigned i=0;i<nd+nc;++i){auto& span=i<nd?d[i]:c[i-nd];if(!span.dwords)continue;auto& v=p->copy.words[i];v.assign(span.words,span.words+span.dwords);span.words=v.data();}
 *out=p.release();return 0;
}
void ReleaseObserved(void* p){auto* owner=static_cast<ObservedCopy*>(p);if(owner){Event("owner_release",owner->batch,0,0);delete owner;}}
'''+present+'\n'+cpp[idx:]
cpp=cpp.replace('T2004::Queue<AmdGpu::Liverpool> pending;AmdGpu::Liverpool gpu;Rasterizer raster;gpu.rasterizer=&raster;Context context{&gpu,&raster};\n active_context=&context;', 'AmdGpu::Liverpool gpu;Rasterizer raster;gpu.rasterizer=&raster;context=std::make_unique<Context>();context->gpu=&gpu;context->rasterizer=&raster;auto& pending=context->pending;')
start=cpp.index('int main(');prefix=cpp[:start];main=cpp[start:]
main=main.replace('apply_invalidations(context)', 'invoke("invalidate",[]{apply_invalidations(*context);})')
main=main.replace('pending.Enqueue(gpu,context.faulted,&ds,1,&cs,1,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});', 'require(lift_vc_submit_gfx_capture(&ds,1,&cs,1,CaptureObserved,ReleaseObserved,nullptr)==0,"FIFO submit admission");')
main=main.replace('for(unsigned i=0;i<3;++i)submit(i);','for(unsigned i=0;i<3;++i)submit(i);context->work->Run([]{});')
# Queue present only after negative controls have deliberately injected their violation.
main=main.replace(' for(unsigned i=0;i<3;++i){unsigned d=4*i+1,c=4*i+3;', ' require(lift_vc_present(0,123)==0,"present admission");Until([]{return present_wait_started.load();});require(present_count==0,"present must wait nested consumers");\n for(unsigned i=0;i<3;++i){unsigned d=4*i+1,c=4*i+3;')
main=main.replace('Event("ticket",i+1,0,0);','').replace('pending.Retire(gpu);Event("owner_release",i+1,0,0);','')
# Avoid waiting behind present while later PM4 gates are still deliberately closed.
main=main.replace('if(mode!="late_inv")invoke("invalidate",[]{apply_invalidations(*context);});', 'if(mode!="late_inv")context->work->Post([]{apply_invalidations(*context);});')
main=main.replace(' submit(0);require(gpu.WaitSubmitTicket(4),"fourth ticket");Event("ticket",4,0,0);pending.Retire(gpu);Event("owner_release",4,0,0);', ' submit(0);context->work->Run([]{});require(gpu.WaitSubmitTicket(4),"fourth ticket");context->work->Run([]{context->wait_pending();});require(present_count==1,"FIFO present completed before fourth batch");')
main=main.replace(' require(pending.empty()&&probes==0', ' require(pending.empty()&&probes==0')
main=main.replace('\n}\n', '\n context->work->Close();context.reset();\n}\n')
# Candidate submit drains pending invalidations itself. Distinguish an omitted
# manual flush (valid) from a genuinely late producer notification (invalid).
main=main.replace('boundary[1]=1;invalidations.Push(1,1);if(mode!="late_inv")', 'boundary[1]=1;if(mode!="late_inv")invalidations.Push(1,1);if(mode!="late_inv" && mode!="late_dispatch")')
main=main.replace(' // Real overflow path', ' if(mode=="late_inv")invalidations.Push(1,1);\n // Real overflow path')
cpp=prefix+main
(W/'fifo-frontier.cpp').write_text(cpp);(O/'fifo-frontier.cpp').write_text(cpp)
flags=['-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(R/'renderer/base133/layers/01')]
command=['clang++-19',*flags,str(W/'fifo-frontier.cpp'),'-o',str(W/'fifo-frontier')]
p=subprocess.run(command,capture_output=True,text=True,timeout=120);(O/'compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,p.stderr[-3000:],flush=True)
if p.returncode:raise SystemExit(p.returncode)
sys.path.insert(0,str(R/'scripts/t2484'));from frontier_check import validate
rows=[]
for mode in ['good','early_d','early_c','overtake','missing_invalidation','late_inv','late_dispatch']:
 p=subprocess.run([str(W/'fifo-frontier'),mode],capture_output=True,text=True,timeout=15);(O/f'{mode}.jsonl').write_text(p.stdout);(O/f'{mode}.stderr').write_text(p.stderr)
 assert p.returncode==0,(mode,p.returncode,p.stderr[-2500:])
 events=[json.loads(line) for line in p.stdout.splitlines()];errors=validate(events)
 assert bool(errors)==(mode not in ('good','late_dispatch')),(mode,errors)
 assert {e['resource'] for e in events if e['kind']=='invalidate' and 100<=e['resource']<=228}==set(range(100,229,2)),mode
 print(mode,'ACCEPT' if not errors else 'REJECT expected',errors,flush=True);rows.append(dict(mode=mode,errors=errors,events=len(events),runtime_rc=p.returncode))
(O/'bank.json').write_text(json.dumps(dict(status='PASS',candidate=candidate,contract=contract,compile_command=command,rows=rows,generated_sha256=hashlib.sha256(cpp.encode()).hexdigest(),backend_sha256=hashlib.sha256(b.encode()).hexdigest(),limits=['Real FIFO/capture/submit and present wait-prefix with real recursive graphics/CE case bodies; fixture parser/rasterizer','Same-range and guest overwrite frontier annotations from T2492; GPU resource classes static evidence only','No Vulkan output tail, full parser, THOR-2 or console execution']),indent=2)+'\n')
