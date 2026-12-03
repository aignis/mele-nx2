"""Directed Queue + verbatim CP publication/worker bank; no renderer build or performance claim.
Run in WSL: python3 scripts/t2484/bank.py ROOT OUTPUT
Reuses the T2004 worker fixture integrated at c1a0a871 (T2391 reference).
"""
import hashlib,json,pathlib,subprocess,sys
R=pathlib.Path(sys.argv[1]).resolve(); O=pathlib.Path(sys.argv[2]).resolve();O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2484');W.mkdir(parents=True,exist_ok=True)
# Reuse fixture construction only, before any build/write; redirect its temporary workspace.
fixture=(R/'scripts/t2004/worker_bank.py').read_text()
prefix=fixture[:fixture.index("(W/'worker.cpp').write_text(cpp)")]
prefix=prefix.replace("W=pathlib.Path('/tmp/me1-build/t2004/worker')", "W=pathlib.Path('/tmp/me1-build/t2484')")
ns={'__name__':'t2484_fixture'}
exec(compile(prefix,'scripts/t2004/worker_bank.py:fixture','exec'),ns)
cpp=ns['cpp'];cpp=cpp[:cpp.index('int main(){')]
cpp='#include "t2217_trace.h"\n#include "t2004_owned_submit.h"\n'+cpp
cpp=cpp.replace('std::atomic<bool> allowed[4]{};', 'std::atomic<bool> allowed[8]{}; std::atomic<unsigned> seen[8]{};')
cpp=cpp.replace('++finished;}', 'seen[d[0]]=d[1];++finished;}')
cpp=cpp.replace('std::span<const u32>){Task child=Leaf(d);', 'std::span<const u32> c){Task ce=Leaf(c);while(!ce.handle.done()){ce.handle.resume();if(!ce.handle.done())co_yield Task::promise_type::empty{};}Task child=Leaf(d);')
cpp+=r'''
std::vector<unsigned> released;
struct Owner { T2004::CopyOwner copy; unsigned id; };
int Capture(void*,LiftVcSpan* d,uint32_t nd,LiftVcSpan* c,uint32_t nc,void** out) {
 auto p=std::make_unique<Owner>();p->id=d[0].words[0];p->copy.words.resize(nd+nc);
 for(unsigned i=0;i<nd+nc;++i){auto& span=i<nd?d[i]:c[i-nd];if(!span.dwords)continue;
  auto& v=p->copy.words[i];v.assign(span.words,span.words+span.dwords);span.words=v.data();}
 *out=p.release();return 0;
}
void Release(void* p){auto o=static_cast<Owner*>(p);if(o){released.push_back(o->id);delete o;}}
void Check(bool ok){if(!ok)std::abort();}
void Until(auto predicate){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(3);
 while(!predicate()&&std::chrono::steady_clock::now()<end)std::this_thread::yield();Check(predicate());}
int main(){using AmdGpu::Liverpool; bool fault=false;T2004::Queue<Liverpool> pending;
 Liverpool gpu;Rasterizer raster;gpu.rasterizer=&raster;unsigned observed=0;
 auto submit=[&](unsigned id){u32 source[2]={id,100+id};u32 constants[2]={id+4,200+id};LiftVcSpan d{0x500000,source,2},c{0x600000,constants,2};
  pending.Enqueue(gpu,fault,&d,1,&c,1,Capture,Release,nullptr,[](auto,auto){return true;});
  source[0]=99;source[1]=0;constants[0]=99;constants[1]=0; // immediate caller reuse; owned bytes must survive
 };
 submit(0);gpu.Start();Until([&]{return probes.load()>0;});
 // N is actively suspended in CP. Producer captures/publishes N+1..N+3 without completing N.
 for(unsigned i=1;i<4;++i)submit(i);
 Check(pending.Size()==4&&pending.Bytes()==64&&released.empty()&&!gpu.IsSubmitComplete(1));
 puts("OBS producer_return_N+1..N+3 while CP_N_suspended; four owners live");++observed;
 for(unsigned i=0;i<4;++i){
  Check(!gpu.IsSubmitComplete(i+1));allowed[i+4]=true;Until([&]{return seen[i+4].load()==200+i;});Check(!gpu.IsSubmitComplete(i+1));allowed[i]=true;Check(gpu.WaitSubmitTicket(i+1));
  Check(seen[i]==100+i); // borrowed source was reused after Enqueue
  if(i<3)Check(!gpu.IsSubmitComplete(i+2));
  pending.Retire(gpu);Check(released.size()==i+1&&released.back()==i);
  Check(pending.Size()==3-i&&pending.Bytes()==16*(3-i));
  Check(raster.flushes==i+1); // completion includes marker flush, not GPU completion
  printf("OBS ticket=%u payload=%u released=%u live=%zu\n",i+1,seen[i].load(),released.back(),pending.Size());++observed;
 }
 Check(!fault&&finished==8&&probes==0&&observed==5);
 puts("PASS four in-flight batches, producer/CP overlap witness, immutable words, FIFO independent completion and exact owner retirement");
}
'''
(W/'bank.cpp').write_text(cpp)
rows=[]
flags=['-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(R/'renderer/base133/layers/01')]
commands=[['clang++-19',*flags,str(W/'bank.cpp'),'-o',str(W/'bank')],[str(W/'bank')]]
for i,cmd in enumerate(commands):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
 (O/f'bank-{i}.log').write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout,p.stderr[-3000:] if p.returncode else '',flush=True)
 rows.append(dict(command=[v.replace(str(R), "{ROOT}") for v in cmd],returncode=p.returncode))
 if p.returncode:raise SystemExit(p.returncode)
paths=['scripts/t2004/worker_bank.py','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/video_core/amdgpu/liverpool.h','renderer/base133/layers/01/backend.cpp','runtime/switch/source/lift_videocore_bridge.c']
receipt=dict(task='T2484',status='PASS',base='caccffbe68a4249a0aebb2086961e86dd377da50',reuse='c1a0a871a078c18e1fcfc58b33bd6fffba9040f4',commands=rows,source_sha256={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in paths},generated_sha256=hashlib.sha256((W/'bank.cpp').read_bytes()).hexdigest(),limits=['Linux ASan/UBSan directed fixture; no performance measurement, Vulkan, Switch or Thor execution','Production Queue plus verbatim first (__SWITCH__) worker/publication/ticket/destructor/Task methods; fake yielding PM4 leaf and rasterizer','Own observation points are printf witnesses, not production instrumentation','Only top-level DCB/CCB owned; indirect guest command/resource memory remains borrowed','Does not remove or validate removal of present/invalidation ordering barriers'])
(O/'bank.json').write_text(json.dumps(receipt,indent=2)+'\n')
