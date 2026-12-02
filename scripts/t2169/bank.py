"""Literal upstream/local sequence bank, OFF source equivalence and real leases."""
import json,pathlib,subprocess,sys
R=pathlib.Path(sys.argv[1]);O=R.parent;B=O/'bank';B.mkdir(exist_ok=True)
recipe=json.loads((O/'recipe.json').read_text());gp='renderer/base133/layers/01/vk_rasterizer.cpp';src=(R/gp).read_text()
old=subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+gp],text=True)
def block(text,marker,start=0):
    a=text.index(marker,start);return text[a:text.index('\n}',a)+2]
helper=block(src,'void Rasterizer::FlushPeriodically()')
second=src.index('void Rasterizer::FlushPeriodically()',src.index('void Rasterizer::FlushPeriodically()')+1)
assert helper==block(src,'void Rasterizer::FlushPeriodically()',second)
for name in ['Draw','DrawIndirect','DispatchDirect','DispatchIndirect']:
    marker='void Rasterizer::'+name+'(';position=0
    for branch in range(2):
        candidate=block(src,marker,position);baseline=block(old,marker,0 if not branch else old.index(marker)+len(marker))
        assert candidate.replace('    FlushPeriodically();\n','')==baseline
        assert candidate.index('FlushPeriodically();')<candidate.index('Candidate115::Preparation')
        position=src.index(marker,position)+len(marker)
