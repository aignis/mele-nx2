"""T2492 directed borrowed-indirect/frontier bank; production is read only.
WSL: python3 scripts/t2484/frontier.py ROOT OUT
"""
import hashlib,json,pathlib,subprocess,sys
R=pathlib.Path(sys.argv[1]).resolve();O=pathlib.Path(sys.argv[2]).resolve();O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2492');W.mkdir(parents=True,exist_ok=True)
f=(R/'scripts/t2004/worker_bank.py').read_text();prefix=f[:f.index("(W/'worker.cpp').write_text(cpp)")].replace("'/tmp/me1-build/t2004/worker'","'/tmp/me1-build/t2492'")
ns={};exec(compile(prefix,'t2004-fixture','exec'),ns);block=ns['block'];cpp=ns['cpp'].split('int main(){')[0]
s=(R/'renderer/base133/layers/09/liverpool.cpp').read_text();h=(R/'renderer/base133/base/video_core/amdgpu/liverpool.h').read_text();b=(R/'renderer/base133/layers/01/backend.cpp').read_text()
gfx=block(s,'            case PM4ItOpcode::IndirectBuffer: {');ce=block(s,'        case PM4ItOpcode::IndirectBufferConst: {')
process=block(s,'void Liverpool::ProcessCommands()');send=block(h,'    template <bool wait_done = false>')
cpp=cpp.replace('void ProcessCommands(){}', 'std::queue<std::function<void()>> command_queue; void ProcessCommands();\n'+send)
cpp=cpp.replace(block(cpp,' Task Leaf('), ' Task Leaf(std::span<const u32> d);')
cpp=cpp.replace(block(cpp,' Task ProcessGraphics('), ' Task ProcessGraphics(std::span<const u32> d,std::span<const u32> c); Task ProcessCeUpdate(std::span<const u32> c);')
cpp=cpp.replace('namespace Common {','namespace Common {template<class T>using UniqueFunction=std::function<T()>;')
cpp=cpp.replace('struct Rasterizer {', 'void Invalidate(unsigned,unsigned);\nstruct Rasterizer {void InvalidateMemory(u64 a,u64 n){Invalidate(a,n);}')
pre=r'''
#include "t2217_trace.h"
#include "t2004_owned_submit.h"
#include "t8_invalidation_queue.h"
#include <functional>
#include <semaphore>
#include <string>
#include <mutex>
#include <cstdio>
#include <array>
#include <cstdint>
std::mutex events_mutex;
void Event(const char* kind,unsigned batch,unsigned resource,unsigned value){std::lock_guard lock(events_mutex);
 printf("{\"kind\":\"%s\",\"batch\":%u,\"resource\":%u,\"value\":%u}\n",kind,batch,resource,value);fflush(stdout);}
std::array<std::array<uint32_t,3>,12> guest{};
std::atomic<unsigned> entered[12]{}, gate[12]{};
std::atomic<unsigned> boundary[1000]{};
unsigned active_batch=0;
// Test packet decoder only; real recursive production case bodies are extracted below.
enum class PM4ItOpcode {Leaf=0,IndirectBuffer=1,IndirectBufferConst=2};
struct PM4CmdIndirectBuffer {uint32_t opcode,slot,ib_size;template<class T>T* Address()const{return reinterpret_cast<T*>(guest.at(slot).data());}};
#define YIELD_GFX() co_yield Task::promise_type::empty{}
#define YIELD_CE() co_yield Task::promise_type::empty{}
#define RESUME_GFX(task) task.handle.resume()
#define RESUME_CE(task) task.handle.resume()
'''
# pre needs atomic before declarations (the reused fixture also includes it).
pre='#include <atomic>\n'+pre
cpp=pre+cpp
cpp+='\nnamespace AmdGpu {\n'+process+r'''
Liverpool::Task Liverpool::Leaf(std::span<const u32> d){Probe probe;unsigned resource=d[1];entered[resource]=1;
 while(!gate[resource])co_yield Task::promise_type::empty{};
 Event("read",active_batch,resource,d[2]);++finished;
}
Liverpool::Task Liverpool::ProcessCeUpdate(std::span<const u32> c){auto* header=c.data();
 switch(static_cast<PM4ItOpcode>(c[0])){
'''+ce+r'''
 default:{auto task=Leaf(c);while(!task.handle.done()){task.handle.resume();if(!task.handle.done())YIELD_CE();}break;}}
}
Liverpool::Task Liverpool::ProcessGraphics(std::span<const u32> d,std::span<const u32> c){
 if(!c.empty()){++active_batch;auto task=ProcessCeUpdate(c);while(!task.handle.done()){task.handle.resume();if(!task.handle.done())YIELD_GFX();}}
 auto* header=d.data();switch(static_cast<PM4ItOpcode>(d[0])){
'''+gfx+r'''
 default:{auto task=Leaf(d);while(!task.handle.done()){task.handle.resume();if(!task.handle.done())YIELD_GFX();}break;}}
}
}
T8::InvalidationQueue invalidations;
struct Context {AmdGpu::Liverpool* gpu;Rasterizer* rasterizer;bool faulted=false;};
bool range(uint64_t a,uint64_t n){return a<1000&&n<=1000-a;}
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
void Invalidate(unsigned a,unsigned n){for(unsigned i=a;i<a+n;++i)Event("invalidate",boundary[i],i,0);}
'''+block(b,'static void run_on_gpu(')+'\n'+block(b,'static void apply_invalidations(')+r'''
Context* active_context;
Context& active(){return *active_context;}
template<class F>int invoke(const char*,F&& fn){fn();return 0;}
'''+block(b,'extern "C" void lift_vc_invalidate_memory(')+r'''
void Until(auto p){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(3);while(!p()&&std::chrono::steady_clock::now()<end)std::this_thread::yield();require(p(),"gate timeout");}
int main(int argc,char** argv){std::string mode=argc>1?argv[1]:"good";
 T2004::Queue<AmdGpu::Liverpool> pending;AmdGpu::Liverpool gpu;Rasterizer raster;gpu.rasterizer=&raster;Context context{&gpu,&raster};
 active_context=&context;gpu.Start();invalidations.Open(0,1000);
 for(unsigned i=0;i<3;++i){unsigned d=4*i,c=d+2;
  guest[d]={1,d+1,3};guest[d+1]={0,d+1,100+d+1};guest[c]={2,c+1,3};guest[c+1]={0,c+1,100+c+1};
  if(mode!="missing_invalidation"||i!=0)invalidations.Push(d+1,1);invalidations.Push(c+1,1);
 }
 if(mode!="missing_invalidation")apply_invalidations(context); // real Take/run_on_gpu/SendCommand/ProcessCommands, before publication
 auto submit=[&](unsigned i){u32 d[3]={1,4*i,3},c[3]={2,4*i+2,3};
  Event("expect",active_batch+1,4*i+1,guest[4*i+1][2]); // batch supplied explicitly below to avoid worker race
  LiftVcSpan ds{0x500000,d,3},cs{0x600000,c,3};
  pending.Enqueue(gpu,context.faulted,&ds,1,&cs,1,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});
  d[0]=99;c[0]=99;
 };
 // Emit expectations from the producer using immutable batch indices, independently of CP progress.
 for(unsigned i=0;i<3;++i){Event("expect",i+1,4*i+1,101+4*i);Event("expect",i+1,4*i+3,103+4*i);}
 for(unsigned i=0;i<3;++i)submit(i);
 Until([&]{return entered[3].load()!=0;});require(pending.Size()==3,"three owned batches");Event("in_flight",0,0,pending.Size());
 // Independent range invalidation may execute while CP N is suspended.
 invalidations.Push(90,1);apply_invalidations(context);
 if(mode=="early_d"||mode=="early_c"){
  unsigned slot=mode=="early_d"?1:3;Event("guest_write",1,slot,999);guest[slot][2]=999;
 }
 if(mode=="overtake"){
  boundary[1]=1;invalidations.Push(1,1);apply_invalidations(context); // real priority command overtakes PM4 N
 }
 for(unsigned i=0;i<3;++i){unsigned d=4*i+1,c=4*i+3;gate[c]=1;Until([&]{return entered[d].load()!=0;});
  require(!gpu.IsSubmitComplete(i+1),"CCB does not release nested DCB");gate[d]=1;
  require(gpu.WaitSubmitTicket(i+1),"completion ticket");Event("ticket",i+1,0,0);
  pending.Retire(gpu);Event("owner_release",i+1,0,0);
  if(i==0 && mode!="overtake"){
   // Same-range generation boundary: previous readers complete, guest write, invalidate, future dependent read.
   Event("guest_write",1,1,501);guest[1][2]=501;boundary[1]=1;invalidations.Push(1,1);if(mode!="late_inv")apply_invalidations(context);
  }
 }
 // Reuse the indirect graph only after its complete nested-consumer ticket; now fourth batch reads new bytes.
 Event("expect",4,1,guest[1][2]);Event("expect",4,3,guest[3][2]);
 submit(0);require(gpu.WaitSubmitTicket(4),"fourth ticket");Event("ticket",4,0,0);pending.Retire(gpu);Event("owner_release",4,0,0);
 require(pending.empty()&&probes==0,"retire all nested owners");
 // Real overflow path drains 64 queued ranges and applies the unqueued 65th directly.
 // All ranges here are independent of the command graph (frontier zero).
 apply_invalidations(context);
 for(unsigned i=0;i<65;++i)lift_vc_invalidate_memory(100+2*i,1);
 apply_invalidations(context);
 auto old=invalidations.Push(400,1);invalidations.Take(true);
 require(!invalidations.Current(old.session),"closed invalidation session");
 require(invalidations.Push(402,1).state==T8::InvalidationQueue::State::Closed,"closed queue admission");
 invalidations.Open(0,1000);require(!invalidations.Current(old.session),"old session cannot apply overflow");
}
'''
# Remove the illustrative producer expectation: active_batch belongs solely to CP.
cpp=cpp.replace('  Event("expect",active_batch+1,4*i+1,guest[4*i+1][2]); // batch supplied explicitly below to avoid worker race\n','')
(W/'frontier.cpp').write_text(cpp)
flags=['-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(R/'renderer/base133/layers/01')]
cmd=['clang++-19',*flags,str(W/'frontier.cpp'),'-o',str(W/'frontier')]
p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(O/'compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,p.stderr[-3000:],flush=True)
if p.returncode:raise SystemExit(p.returncode)
sys.path.insert(0,str(R/'scripts/t2484'));from frontier_check import validate
rows=[]
for mode in ['good','early_d','early_c','overtake','missing_invalidation','late_inv']:
 p=subprocess.run([str(W/'frontier'),mode],capture_output=True,text=True,timeout=15);(O/f'{mode}.jsonl').write_text(p.stdout);(O/f'{mode}.stderr').write_text(p.stderr)
 assert p.returncode==0,(mode,p.returncode,p.stderr[-2000:])
 events=[json.loads(line) for line in p.stdout.splitlines()];errors=validate(events)
 assert {e['resource'] for e in events if e['kind']=='invalidate' and 100<=e['resource']<=228}==set(range(100,229,2)),mode
 assert bool(errors)==(mode!='good'),(mode,errors)
 if mode.startswith('early_'):assert any('early guest overwrite' in e for e in errors),(mode,errors)
 if mode in ('missing_invalidation','late_inv'):assert any('read before required invalidation' in e for e in errors),errors
 if mode=='overtake':assert any('frontier overtake' in e for e in errors),errors
 print(mode,'ACCEPT' if not errors else 'REJECT expected',errors,flush=True);rows.append({'mode':mode,'events':len(events),'errors':errors,'expected_result':'ACCEPT' if mode=='good' else 'REJECT','runtime_rc':p.returncode})
paths=['scripts/t2004/worker_bank.py','scripts/t2484/frontier.py','scripts/t2484/frontier_check.py','renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/t8_invalidation_queue.h','renderer/base133/layers/01/backend.cpp']
(O/'frontier-bank.json').write_text(json.dumps({'task':'T2492','status':'PASS','rows':rows,'compile_command':[x.replace(str(R),'{ROOT}') for x in cmd],'source_sha256':{x:hashlib.sha256((R/x).read_bytes()).hexdigest() for x in paths},'generated_sha256':hashlib.sha256((W/'frontier.cpp').read_bytes()).hexdigest(),'actual_methods':['Queue','Task','SubmitOwnedGfx','Process','ProcessCommands','SendCommand','IsSubmitComplete','WaitSubmitTicket','~Liverpool','run_on_gpu','apply_invalidations','lift_vc_invalidate_memory overflow','InvalidationQueue','IndirectBuffer/IndirectBufferConst recursive case bodies'],'limits':['Host directed correctness fixture; no performance measurement, renderer or device run','Test packet decoder, memory/range adapter, invoke/active facade without API locking, Leaf/rasterizer and events are stubs. Real recursive case bodies execute through two nested levels for both graphics/CE; full PM4 parser not compiled.','Same-range boundary requirement explicitly annotated per invalidation; independent range allowed before ticket. No claim that every invalidation requires a global CP drain.','Conservative CP ticket for command memory only; GPU resources retain their independent scheduler timeline.','Negative paths intentionally write borrowed memory before CP gates reopen; no concurrent unsynchronized host read/write.']},indent=2)+'\n')
