"""Differentially execute the exact baseline/candidate preparation loops with callback spies.
This tests orchestration/ownership, not Vulkan, real memory tracking or PM4 readback.
"""
from pathlib import Path
import subprocess,sys,json
r=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
def loop(s):
 a=s.index('    bool uses_dma = false;',s.index('bool Rasterizer::BindResources')) if '    bool uses_dma = false;' in s else s.index('    const auto& plan = pipeline->GetBindingPlan();',s.index('bool Rasterizer::BindResources'))
 b=s.index('    return true;',a)
 return s[a:b]
baseline=subprocess.check_output(['git','--git-dir='+sys.argv[3],'show','50623881:renderer/base133/layers/01/vk_rasterizer.cpp'],text=True)
candidate=(r/'renderer/base133/layers/01/vk_rasterizer.cpp').read_text()
header='renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
assert (r/header).read_text()==subprocess.check_output(['git','--git-dir='+sys.argv[3],'show','50623881:'+header],text=True)
# Cache changes only orchestration. Resource resolution, synchronization, reset and
# HLE bypass bodies must remain byte-identical to F4, including every barrier.
for name in ['BindBuffers','BindTextures','IsComputeMetaClear','IsComputeImageCopy','IsComputeImageClear']:
 def body(source):
  a=source.index('Rasterizer::'+name+'(');b=source.index('\n}\n',a)+3
  return source[a:b]
 assert body(baseline)==body(candidate),name

prefix=r'''
#include <cassert>
#include <array>
#include <vector>
#include <span>
#include <utility>
#include <random>
#include <cstdint>
#include "video_core/renderer_vulkan/resource_binding_plan.h"
namespace Shader { constexpr unsigned MaxStageTypes=6; namespace Backend { struct Bindings {unsigned unified{},buffer{},user_data{};}; }
struct Info {std::vector<unsigned> buffers,images,samplers; bool uses_dma{}; unsigned ud{},generation{};
void PushUd(Backend::Bindings& b,std::vector<uint64_t>& out) const {out.push_back((uint64_t(generation)<<32)|ud);++b.user_data;}};
}
struct Pipe { std::array<const Shader::Info*,6> stages; Vulkan::ResourceBindingPlan<Shader::Info,6> plan;
Pipe(std::array<const Shader::Info*,6> s):stages(s),plan(s){} auto GetStages() const {return std::span{stages};} const auto& GetBindingPlan()const{return plan;} };
namespace T1285 {inline bool consumer{};}
namespace Common { struct RecursiveSharedLock {template<class T> RecursiveSharedLock(T&) {}}; }
struct Range { unsigned lower(){return 1;} unsigned upper(){return 4;} };
struct Cache {void SynchronizeBuffersInRange(unsigned,unsigned){}};
struct Liverpool {unsigned regs{};};
std::vector<uint64_t> MakeUserData(unsigned r){return {r};}
struct Runner {
std::vector<unsigned> set_writes,trace; std::vector<uint64_t> push_data;Liverpool lv;Liverpool* liverpool=&lv;
bool snapshot_consumer=true,fault_process_pending=false;int mapped_ranges_mutex{};std::array<Range,1> mapped_ranges;Cache buffer_cache;
unsigned cursor{};
void BindTextures(const Shader::Info& s,Shader::Backend::Bindings& b){
trace.push_back(1); trace.push_back(s.generation);
for(auto n:s.images){set_writes[cursor++]=b.unified; b.unified+=n?n:1;}
for(auto n:s.samplers){set_writes[cursor++]=b.unified++;trace.push_back(n);}}
void BindBuffers(const Shader::Info& s,Shader::Backend::Bindings& b,std::vector<uint64_t>& p){
assert(T1285::consumer);trace.push_back(2);trace.push_back(s.generation);
for(auto n:s.buffers){set_writes[cursor++]=b.unified++;p.push_back(n+b.buffer++);}}
void Base(const Pipe* pipeline) { LOOP_BASE }
void Candidate(const Pipe* pipeline) { LOOP_CANDIDATE }
};
int main(){
 uint64_t ticks=0;auto clock=[&]{return ++ticks;};
 {Vulkan::R3::ObjectScope outer{2,clock};outer.Emitted();assert(Vulkan::R3::object_class==2);
  {Vulkan::R3::BindScope bind{clock};}
  {Vulkan::R3::ObjectScope inner{3,clock};assert(Vulkan::R3::object_class==3);}
  assert(Vulkan::R3::object_class==2);}
 assert(Vulkan::R3::object_class==0);
 if constexpr(R3_TIMING){assert(Vulkan::R3::calls[2]==1 && Vulkan::R3::calls[3]==1 && Vulkan::R3::bind_calls[2]==1 && Vulkan::R3::emitted[2]==1 && Vulkan::R3::object_ns[2]>0 && Vulkan::R3::emitted[3]==0 && Vulkan::R3::wall_ns[2]>0 && Vulkan::R3::bind_ns[2]>0);}
 else {assert(ticks==0 && Vulkan::R3::calls[2]==0 && Vulkan::R3::bind_ns[2]==0);}
 std::mt19937 rng(2628);
 for(unsigned trial=0;trial<10000;++trial){
  std::array<Shader::Info,6> infos;
  std::array<const Shader::Info*,6> stages{};
  for(unsigned k=0;k<6;++k){auto& s=infos[k];s.uses_dma=rng()%2;s.ud=rng();
   s.buffers.resize(rng()%5);s.images.resize(rng()%5);s.samplers.resize(rng()%5);if(rng()%2)stages[k]=&s;}
  {Pipe pipe(stages);
   for(unsigned epoch=0;epoch<4;++epoch){ // Same owner/pointers, changed sharp/UD/handles each invocation.
    for(auto& s:infos){s.generation=epoch;s.ud=rng();for(auto& x:s.images)x=rng()%8;for(auto& x:s.buffers)x=rng();for(auto& x:s.samplers)x=rng();}
    Runner a,b; a.Base(&pipe);b.Candidate(&pipe);
    assert(a.trace==b.trace && a.set_writes==b.set_writes && a.push_data==b.push_data && a.fault_process_pending==b.fault_process_pending);
   }
  }
  assert(Vulkan::R3::live_plans==0 && Vulkan::R3::plan_bytes==0);
  // Rebuild after metadata mutation/replacement; no persistent plan or IDs survive.
  infos[0].buffers.push_back(42);stages[0]=&infos[0];Pipe replacement(stages);Runner a,b;a.Base(&replacement);b.Candidate(&replacement);assert(a.set_writes==b.set_writes);
 }
 assert(Vulkan::R3::live_plans==0);
}
'''
source=prefix.replace('LOOP_BASE',loop(baseline)).replace('LOOP_CANDIDATE',loop(candidate));(o/'differential.cpp').write_text(source)
cmd=['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(r/'renderer/base133/base'),str(o/'differential.cpp'),'-o',str(o/'differential')]
p=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(o/'differential')],capture_output=True,text=True);(o/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(o/'tests.json').write_text(json.dumps(dict(status='PASS',loops=50000,sanitizers=['ASan','UBSan'],coverage='exact production preparation loops with callback spies; no Vulkan/PM4 acceptance',command=cmd),indent=2))
print('PASS 50000 differential loop invocations ASan/UBSan, mutations and replacement')