up=block((O/'upstream-rasterizer.cpp').read_text(),'void Rasterizer::FlushPeriodically()')
assert helper.replace('        Flush();','        scheduler.Flush();')==up
cpp=r'''
#include <cassert>
#include <functional>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <vector>
#include "candidate115.h"
#include "t1285_snapshot.h"
#include "video_core/renderer_vulkan/submit_draw_config.h"
using u64=uint64_t;using u32=uint32_t;
struct SubmitInfo{};
struct Scheduler {u64 tick=1,done=0;unsigned reads=0;bool fail=false;std::vector<u64> events;std::vector<std::function<void()>> pending;
u64 CurrentTick(){++reads;return tick;}bool IsFree(u64 t){return t<=done;}
template<class F>void DeferOperation(F f){pending.emplace_back(std::move(f));}
void Flush(SubmitInfo&){events.push_back(1000+tick);++tick;if(fail)throw 7;}
void Flush(){SubmitInfo i;Flush(i);}
void Pop(){auto q=std::move(pending);pending.clear();for(auto& f:q)f();}
};
struct State{Scheduler scheduler;const u32 submit_draw_interval;u64 last_submit_tick=0;u32 draws_since_submit=0;
State(u32 n):submit_draw_interval(n){}
u64 Flush(){const u64 t=scheduler.CurrentTick();SubmitInfo info{};scheduler.Flush(info);return t;}
};
'''
cpp+='struct Reference:State{using State::State;'+up.replace('Rasterizer::','')+'};\n'
cpp+='struct Candidate:State{using State::State;'+helper.replace('Rasterizer::','')+'};\n'
cpp+=r'''
struct Legacy:State{using State::State;void FlushPeriodically(){}};
template<class C>void Entry(C& c,int type,int result){
c.FlushPeriodically(); // checked to precede both real preparation scopes in all eight bodies
Candidate115::Preparation prep{c.scheduler};T1285::Preparation snapshot;
c.scheduler.events.push_back(100+type); // count also covers discard and HLE outcomes
if(result){c.scheduler.events.push_back(200+result);return;}
c.scheduler.events.push_back(300+type);prep.Consumed(c.scheduler.tick);snapshot.Consumed(c.scheduler.tick);
}
int main(int argc,char** argv){size_t cases=0;
for(u32 interval:{0u,1u,2u,50u,UINT32_MAX}){
Reference r(interval);Candidate c(interval);
for(int i=0;i<240;++i){
 if(i%37==0){r.scheduler.Flush();c.scheduler.Flush();}
 if(i==130){r.scheduler.tick+=4;c.scheduler.tick+=4;}
 Entry(r,i%4,i%3);Entry(c,i%4,i%3);
 assert(r.scheduler.events==c.scheduler.events);assert(r.last_submit_tick==c.last_submit_tick&&r.draws_since_submit==c.draws_since_submit);++cases;
}
// Reach UINT32_MAX without billions of draws; include the next-tick reset.
if(interval){r.last_submit_tick=r.scheduler.tick;c.last_submit_tick=c.scheduler.tick;r.draws_since_submit=c.draws_since_submit=interval-1;
r.FlushPeriodically();c.FlushPeriodically();assert(r.scheduler.events==c.scheduler.events);r.FlushPeriodically();c.FlushPeriodically();assert(r.scheduler.events==c.scheduler.events);++cases;}
}
Legacy l(0);Candidate off(0);for(int i=0;i<100;++i){Entry(l,i%4,i%3);Entry(off,i%4,i%3);}assert(l.scheduler.events==off.scheduler.events);
// OFF must not read CurrentTick in the helper at all.
Candidate no_read(0);for(int i=0;i<50;++i)no_read.FlushPeriodically();assert(no_read.scheduler.reads==0);
// Real Candidate115 retirement holds the lease through recording and completion.
Candidate115::a=true;Candidate c(1);bool retired=false;u64 sealed=0;
c.FlushPeriodically();assert(Candidate115::preparation==nullptr&&T1285::preparation==nullptr);
{
 Candidate115::Preparation p{c.scheduler};Candidate115::Retire(c.scheduler,[&]{retired=true;});
 c.scheduler.done=UINT64_MAX;c.scheduler.Pop();assert(!retired); // unfinished lease
 c.scheduler.done=0;p.Consumed(c.scheduler.tick);
}
c.scheduler.Pop();assert(!retired);c.scheduler.done=c.scheduler.tick;c.scheduler.Pop();assert(retired);
{
 struct Pool{u64* out;};Pool pool{&sealed};T1285::Preparation p;
 p.Track(&pool,[](void* v,u64 tick){*static_cast<Pool*>(v)->out=tick;});
 p.Consumed(c.scheduler.tick);
}assert(sealed==c.scheduler.tick);
// Failed submit cannot open scopes or consume the next draw's resources.
Candidate failed(1);failed.scheduler.fail=true;try{Entry(failed,0,0);assert(false);}catch(int){}
assert(Candidate115::preparation==nullptr&&T1285::preparation==nullptr);assert(failed.scheduler.events.size()==1);
using namespace Vulkan::SubmitDrawConfig;u32 v=77;
for(auto s:{"","-1","+1"," 2","2x","4294967296","1\n2"}){assert(!Parse(s,v)&&v==0);}
assert(!Parse(std::string_view{"1\0x",3},v)&&v==0);
for(auto s:{"0","1","2","50","4294967295","50\n","2\r\n"})assert(Parse(s,v));
std::filesystem::current_path(argv[1]);
assert(Load("T2169ABSENT")==0);assert(Load("../BAD")==0);
{std::ofstream f("T2169TEST-submit-draw-interval.cfg");f<<"50\n";}
const u32 frozen=Load("T2169TEST");assert(frozen==50);
{std::ofstream f("T2169TEST-submit-draw-interval.cfg");f<<"malformed";}
assert(frozen==50&&Load("T2169TEST")==0);
std::cout<<cases<<" exact sequence cases PASS; OFF/leases/config PASS\n";
}
'''
(B/'bank.cpp').write_text(cpp)
cmd=['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(R/'renderer/base133/layers/01'),'-I'+str(R/'renderer/base133/base'),str(B/'bank.cpp'),'-o',str(B/'bank')]
subprocess.run(cmd,check=True);p=subprocess.run([str(B/'bank'),str(B)],capture_output=True,text=True);(B/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(B/'bank.json').write_text(json.dumps(dict(status='PASS',cases=int(p.stdout.split()[0]),intervals=[0,1,2,50,4294967295],literal_upstream_algorithm=True,eight_entry_bodies_off_identical=True,preparation_retirement='real Candidate115/T1285 headers, mocked scheduler completion',config='real parser/loader; missing/malformed OFF; const snapshot',sanitizers=['ASan','UBSan'],limits=['Fake scheduler and command outcomes; no Vulkan queue or graphics validation.']),indent=2));print(p.stdout,flush=True)
