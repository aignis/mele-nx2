"""Actual API FIFO/capture/submit and Liverpool worker/tickets; controlled PM4 body."""
import pathlib,subprocess,sys,json,hashlib
R=pathlib.Path(sys.argv[1]);O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2538/bank');O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2538-bank');W.mkdir(parents=True,exist_ok=True)
script=(R/'scripts/t2512/bank.py').read_text(encoding='utf-8-sig')
prefix=script.split("cpp+=r'''\nusing namespace std::chrono_literals;")[0]
prefix=prefix.replace("'/tmp/me1-build/t2512-candidate'","'/tmp/me1-build/t2538-bank'")
# Avoid selecting a different worktree/commit. The caller supplies frozen sources.
sys.argv=[sys.argv[0],str(R),str(O)]
ns={};exec(prefix,ns);cpp=ns['cpp']
cpp='#include "t2538_indirect_owner.h"\n'+cpp
cpp=cpp.replace('bool range(u64 a,u64 n){return a>=0x400000 && n<=0x1000000 && a+n<=0x2000000;}', 'bool range(u64 a,u64 n){return a>=0x400000 && n<=0x1000000;}')
cpp=cpp.replace('std::atomic<bool> allowed[4]{};', 'std::atomic<bool> allowed[4]{};std::atomic<bool> gate{};std::vector<u32> consumed;')
a=cpp.index(' Task Leaf(');z=cpp.index(' Task ProcessSubmitDone();',a)
cpp=cpp[:a]+r'''
 void Read(std::span<const u32> words){
  for(size_t i=0;i<words.size();){auto h=words[i];if((h>>30)==2){++i;continue;}
   auto n=((h>>16)&0x3fff)+2;auto op=(h>>8)&255;
   if(op==0x10)consumed.push_back(words[i+1]);
   else if(op==0x3f || op==0x33){
    auto address=uint64_t(words[i+1])|(uint64_t(words[i+2]&0xffff)<<32);
    // Same packet-keyed resolution expression used in production GFX and CE.
    Read(T2538::Resolve(words.data()+i,{reinterpret_cast<const u32*>(address),words[i+3]&0xfffff}));
   }else if(op==0x37){ // controlled producer writes guest command data before IB
    auto address=uint64_t(words[i+2])|(uint64_t(words[i+3])<<32);
    *reinterpret_cast<u32*>(address)=words[i+4];
   }
   i+=n;
  }
 }
 Task ProcessGraphics(std::span<const u32> d,std::span<const u32> c){
  Probe probe;while(!gate)std::this_thread::yield();Read(c);Read(d);co_return;
 }
'''+cpp[z:]
cpp+=r'''
using namespace std::chrono_literals;
void until(auto p){auto end=std::chrono::steady_clock::now()+3s;while(!p()){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}}
void reset(){T8::Profile::snapshots.errors=0;context=std::make_unique<Context>();gate=false;consumed.clear();T2538::producer_seen=false;invalidations.Open(0x400000,~u64{});context->gpu->Start();}
std::vector<u32> ib(u32* child,size_t n,u32 op=0x3f){auto p=reinterpret_cast<uintptr_t>(child);assert(p>>48==0);return {0xc0020000|(op<<8),u32(p),u32(p>>32),u32(n)};}
int send(std::vector<u32>& d){LiftVcSpan span{0x500000,d.data(),u32(d.size())};return lift_vc_submit_gfx(&span,1,nullptr,0);}
void drain(){context->work->Run([]{context->wait_pending();});}
int main(){
 reset();std::vector<u32> leaf{0xc0001000,11};auto mid=ib(leaf.data(),leaf.size());auto root=ib(mid.data(),mid.size());
 assert(send(root)==0);until([]{return probes.load()>0;});leaf[1]=22;assert(send(root)==0);leaf[1]=33;root[0]=0;mid[0]=0;
 gate=true;drain();assert((consumed==std::vector<u32>{11,22}));assert(context->gpu->IsSubmitComplete(2));context.reset();assert(T2538::registry.edges.empty());
 puts("PASS blocked CP, nested GFX edges, reused roots/children, A/B tickets preserve 11/22");
 reset();leaf={0xc0001000,55};mid=ib(leaf.data(),leaf.size(),0x33);root=ib(mid.data(),mid.size(),0x33);
 std::vector<u32> direct{0xc0001000,44};LiftVcSpan ds{0x500000,direct.data(),2},cs{0x600000,root.data(),4};
 assert(lift_vc_submit_gfx(&ds,1,&cs,1)==0);until([]{return probes.load()>0;});leaf[1]=99;root[0]=0;mid[0]=0;gate=true;drain();assert((consumed==std::vector<u32>{55,44}));context.reset();assert(T2538::registry.edges.empty());
 puts("PASS nested CE IB_CONST owns its version independently of DCB");
 reset();leaf={0xc0001000,11};root=ib(leaf.data(),leaf.size());auto ptr=reinterpret_cast<uintptr_t>(&leaf[1]);
 root.insert(root.begin(),{0xc0033700,0x500,u32(ptr),u32(ptr>>32),77});
 auto pending=std::async(std::launch::async,[&]{return send(root);});until([]{return probes.load()>0;});assert(pending.wait_for(40ms)==std::future_status::timeout);assert(T2538::registry.edges.empty());
 gate=true;assert(pending.get()==0);drain();assert((consumed==std::vector<u32>{77}));context.reset();
 puts("PASS producer before IB: live dependency sees 77, no premature snapshot; selective caller wait");
 reset();leaf={0,66};root=ib(leaf.data(),leaf.size());ptr=reinterpret_cast<uintptr_t>(&leaf[0]);
 std::vector<u32> producer{0xc0033700,0x500,u32(ptr),u32(ptr>>32),0xc0001000};auto ce=ib(producer.data(),producer.size(),0x33);
 LiftVcSpan de_span{0x500000,root.data(),4},ce_span{0x600000,ce.data(),4};
 auto ce_submit=std::async(std::launch::async,[&]{return lift_vc_submit_gfx(&de_span,1,&ce_span,1);});until([]{return probes.load()>0;});assert(ce_submit.wait_for(40ms)==std::future_status::timeout);gate=true;assert(ce_submit.get()==0);drain();assert((consumed==std::vector<u32>{66}));context.reset();
 puts("PASS nested CE producer generates initially invalid DE commands; live dependency preserved");
 reset();leaf={0xc0001000,11};root=ib(leaf.data(),leaf.size());T2538::ObserveExternal(producer);
 auto external=std::async(std::launch::async,[&]{return send(root);});until([]{return probes.load()>0;});assert(external.wait_for(40ms)==std::future_status::timeout);leaf[1]=88;gate=true;assert(external.get()==0);drain();assert((consumed==std::vector<u32>{88}));context.reset();
 puts("PASS prior external producer forces live command reads across submits");

 reset();root=ib(leaf.data(),2);auto self=reinterpret_cast<uintptr_t>(root.data());root[1]=u32(self);root[2]=u32(self>>32);root[3]=4;assert(send(root)==-EIO);assert(T2538::registry.edges.empty());context.reset();
 puts("PASS cyclic graph rejected at bounded depth without publication or registry leak");

 reset();leaf={0xc0001000,11};root=ib(leaf.data(),leaf.size());fail_enqueue=2;assert(send(root)==0);until([]{return T8::Profile::snapshots.errors.load()>0;});
 try{context->work->Run([]{});}catch(const std::exception&){}
 assert(context->pending.Size()==1 && context->faulted);assert(!T2538::registry.edges.empty());assert(send(root)==-EIO);gate=true;context.reset();fail_enqueue=-1;assert(T2538::registry.edges.empty());
 puts("PASS partial publication retains graph, sticky errors, CP joined before owner/registry release");
 reset();root={0xc0023f00,4,0,2};assert(send(root)==-EIO);assert(T2538::registry.edges.empty());context.reset();
 reset();leaf={0xc0001000,11};root=ib(leaf.data(),leaf.size());assert(send(root)==0);until([]{return probes.load()>0;});
 auto close=std::async(std::launch::async,[]{context->work->Close();context->gpu.reset();});assert(close.wait_for(40ms)==std::future_status::timeout);gate=true;close.get();context.reset();assert(T2538::registry.edges.empty());
 puts("PASS invalid range rejected and close while CP blocked has no UAF");
 assert(probes==0);
}
'''
rows=[]
for san,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined']),('tsan',['-fsanitize=thread'])]:
 src=W/'bank.cpp';src.write_text(cpp)
 for phase,cmd in [('compile',['clang++-19','-std=c++23','-O1','-g','-pthread','-I'+str(R/'renderer/base133/layers/01'),*flags,str(src),'-o',str(W/san)]),('run',[str(W/san)])]:
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/f'{san}-{phase}.log').write_text(p.stdout+p.stderr);print(san,phase,p.returncode,p.stdout,p.stderr[-2000:] if p.returncode else '',flush=True);rows.append(dict(variant=san,phase=phase,returncode=p.returncode));assert p.returncode==0
# Mutation: restore the old asynchronous capture behavior; the same A/B assertion must fail.
start=cpp.index('  auto commands=std::make_shared<T2538::Commands>();');end=cpp.index('  return out;',start)
old=cpp[:start]+cpp[end:];(W/'old.cpp').write_text(old)
cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-I'+str(R/'renderer/base133/layers/01'),str(W/'old.cpp'),'-o',str(W/'old')];subprocess.run(cmd,check=True,capture_output=True)
p=subprocess.run([str(W/'old')],capture_output=True,text=True,timeout=20);(O/'old-negative.log').write_text(p.stdout+p.stderr);assert p.returncode!=0 and 'consumed==' in p.stderr,p.stderr
print('PASS old async variant fails A/B assertion',p.returncode)
(O/'bank.cpp').write_text(cpp)
(O/'result.json').write_text(json.dumps(dict(status='PASS',commands=rows,old_returncode=p.returncode,limits=['Production API/FIFO/capture/owner/CP worker/tickets; controlled PM4 decoder and Vulkan tail','GPU producer simulated with CPU write; no Vulkan/physical claim']),indent=2))
