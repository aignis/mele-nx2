
from pathlib import Path
import subprocess,json,sys,os,re
p=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False);records=[]
def source(rel,old):
 return subprocess.check_output(['git','show','c88b77cc:'+rel],cwd=p,text=True) if old else (p/rel).read_text()
def run(cmd,label,negative=False):
 r=subprocess.run(list(map(str,cmd)),cwd=p,capture_output=True,text=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1'))
 (out/(label+'.log')).write_text(r.stdout+r.stderr);records.append(dict(label=label,command=list(map(str,cmd)),rc=r.returncode,expected='assert failure' if negative else 0));(out/'commands.json').write_text(json.dumps(records,indent=2));print(label,r.returncode,flush=True)
 assert (r.returncode!=0 if negative else r.returncode==0),(r.stdout+r.stderr)[-3000:]
for old in [True,False]:
 tag='before' if old else 'after';inc=out/tag;inc.mkdir()
 queue=source('renderer/switch_videocore/include/t8_invalidation_queue.h',old);(inc/'queue.h').write_text(queue)
 for test in [2,3]:
  s='#include "queue.h"\n#include <cassert>\n#include <thread>\n#include <atomic>\nint main(){T8::InvalidationQueue q;q.Open(0,10000);\n'
  if test==2:
   s+='unsigned applied=0;auto drain=[&]{auto b=q.Take();for(size_t i=0;i<b.count;i++){assert(b.ranges[i].end-b.ranges[i].begin==4);assert(b.ranges[i].begin%8==0);applied++;}};\nfor(int i=0;i<1000;i++){'
   s+=('assert(q.Push(i*8,4));' if old else 'if(q.Push(i*8,4).state==T8::InvalidationQueue::State::Full){drain();assert(q.Push(i*8,4).state==T8::InvalidationQueue::State::Accepted);}')
   s+='}drain();assert(applied==1000);}'
  else:
   s+='std::atomic<bool> published=false,finish=false,outside_flag=false;std::thread t([&]{'
   s+=('assert(!q.Push(UINT64_MAX-1,4));' if old else 'assert(q.Push(UINT64_MAX-1,4).state==T8::InvalidationQueue::State::Invalid);')
   s+='published=true;while(!finish)std::this_thread::yield();'
   if old:s+='outside_flag.store(true);'
   s+='});while(!published)std::this_thread::yield();auto b=q.Take();'
   s+=('assert(outside_flag.load());' if old else 'assert(b.failed);')
   s+='finish=true;t.join();}'
  src=inc/f'test{test}.cpp';src.write_text(s)
  run(['clang++-19','-std=c++20','-O1','-g','-pthread','-fsanitize=address,undefined',src,'-o',inc/f'test{test}'],f'{tag}-{test}-build')
  run(['timeout','30',inc/f'test{test}'],f'{tag}-{test}-run',old)
 # Runtime entry executed as a REAL different host thread, extracted verbatim.
 s=source('runtime/switch/source/runtime_lift.c',old);s=s[s.index('static void runtime_thread'):s.index('#ifdef LIFT_CEILING_SINK')]
 fixture='''#include <thread>
#include <cassert>
#define LIFT_STOP 4
static int g_thread_ran,g_entry_done;
static thread_local bool bound;
static void me1_threads_activate_main(){bound=true;}
static void mark(const char*){}
'''+s+'''int main(){me1_threads_activate_main();std::thread t([]{assert(!bound);runtime_thread(nullptr);assert(bound);});t.join();assert(g_thread_ran&&g_entry_done);}
'''
 (inc/'entry.cpp').write_text(fixture)
 run(['clang++-19','-std=c++20','-O1','-g','-pthread','-fsanitize=address,undefined',inc/'entry.cpp','-o',inc/'entry'],'%s-1-build'%tag)
 run([inc/'entry'],tag+'-1-run',old)
 # Actual backend present and bridge sink with minimal GPU fixture and trapped file I/O.
 s=source('renderer/switch_videocore/abi/backend.cpp',old);s=s[s.index('extern "C" int lift_vc_present'):s.index('extern "C" void lift_vc_invalidate_memory')]
 b=source('runtime/switch/source/lift_videocore_bridge.c',old);b=b[b.index('static void bridge_sink'):b.index('\nvoid lift_vc_bridge_attach')];b=b[:b.find('\nvoid lift_vc_bridge_profile_snapshot')] if '\nvoid lift_vc_bridge_profile_snapshot' in b else b
 fixture=r'''#include <atomic>
#include <cassert>
#include <cstdint>
#include <optional>
#include <array>
#include <thread>
#include "t8_frame_profile.h"
using u32=uint32_t;using u64=uint64_t;
static bool api_held,bridge_held;static int io;
static int trapped_fprintf(...){io++;return 0;}
namespace VideoCore {struct DirtyScanner {struct Counters {u64 bytes_hashed=1,invalidations=0,gen_skips=0,t8_scan_unmapped=0,t8_never_gpu_modified=0,t8_upload_unscanned=0;};Counters TakeFlipCounters(){return {};}};}
struct Rasterizer {VideoCore::DirtyScanner s;auto& GetDirtyScanner(){return s;}};
struct Context {std::array<std::optional<int>,1> buffers{1};Rasterizer r;Rasterizer* rasterizer=&r;void drain(){}} c;
static auto& active(){return c;}
static void apply_invalidations(Context&){}
static void require(bool b,const char*){assert(b);}
static void output_buffer(Context&,u32,const char*,bool){}
template<class F> void run_on_gpu(Context&,F f){f();}
template<class F> int invoke(const char*,F f){api_held=true;f();api_held=false;return 0;}
static u64 last_flip_ns;
static std::atomic<u64> drain_ns{},api_fail{},api_wait{};
'''+s+r'''
struct LiftRenderJob {int buffer_index;u64 flip_arg,flip_id;};
static int started=1;static unsigned long long bridge_fail,bridge_wait_ns,bridge_errors;
#define LOCK() (bridge_held=true)
#define UNLOCK() (bridge_held=false)
'''+b+r'''
int main(){LiftRenderJob j{0,1,1};for(int i=0;i<1000;i++)bridge_sink(&j,nullptr);assert(!api_held&&!bridge_held);assert(io==0);
 LiftVcProfile result{};assert(T8::Profile::snapshots.Read(result));assert(result.frames==1000&&result.bytes_hashed==1000);
 T8::Profile::Snapshots snaps;std::atomic<bool> done=false;std::thread w([&]{for(int i=0;i<10000;i++)snaps.Publish(LiftVcProfile{1,2,3});done=true;});while(!done){snaps.Read(result);assert(result.F_ns==result.frames*2&&result.R_cp_ns==result.frames*3);}w.join();snaps.Read(result);assert(result.frames==10000);
}
'''
 fixture=re.sub(r'\b(?:std::)?fprintf\(stderr,','trapped_fprintf(nullptr,',fixture)
 (inc/'profile.cpp').write_text(fixture)
 run(['clang++-19','-std=c++20','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(p/'renderer/switch_videocore/include'),'-I'+str(p/'runtime/switch/source'),inc/'profile.cpp','-o',inc/'profile'],tag+'-4-build')
 run([inc/'profile'],tag+'-4-run',old)
# Full new queue concurrency stress under sanitizers too.
run(['clang++-19','-std=c++20','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(p/'renderer/switch_videocore/include'),p/'tests/e1_b5/queue.cpp','-o',out/'stress'],'stress-build')
run(['timeout','60',out/'stress'],'stress-run')

# Execute the REAL overflow entry point and batch consumer with an exact-range mock rasterizer.
s=source('renderer/switch_videocore/abi/backend.cpp',False)
apply=s[s.index('static void apply_invalidations'):s.index('static void output_buffer')]
entry=s[s.index('extern "C" void lift_vc_invalidate_memory'):s.index('extern "C" int lift_vc_profile_error_snapshot')]
fixture=r"""#include <atomic>
#include <cassert>
#include <array>
#include <thread>
#include <mutex>
#include "t8_invalidation_queue.h"
using u64=uint64_t;
static thread_local bool hot;
#include <cstdlib>
#include <new>
void* operator new(size_t n){assert(!hot);if(void* p=std::malloc(n))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{std::free(p);}
void operator delete(void* p,size_t)noexcept{std::free(p);}
static std::array<bool,8000> seen{};
static bool range(u64 a,u64 n){return a%8==0&&n==4&&a/8<seen.size();}
struct Scanner {void NotifyExternalChange(){}};
struct Rasterizer {Scanner scanner;bool InvalidateMemory(u64 a,u64 n){assert(range(a,n));seen[a/8]=true;return true;}auto& GetDirtyScanner(){return scanner;}};
struct Context {bool faulted=false;Rasterizer r;Rasterizer* rasterizer=&r;} c;
T8::InvalidationQueue invalidations;
static std::mutex api;
static auto& active(){assert(!c.faulted);return c;}
static void require(bool ok,const char*){assert(ok);}
template<class F> int invoke(const char*,F f){std::lock_guard lock(api);f();return 0;}
template<class F> void run_on_gpu(Context&,F f){f();}
"""+apply+entry+r"""
int main(){invalidations.Open(0,1000000);
 // Force overflow deterministically before enabling the concurrent consumer.
 for(int i=0;i<65;i++){hot=true;lift_vc_invalidate_memory(i*8,4);hot=false;}
 assert(seen[0]&&seen[64]);
 std::atomic<int> done=0;std::thread ts[4];for(int t=0;t<4;t++)ts[t]=std::thread([&,t]{for(int i=0;i<2000;i++){hot=true;lift_vc_invalidate_memory((t*2000+i)*8,4);hot=false;}done++;});
 while(done<4)invoke("submit",[&]{apply_invalidations(c);});for(auto& t:ts)t.join();invoke("final",[&]{apply_invalidations(c,true);});for(bool b:seen)assert(b);assert(!c.faulted);
}
"""
(out/'overflow.cpp').write_text(fixture)
run(['clang++-19','-std=c++20','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(p/'renderer/switch_videocore/include'),out/'overflow.cpp','-o',out/'overflow'],'overflow-build')
run(['timeout','60',out/'overflow'],'overflow-run')
