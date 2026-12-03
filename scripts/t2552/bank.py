"""Production admission/FIFO/CP ticket methods, controlled packet decoder and GPU tail."""
import pathlib,subprocess,sys,json
R=pathlib.Path(sys.argv[1]);O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2552');O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2552');W.mkdir(parents=True,exist_ok=True)
import hashlib
source_commit=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','rev-parse','1735ee74'],text=True).strip()
paths=['renderer/base133/layers/01/backend.cpp','renderer/base133/layers/09/liverpool.cpp','renderer/base133/layers/01/t2552_consume_hooks.h','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/t8_invalidation_queue.h','renderer/base133/layers/01/t2217_trace.h','renderer/base133/layers/01/lift_videocore_abi.h','renderer/base133/base/video_core/amdgpu/liverpool.h','scripts/t2512/bank.py','scripts/t2004/worker_bank.py']
# Freeze exact blobs inside the same invocation; no mutable checkout sources.
R=W/'frozen'
source_rows=[]
for path in paths:
 b=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',source_commit+':'+path]);p=R/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);assert p.read_bytes()==b
 source_rows.append(dict(path=path,sha256=hashlib.sha256(b).hexdigest(),blob_equal=True))
(O/'sources.json').write_text(json.dumps(dict(source_commit=source_commit,sources=source_rows),indent=2))
s=(R/'scripts/t2512/bank.py').read_text();s=s.split("cpp+=r'''\nusing namespace std::chrono_literals;")[0]
s=s.replace("'/tmp/me1-build/t2512-candidate'","'/tmp/me1-build/t2552'")
sys.argv=[sys.argv[0],str(R),str(O)];ns={};exec(s,ns);cpp=ns['cpp']
cpp='#include "t2552_consume_hooks.h"\n#include "t2217_trace.h"\n'+cpp
start=cpp.index(' Task Leaf(');end=cpp.index(' Task ProcessSubmitDone();',start)
cpp=cpp[:start]+r'''
 Task ProcessGraphics(std::span<const u32> d,std::span<const u32> c){
 Probe probe;while(!allowed[1])std::this_thread::yield();
 T2552::Read(this,c.data(),c.size(),1);T2552::Read(this,d.data(),d.size(),0);co_return;
 }
'''+cpp[end:]
cpp+=r'''
using namespace std::chrono_literals;
std::atomic<bool> enabled{};
std::mutex sink_mutex;
std::map<const void*,uint64_t> bindings;
thread_local uint64_t current;
std::vector<std::pair<uint64_t,uint32_t>> reads;
std::vector<uint64_t> dones;
unsigned admissions;
extern "C" int lift_r0_enabled(){return enabled;}
extern "C" void lift_r0_event(uint32_t kind,const void*,uint64_t ticket,const void* key,const uint32_t* words,size_t n,uint64_t va,uint32_t route){
 std::lock_guard lock(sink_mutex);
 if(kind==R0_ADMIT){++admissions;assert(va==0x500000);assert(n==2);}
 if(kind==R0_BIND)bindings[key]=ticket;
 if(kind==R0_ENTER)current=bindings.count(key)?bindings[key]:0;
 if(kind==R0_LEAVE)current=0;
 if(kind==R0_READ_VERSION){assert(current);assert(route==0 && n==2);reads.emplace_back(current,words[1]);}
 if(kind==R0_CP_DONE){assert(reads.size()>=ticket);dones.push_back(ticket);}
}
void until(auto p){auto end=std::chrono::steady_clock::now()+3s;while(!p()){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}}
int main(){for(bool on:{false,true}){
 enabled=on;allowed[1]=false;context=std::make_unique<Context>();invalidations.Open(0x400000,0x2000000);context->gpu->Start();
 uint32_t words[]={0xc0001000,11};LiftVcSpan d{0x500000,words,2};
 auto first=std::async(std::launch::async,[&]{return lift_vc_submit_gfx(&d,1,nullptr,0);});until([]{return probes.load()>0;});
 words[1]=22;allowed[1]=true;assert(!first.get());
 allowed[1]=false;auto second=std::async(std::launch::async,[&]{return lift_vc_submit_gfx(&d,1,nullptr,0);});until([]{return probes.load()>0;});words[1]=33;allowed[1]=true;assert(!second.get());
 allowed[1]=true;context->work->Run([]{context->wait_pending();});context.reset();
 if(on){assert(admissions==2);assert((reads==std::vector<std::pair<uint64_t,uint32_t>>{{1,11},{2,22}}));assert((dones==std::vector<uint64_t>{1,2}));}
 else assert(admissions==0 && reads.empty() && dones.empty());
 }puts("PASS OFF no sink events; ON real admission/FIFO/CP A=11 B=22 reads and DONE tickets 1/2; controlled decoder/GPU tail");}
'''
cpp='#include <map>\n'+cpp
(O/'bank.cpp').write_text(cpp);rows=[]
for san,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined']),('tsan',['-fsanitize=thread'])]:
 src=W/'bank.cpp';src.write_text(cpp)
 for phase,cmd in [('compile',['clang++-19','-std=c++23','-O1','-g','-pthread','-I'+str(R/'renderer/base133/layers/01'),*flags,str(src),'-o',str(W/san)]),('run',[str(W/san)])]:
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=90);(O/f'{san}-{phase}.log').write_text(p.stdout+p.stderr);print(san,phase,p.returncode,(p.stdout+p.stderr)[-1800:],flush=True);rows.append(dict(variant=san,phase=phase,returncode=p.returncode));assert p.returncode==0
(O/'result.json').write_text(json.dumps(dict(status='PASS',tests=rows,limits=['controlled PM4 decoder and Vulkan tail','No writer, IB mapping, GPU or physical coverage claimed','T2538 independent and unchanged']),indent=2))
