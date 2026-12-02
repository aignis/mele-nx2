#!/usr/bin/env python3
"""No guest/seeds. Extract real emitted overlap/range code; abort a subprocess
using the production session writer and diagnostic implementation. Fake Vulkan
allocation explicitly returns OOM; no actual device/driver is claimed.
"""
import argparse,json,re,resource,signal,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[3];diag=r/'renderer/switch_videocore/diagnostics'
s=(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp').read_text()
resolve=re.search(r'BufferCache::OverlapResult BufferCache::ResolveOverlaps.*?\n}',s,re.S)[0]
create=s[s.index('BufferId BufferCache::CreateBuffer('):];create=create[:create.index('    const BufferId new_buffer_id =')]+ '    return 0;\n}\n'
harness=r"""
#include <algorithm>
#include <vector>
#include <map>
#include <cassert>
#include <cstdlib>
#include <cstdint>
#include "t196_buffer_diag.h"
#include "lift_session.h"
using u64=uint64_t; using u32=uint32_t; using VAddr=u64; using BufferId=int;
namespace boost::container { template<class T,int N> using small_vector=std::vector<T>; }
constexpr u64 CACHING_PAGESIZE=16384, DEVICE_PAGESIZE=4096; constexpr int CACHING_PAGEBITS=14;
namespace Common {
u64 AlignUp(u64 a,u64 n) { return (a+n-1)/n*n; }
u64 AlignDown(u64 a,u64 n) { return a/n*n; }
u64 DivCeil(u64 a,u64 n) { return (a+n-1)/n; }
}
struct MemoryTracker { static constexpr int MAX_CPU_PAGE_BITS=48; };
struct Buffer { u64 addr,bytes; int score; bool is_picked=false;
 u64 CpuAddr() const{return addr;} u64 SizeBytes() const{return bytes;} int StreamScore()const{return score;}};
struct Scheduler {u64 CurrentTick()const{return 9;} u64 KnownGpuTick()const{return 7;} Scheduler* GetMasterSemaphore(){return this;}};
struct BufferCache {
 struct OverlapResult {std::vector<int> ids; u64 begin,end;bool has_stream_leap;};
 struct Page {int buffer_id=0;}; std::map<u64,Page> page_table;std::map<int,Buffer> slot_buffers; Scheduler scheduler;
 OverlapResult ResolveOverlaps(VAddr,u32); int CreateBuffer(VAddr,u32);
 void add(int id,u64 begin,u64 bytes,int score) {slot_buffers.emplace(id,Buffer{begin,bytes,score});for(u64 p=begin/16384;p<(begin+bytes)/16384;++p)page_table[p].buffer_id=id;}
};
"""+resolve+'\n'+create+r"""
extern "C" uint32_t svcGetInfo(uint64_t* out,uint32_t id,uint32_t handle,uint64_t sub) {
 assert(handle==0xffff8001u && sub==0); *out=id==6 ? 8589934592ULL : 7516192768ULL; return 0;
}
VKAPI_ATTR VkResult VKAPI_CALL fail_allocate(VkDevice,const VkMemoryAllocateInfo*,const VkAllocationCallbacks*,VkDeviceMemory*) {return VK_ERROR_OUT_OF_DEVICE_MEMORY;}
int main(int argc,char**argv) {
 assert(lift_session_reserve(argv[1],"141739c485f29545261988d3dfaafb9c",1,2));
 t196_init();
 BufferCache cache; cache.add(1,16384,32768,0);cache.CreateBuffer(32768,32768);
 t196_lifetime("create",2,16384,49152,9,7,0);
 t196_lifetime("retire",1,16384,32768,9,7,9);
 t196_lifetime("destroy",1,16384,32768,10,9,9);
 BufferCache leap;leap.add(3,8388608,32768,17);leap.CreateBuffer(8404992,32768);
 auto fn=t196_wrap_allocate(fail_allocate);
 t196_vma_begin(51773440);
 if(argc>2) {VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,nullptr,51773440,0};VkDeviceMemory mem{};assert(fn({},&info,nullptr,&mem)==VK_ERROR_OUT_OF_DEVICE_MEMORY);}
 t196_vma_end(VK_ERROR_OUT_OF_DEVICE_MEMORY);
 abort();
}
"""
(a.output/'driver.cpp').write_text(harness)
source=r/'runtime/switch/source';vulkan=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include')
def run(args):subprocess.run([str(x) for x in args],check=True)
run(['cc','-std=c11','-O2','-I'+str(source),'-c',source/'lift_session.c','-o',a.output/'session.o'])
run(['c++','-std=c++20','-O2','-D__SWITCH__','-Wall','-Wextra','-I'+str(source),'-I'+str(diag),'-I'+str(vulkan),'-I'+str(vulkan.parents[1]/'vma/include'),a.output/'driver.cpp',diag/'t196_buffer_diag.cpp',a.output/'session.o','-o',a.output/'driver'])
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
results=[]
for mode in ['no-driver-call','driver-oom']:
 directory=a.output/mode;directory.mkdir()
 proc=subprocess.run([str(a.output/'driver'),str(directory),*(['driver'] if mode=='driver-oom' else [])]);assert proc.returncode==-signal.SIGABRT,proc.returncode
 log=next(directory.rglob('t8-buffer.log'));rows=[dict(re.findall(r'(\w+)=([^ ]+)',line)) for line in log.read_text().splitlines()]
 ranges=[x for x in rows if x['event']=='range'];assert len(ranges)==2
 assert [int(ranges[0][x]) for x in ['original','wanted','aligned_begin','aligned_end','union_begin','union_end','final_begin','final_end','expand_left','expand_right']]==[32768,32768,32768,65536,16384,65536,16384,65536,0,0]
 assert ranges[1]['stream_leap']=='1' and int(ranges[1]['expand_left'])==2097152
 for event,values in [('create',(49152,0,0)),('retire',(16384,32768,0)),('destroy',(16384,0,32768))]:
  row=next(x for x in rows if x['event']==event);assert tuple(int(row[k]) for k in ['active_bytes','pending_bytes','destroyed_bytes'])==values
 row=rows[-1];assert row['event']=='vma_failure' and row['result']=='-2' and row['vk_calls']==str(int(mode=='driver-oom')) and row['driver_intercept_available']=='1'
 assert row['size']=='51773440' and row['process_available_valid']=='1' and row['process_available']=='1073741824'
 if mode=='driver-oom':
  driver=next(x for x in rows if x['event']=='vkAllocateMemory');assert driver['result']=='-2' and driver['size']=='51773440' and driver['memory_type']=='0'
 assert 'RUN_END' not in next(directory.rglob('session.partial')).read_text()
 results.append({'mode':mode,'abort':True,'persisted':str(log),'records':len(rows)})
(a.output/'results.json').write_text(json.dumps(results,indent=2));print('PASS actual ResolveOverlaps normal+stream leap, lifetime byte counters, driver OOM/no-call, session identity, abort persistence',flush=True)
