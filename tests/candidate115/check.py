"""Extract and exercise production arena/lifetime policy with deterministic fences.
Host allocation adapter only; real Vulkan dispatch validation is separate.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
from build import BASE, patch, HERE

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--source',type=Path);a=ap.parse_args()
    o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(HERE/'candidate115.h',o/'candidate115.h')
    shutil.copyfile(HERE/'journal115.h',o/'journal115.h')
    s=patch('src__video_core__buffer_cache__buffer.cpp.o',(BASE/'tree/video_core/buffer_cache/buffer.cpp').read_text())
    if a.source:
        s=(a.source/'buffer.cpp').read_text()
        shutil.copyfile(a.source/'t1285_snapshot.h',o/'t1285_snapshot.h')
    body=s[s.index('void StreamBuffer::Seal115'):s.index('\n} // namespace VideoCore',s.index('void StreamBuffer::Seal115'))]
    fixture=r'''
#include "candidate115.h"
#include <deque>
#include <span>
#include <cstring>
using u64=uint64_t;using u8=uint8_t;
#define ASSERT(x) assert(x)
namespace Common {u64 AlignUp(u64 a,u64 n){return (a+n-1)/n*n;}}
namespace T31 {u64 device_peak,staging_peak;void Peak(u64&,u64){}}
struct Scheduler {
 u64 tick=1,completed=0;
 struct Pending {std::move_only_function<void()> callback;u64 gpu_tick;};
 std::deque<Pending> ops;
 u64 CurrentTick(){return tick;}bool IsFree(u64 t){return t<=completed;}
 void Wait(u64 t){assert(t!=UINT64_MAX);if(t>=tick)tick=t+1;completed=t;}
 template<class F>void DeferOperation(F&& f){ops.push_back({std::forward<F>(f),tick});}
 void Pop(){while(!ops.empty()&&IsFree(ops.front().gpu_tick)){ops.front().callback();ops.pop_front();}}
 void Finish(){completed=tick++;Pop();}
};
enum class MemoryUsage {DeviceLocal,Download,Upload,Stream};
struct Instance {u64 NonCoherentAtomSize(){return 64;}void* GetAllocator(){return nullptr;}};
inline void vmaFlushAllocation(void*,int,u64,u64){}
inline void vmaInvalidateAllocation(void*,int,u64,u64){}
constexpr int AllFlags=0;constexpr u64 WATCHES_RESERVE_CHUNK=16;
inline int live_allocations=0;
struct Storage {std::unique_ptr<u8[]> data;Storage(u64 n):data(new u8[n]){++live_allocations;}~Storage(){--live_allocations;}};
struct Buffer {
 Instance* instance;Scheduler* scheduler;MemoryUsage usage;u64 size_bytes;
 std::shared_ptr<Storage> storage;std::span<u8> mapped_data;bool is_coherent=true;struct{int allocation=0;}buffer;
 Buffer(Instance& i,Scheduler& s,MemoryUsage u,u64,int,u64 n):instance(&i),scheduler(&s),usage(u),size_bytes(n),storage(std::make_shared<Storage>(n)),mapped_data(storage->data.get(),n){}
 Buffer(Buffer&&)=default;Buffer& operator=(Buffer&&)=default;
};
struct StreamBuffer:Buffer {
 struct Watch{u64 tick{},upper_bound{};};
 u64 offset{},mapped_size{};std::vector<Watch> current_watches,previous_watches;
 size_t current_watch_cursor{},wait_cursor{};u64 wait_bound{};std::optional<size_t> invalidation_mark;
 StreamBuffer(Instance& i,Scheduler& s,u64 n):Buffer(i,s,MemoryUsage::Stream,0,AllFlags,n){current_watches.resize(16);previous_watches.resize(16);}
 std::pair<u8*,u64> Map(u64,u64=0,bool=true);void Commit();void Seal115(u64);void Rotate115();
 void ReserveWatches(std::vector<Watch>&,size_t);bool WaitPendingOperations(u64,bool);
};
'''.replace('#include <span>','#include <span>\n#include <optional>')+body
    if a.source:
        fixture='#include \"t1285_snapshot.h\"\n'+fixture
        fixture=fixture.replace('void Commit();void Seal115', 'void Commit();void CommitTick(u64);void CommitSnapshot();void SealSnapshots(u64);void Seal115')
    (o/'fixture.h').write_text(fixture)
    unit=r'''
#include "fixture.h"
int main(){
 Instance i;Scheduler s;Candidate115::a=true;
 int buffers=0,images=0,readbacks=0;
 {
  StreamBuffer ring(i,s,64);
  {
   Candidate115::Preparation p(s);
   Candidate115::Retire(s,[&]{++buffers;});Candidate115::Retire(s,[&]{++images;});
   s.DeferOperation([&]{++readbacks;});
   auto [ptr,a]=ring.Map(48,1);assert(ptr&&a==0);std::memset(ptr,0x5a,48);ring.Commit();
   s.Finish();assert(buffers==0&&images==0&&readbacks==1);
   assert(ring.current_watches[0].tick==UINT64_MAX);
   auto [next,b]=ring.Map(32,1);assert(next&&b==0&&next!=ptr);std::memset(next,0x66,32);ring.Commit();
   assert(live_allocations==2);for(int j=0;j<48;++j)assert(ptr[j]==0x5a);
   {Candidate115::Preparation nested(s);assert(Candidate115::preparation==&p);s.Finish();}
   assert(live_allocations==2&&buffers==0&&images==0);
   p.Consumed(s.CurrentTick());
  }
  assert(ring.current_watches[0].tick==s.CurrentTick());
  s.Pop();assert(buffers==0&&images==0&&live_allocations==2); // final consumer not submitted
  s.Finish();assert(buffers==1&&images==1&&live_allocations==1);
  // Normal ring coalescing and repeated nonblocking rejected wraps.
  Candidate115::a=true;
  assert(ring.Map(32,1,false).first);ring.Commit();
  assert(!ring.Map(48,1,false).first);assert(!ring.Map(48,1,false).first);
  s.Finish();assert(ring.Map(48,1,false).first);ring.Commit();
 }
 assert(live_allocations==0);
 // OFF is the original deferred queue, no preparation lease or arena rotation.
 Candidate115::a=false;{Candidate115::Preparation p(s);Candidate115::Retire(s,[&]{++buffers;});s.Finish();assert(buffers==2);}
 // Empty, non-consuming scopes seal transfer work conservatively too.
 Candidate115::a=true;{Candidate115::Preparation p(s);Candidate115::Retire(s,[&]{++images;});s.Finish();assert(images==1);}s.Finish();assert(images==2);
 unsigned checks=0,reports=0;
 auto check=[&](u64 a,u64 n){++checks;return a>=100&&a+n<=108;};
 auto report=[&](u64,u64){++reports;};
 assert(Candidate115::Destination(100,8,check,report));
 assert(!Candidate115::Destination(104,8,check,report));
 assert(!Candidate115::Destination(UINT64_MAX-3,8,check,report));
 assert(Candidate115::Destination(UINT64_MAX,0,check,report));
 assert(checks==2&&reports==2);
 std::puts("PASS retirement pending/submitted/final fence; readbacks; nested/empty/OFF; arena rotation/coalescing/double wrap; full range/overflow/no-write");
}
'''
    if a.source:
        unit=unit.replace(' Instance i;Scheduler s;Candidate115::a=true;',r'''
 Instance i;Scheduler s;Candidate115::a=true;
 // Combined A + copy: a completed reservation submission must not retire
 // either the old arena backing or the current snapshot before consumption.
 T1285::enabled=true;
 {
  StreamBuffer pool(i,s,64);
  {
   Candidate115::Preparation a_scope(s);
   T1285::Preparation copy_scope;
   copy_scope.Track(&pool,[](void* p,uint64_t tick){static_cast<StreamBuffer*>(p)->SealSnapshots(tick);});
   auto [ptr,offset]=pool.Map(48,1,false);assert(ptr);std::memset(ptr,0x37,48);pool.CommitSnapshot();
   s.Finish();assert(pool.current_watches[0].tick==UINT64_MAX);
   auto [next,off]=pool.Map(32,1,false);assert(next&&next!=ptr);pool.CommitSnapshot();
   s.Finish();assert(live_allocations==2);for(unsigned j=0;j<48;++j)assert(ptr[j]==0x37);
   copy_scope.Consumed(s.CurrentTick());a_scope.Consumed(s.CurrentTick());
  }
  assert(pool.current_watches[0].tick==s.CurrentTick());s.Pop();assert(live_allocations==2);
  s.Finish();assert(live_allocations==1);
 }
 assert(live_allocations==0);T1285::enabled=false;
''')
    (o/'unit.cpp').write_text(unit)
    subprocess.run(['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(o/'unit.cpp'),'-o',str(o/'unit')],check=True)
    with (o/'result.log').open('w') as log:subprocess.run([str(o/'unit')],stdout=log,stderr=subprocess.STDOUT,check=True)
    print((o/'result.log').read_text())

if __name__=='__main__':main()
