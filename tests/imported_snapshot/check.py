"""Extend T1271 fixture with extracted production StreamBuffer methods.
Local GPU covers ring copy/mutation, not the renderer's conservative eligibility
gate (the captured shader has a writable destination and is excluded there).
"""
from pathlib import Path
import argparse,subprocess,json,hashlib
from build import BASE,patch
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--capture',type=Path,required=True);a=ap.parse_args()
o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[2]
s=(BASE/'tree/video_core/buffer_cache/buffer.cpp').read_text()
fixed=patch('src__video_core__buffer_cache__buffer.cpp.o',s)
body=fixed[fixed.index('std::pair<u8*, u64> StreamBuffer::Map'):fixed.index('\n} // namespace VideoCore',fixed.index('StreamBuffer::Map'))]
import re
body=re.sub(r'(?m)^(std::pair<u8\*, u64>|void|bool) StreamBuffer::',r'template<class Scheduler> \1 Ring<Scheduler>::',body)
header='''#pragma once
#include <algorithm>
#include <vector>
#include <optional>
#include <span>
#include <cstdint>
#include <cassert>
#include "t1285_snapshot.h"
#ifndef ASSERT
#define ASSERT(x) assert(x)
#endif
namespace Fixture {
using u8=uint8_t;using u64=uint64_t;
namespace Common {inline u64 AlignUp(u64 x,u64 a){return ((x+a-1)/a)*a;}}
namespace T31 {inline u64 device_peak,staging_peak;inline void Peak(u64&,u64){}}
enum class MemoryUsage {Stream,Download,Upload,DeviceLocal};
inline bool (*flush)(u64,u64)=nullptr;
inline void vmaFlushAllocation(void*,int,u64 a,u64 n){if(flush)assert(flush(a,n));}
inline void vmaInvalidateAllocation(void*,int,u64,u64){assert(false);}
struct Instance {u64 NonCoherentAtomSize(){return 64;} void* GetAllocator(){return nullptr;}};
constexpr u64 WATCHES_INITIAL_RESERVE=16,WATCHES_RESERVE_CHUNK=16;
template<class Scheduler> struct Ring {
 struct Watch {u64 tick{},upper_bound{};};
 u64 offset{},mapped_size{};std::vector<Watch> current_watches;size_t current_watch_cursor{};
 std::optional<size_t> invalidation_mark;std::vector<Watch> previous_watches;size_t wait_cursor{};u64 wait_bound{};
 bool is_coherent=true;MemoryUsage usage=MemoryUsage::Stream;u64 size_bytes;std::span<u8> mapped_data;
 Instance inst;Instance* instance=&inst;Scheduler* scheduler;struct {int allocation{};} buffer;
 Ring(Scheduler& s,std::span<u8> data):size_bytes(data.size()),mapped_data(data),scheduler(&s){current_watches.resize(16);previous_watches.resize(16);}
 std::pair<u8*,u64> Map(u64 size,u64 alignment=0,bool allow_wait=true);
 void Commit();void CommitSnapshot();void SealSnapshots(u64);void CommitTick(u64);
 void ReserveWatches(std::vector<Watch>&,size_t);bool WaitPendingOperations(u64,bool);
};
'''+body+'\n}\n'
(o/'ring.h').write_text(header)
(o/'t1285_snapshot.h').write_bytes((Path(__file__).parent/'t1285_snapshot.h').read_bytes())
unit='''#include "ring.h"
#include <array>
struct Scheduler {uint64_t tick=1,completed=0;uint64_t CurrentTick(){return tick;}bool IsFree(uint64_t t){return t<=completed;}void Wait(uint64_t t){assert(IsFree(t));}};
int main(){
 T1285::enabled=true;
 assert(T1285::Overlap({100,20},{119,2}));assert(!T1285::Overlap({100,20},{120,2}));
 T1285::Written(100,20);assert(!T1285::Untouched(110,1));assert(T1285::Untouched(120,1));
 Scheduler s;std::array<uint8_t,64> data{};Fixture::Ring r(s,std::span<uint8_t>(data));
 auto [p,a]=r.Map(48,1,false);assert(p&&a==0);r.Commit();
 assert(!r.Map(32,1,false).first);assert(!r.Map(32,1,false).first);
 s.completed=1;s.tick=2;assert(r.Map(32,1,false).first);r.Commit();
 assert(r.Map(32,1,false).first);r.Commit();
 assert(r.current_watch_cursor==1&&r.current_watches[0].upper_bound==64);
 assert(!r.Map(64,1,false).first);s.completed=2;s.tick=3;assert(r.Map(64,1,false).first);r.Commit();
 // Fill stale watches with same-tick values, exercising the original index bug.
 r.current_watches[1].tick=s.tick;
 assert(!r.Map(1,1,false).first);s.completed=3;s.tick=4;assert(r.Map(1,1,false).first);r.Commit();
 assert(!r.Map(65,1,false).first);
 // T1299: reserve in T, complete T in preparation, consume in T+1.
 Scheduler q;std::array<uint8_t,64> bytes{};Fixture::Ring pending(q,std::span<uint8_t>(bytes));
 auto seal=[](void* p,uint64_t t){static_cast<decltype(pending)*>(p)->SealSnapshots(t);};
 {
   T1285::Preparation prep;prep.Track(&pending,seal);
   assert(pending.Map(24,1,false).first);pending.CommitSnapshot();
   assert(pending.Map(24,1,false).first);pending.CommitSnapshot();
   q.completed=1;q.tick=2; // Finish/Flush during preparation
   assert(!pending.Map(32,1,false).first);assert(!pending.Map(32,1,true).first);
   prep.Consumed(q.CurrentTick());
   q.completed=2;q.tick=3; // second intermediate Finish and later consumer
   assert(!pending.Map(32,1,false).first);
   prep.Consumed(q.CurrentTick());
 }
 assert(!pending.Map(32,1,false).first);q.completed=3;q.tick=4;
 assert(pending.Map(32,1,false).first);pending.Commit();
 // No recorded consumer: early exit cancels only unresolved reservations.
 Scheduler e;Fixture::Ring cancelled(e,std::span<uint8_t>(bytes));
 {
   T1285::Preparation prep;prep.Track(&cancelled,seal);
   assert(cancelled.Map(64,1,false).first);cancelled.CommitSnapshot();
   e.completed=1;e.tick=2;assert(!cancelled.Map(1,1,false).first);
 }
 assert(cancelled.Map(1,1,false).first);cancelled.Commit();
 // Previously consumed watches must survive cancellation of a later preparation.
 e.completed=0;
 {
   T1285::Preparation prep;prep.Track(&cancelled,seal);
   assert(cancelled.Map(30,1,false).first);cancelled.CommitSnapshot();
 }
 assert(!cancelled.Map(64,1,false).first);e.completed=2;
 assert(cancelled.Map(64,1,false).first);
 // Partial prefix reuse + cancellation + another wrap must preserve a still
 // live watch from the previous generation (two generations, two ticks).
 Scheduler f;Fixture::Ring generations(f,std::span<uint8_t>(bytes));
 assert(generations.Map(32,1,false).first);generations.Commit();
 f.tick=2;assert(generations.Map(32,1,false).first);generations.Commit();
 f.completed=1;f.tick=3;
 {
   T1285::Preparation prep;prep.Track(&generations,seal);
   assert(generations.Map(16,1,false).first);generations.CommitSnapshot();
 }
 assert(!generations.Map(64,1,false).first);
 f.completed=2;assert(generations.Map(64,1,false).first);
}
'''
# Compile the production all-stage gate itself against minimal descriptor types.
raster=Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree/video_core/renderer_vulkan/vk_rasterizer.cpp')
patched=patch('src__video_core__renderer_vulkan__vk_rasterizer.cpp.o',raster.read_text())
gate=patched[patched.index('        bool safe=true;'):patched.index('        if (!T1285::consumer)')]
policy='''
struct Desc {bool special{},is_written{},is_formatted{};bool IsSpecial()const{return special;}};
struct Stage {bool uses_dma{};std::vector<int> images;std::vector<Desc> buffers;};
struct Pipeline {std::vector<const Stage*> stages;const auto& GetStages(){return stages;}};
void Gate(Pipeline* pipeline){
'''+gate+'''}
void TestGate(){
 Stage a,b;a.buffers.resize(1);b.buffers.resize(1);Pipeline p{{&a,&b}};
 Gate(&p);assert(T1285::consumer);
 b.buffers[0].is_written=true;Gate(&p);assert(!T1285::consumer);
 b.buffers[0].is_written=false;b.images.push_back(1);Gate(&p);assert(!T1285::consumer);
 b.images.clear();b.buffers[0].is_formatted=true;Gate(&p);assert(!T1285::consumer);
 b.buffers[0].is_formatted=false;b.buffers[0].special=true;Gate(&p);assert(!T1285::consumer);
 b.buffers[0].special=false;b.uses_dma=true;Gate(&p);assert(!T1285::consumer&&T1285::uncertain);
 b.uses_dma=false;Gate(&p);assert(!T1285::consumer);T1285::uncertain=false;
}
'''
unit=unit.replace('int main(){',policy+'\nint main(){\n TestGate();')
(o/'unit.cpp').write_text(unit)
def run(c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(o/'check.log').open('a').write(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]
run(['g++','-std=c++20','-fsanitize=address,undefined','-g',o/'unit.cpp','-o',o/'unit']);run([o/'unit'])
(o/'control-ring.h').write_text(header.replace('current_watch_cursor - (T1285::enabled ? 1 : 0)','current_watch_cursor'))
(o/'control-unit.cpp').write_text(unit.replace('"ring.h"','"control-ring.h"'))
run(['g++','-std=c++20',o/'control-unit.cpp','-o',o/'control-unit'])
negative=subprocess.run([str(o/'control-unit')],capture_output=True,text=True)
assert negative.returncode!=0 and 'upper_bound==64' in negative.stderr,negative.stderr
(o/'control-negative.log').write_text(negative.stderr)
# Isolate the blocked111 defect from the earlier coalescing-index defect:
# identical current implementation and tests, but commit at reservation time.
(o/'early-retirement.cpp').write_text(unit.replace('.CommitSnapshot()','.Commit()'))
run(['g++','-std=c++20',o/'early-retirement.cpp','-o',o/'early-retirement'])
negative_tick=subprocess.run([str(o/'early-retirement')],capture_output=True,text=True)
assert negative_tick.returncode!=0 and '!pending.Map(32,1,false).first' in negative_tick.stderr,negative_tick.stderr
(o/'early-retirement-negative.log').write_text(negative_tick.stderr)
(o/'config.cpp').write_text('''#include "t1285_snapshot.h"
#include <cassert>
int main(int argc,char** argv){assert(argc==3);T1285::Freeze(argv[1]);assert(T1285::enabled==(argv[2][0]=='1'));T1285::Freeze("/missing");assert(T1285::enabled==(argv[2][0]=='1'));T1285::Written(1,5);assert(T1285::writes.empty()==!T1285::enabled);}
''')
run(['g++','-std=c++20',o/'config.cpp','-o',o/'config'])
for mode in ['0','1']:
 (o/(mode+'.cfg')).write_text(mode+'\n');run([o/'config',o/(mode+'.cfg'),mode])
run([o/'config',o/'missing.cfg','0'])
runner=(root/'tests/t1172_capture/lavapipe.cpp').read_text()
runner='#include "ring.h"\n'+runner
needle='  Event("inputs_verified",snap.ordinal,snap.tick);accepted=true;'
assert runner.count(needle)==1
runner=runner.replace(needle,needle+'''
  // Snapshot from CPU-coherent input, then mutate the original before dispatch.
  T1285::enabled=true;
  Fixture::Ring ring(scheduler,std::span<uint8_t>((uint8_t*)T351::capture_map+12288,4096));
  ring.is_coherent=false;
  Fixture::flush=[](uint64_t a,uint64_t n){return T351::Sync(12288+a,n,true);};
  T1285::Preparation preparation;
  preparation.Track(&ring,[](void* p,uint64_t tick){static_cast<decltype(ring)*>(p)->SealSnapshots(tick);});
  auto [snapshot,snapshot_offset]=ring.Map(ranges[1],256,false);assert(snapshot);
  memcpy(snapshot,(uint8_t*)T351::capture_map+4096,ranges[1]);ring.CommitSnapshot();
  // Real intermediate submission/completion. The pending snapshot must survive.
  scheduler.Finish();
  assert(!ring.Map(4096,256,false).first);
  infos[1].offset=12288+snapshot_offset;v.vkUpdateDescriptorSets(dev,1,&ws[1],0,nullptr);
  auto mutated=data[1];for(auto& x:mutated)x^=0x5a;
  memcpy((uint8_t*)T351::capture_map+4096,mutated.data(),mutated.size());assert(T351::Sync(4096,mutated.size(),true));
  data[1]=mutated; // final source check must observe the mutation
''')
needle='v.vkCmdDispatch(VkCommandBuffer(cb),snap.groups[0],snap.groups[1],snap.groups[2]);'
assert runner.count(needle)==1
runner=runner.replace(needle,needle+'preparation.Consumed(scheduler.CurrentTick());')
# Pending preparation stays alive through the wait; test checks its eventual
# retirement separately above. This additional Finish is one real submission.
runner=runner.replace('submits==3','submits==4')
runner=runner.replace('\\"inputs_unchanged\\":true','\\"inputs_unchanged\\":false')
(o/'snapshot.cpp').write_text(runner)
run(['python3',root/'tests/t1172_capture/lavapipe.py',o/'gpu',a.capture,'--runner',o/'snapshot.cpp','--mutated-source'])
(o/'receipt.json').write_text(json.dumps(dict(status='PASS',task='T1299 (tick consumidor del snapshot)',source_sha256=hashlib.sha256(s.encode()).hexdigest(),extracted_methods=['Map','Commit','CommitTick','CommitSnapshot','SealSnapshots','ReserveWatches','WaitPendingOperations'],unit='ASan+UBSan T reserve/Finish/consume T+1/wrap; last consumer; multiple bindings; early cancel; consumed-watch preservation; gate; OFF',gpu='lavapipe real captured shader, real intermediate scheduler.Finish after CommitSnapshot, original mutated; full destination comparison',limitations=['host adapter for ring allocation and cache flush','capture writable output intentionally bypasses production eligibility; no Horizon result']),indent=2)+'\n')
print('PASS wrap pending rejects; completed reuses; local GPU preserves snapshot after source mutation')
