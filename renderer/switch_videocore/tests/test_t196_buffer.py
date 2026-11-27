#!/usr/bin/env python3
"""No guest/seeds. Extract real emitted overlap/range code; abort a subprocess
using the production session writer and diagnostic implementation. Fake Vulkan
allocation explicitly returns OOM; no actual device/driver is claimed.
"""
import argparse,json,re,resource,signal,subprocess,os
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[3];diag=r/'renderer/switch_videocore/diagnostics'
s=(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp').read_text()
resolve=re.search(r'BufferCache::OverlapResult BufferCache::ResolveOverlaps.*?\n}',s,re.S)[0]
create=s[s.index('BufferId BufferCache::CreateBuffer('):];create=create[:create.index('    const BufferId new_buffer_id =')]+ '    return 0;\n}\n'
# T209 added PolicyScope(instance.GetAllocator(), critical_gc_memory, incoming)
# and RequiredUnion; T31 added CheckVA and the Switch VA page-count constant.
# Use their actual headers and a real host VMA allocator, never replacement policies.
buffer=(a.overlay/'src/video_core/buffer_cache/buffer.cpp').read_text()
begin=re.search(r'(?m)^\s*(t196_vma_begin\([^\n]*\);)',buffer)
end=re.search(r'(?m)^\s*(t196_vma_end\([^\n]*\);)',buffer)
assert begin and end, 'T196_VMA_CALL_MISSING'
harness=r"""
#include <algorithm>
#include <vector>
#include <map>
#include <cassert>
#include <cstdlib>
#include <cstdint>
#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include "t209_growth.h"
#include "t31_metrics.h"
#include "t196_buffer_diag.h"
#include "lift_session.h"
using u64=uint64_t; using u32=uint32_t; using VAddr=u64; using BufferId=int;
namespace boost::container { template<class T,int N> using small_vector=std::vector<T>; }
constexpr u64 CACHING_NUMPAGES=1ull<<(36-14);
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
struct Device {
 VkInstance inst{};VkPhysicalDevice physical{};VkDevice device{};VmaAllocator allocator{};
 VmaAllocator GetAllocator() const { return allocator; }
 void Initialize() {
  VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_1;
  VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ci.pApplicationInfo=&app;
  assert(vkCreateInstance(&ci,nullptr,&inst)==VK_SUCCESS);
  uint32_t count=0;assert(vkEnumeratePhysicalDevices(inst,&count,nullptr)==VK_SUCCESS && count);
  std::vector<VkPhysicalDevice> devices(count);assert(vkEnumeratePhysicalDevices(inst,&count,devices.data())==VK_SUCCESS);physical=devices[0];
  uint32_t queues=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&queues,nullptr);
  std::vector<VkQueueFamilyProperties> props(queues);vkGetPhysicalDeviceQueueFamilyProperties(physical,&queues,props.data());
  uint32_t family=0;while(family<queues && !props[family].queueCount)++family;assert(family<queues);
  float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
  VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;
  assert(vkCreateDevice(physical,&di,nullptr,&device)==VK_SUCCESS);
  VmaAllocatorCreateInfo ai{};ai.instance=inst;ai.physicalDevice=physical;ai.device=device;ai.vulkanApiVersion=VK_API_VERSION_1_1;
  assert(vmaCreateAllocator(&ai,&allocator)==VK_SUCCESS);
 }
} instance;
struct BufferCache {
 static constexpr u64 critical_gc_memory=UINT64_MAX;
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
 instance.Initialize();
 t196_init();
 BufferCache cache; cache.add(1,16384,32768,0);cache.CreateBuffer(32768,32768);
 t196_lifetime("create",2,16384,49152,9,7,0);
 t196_lifetime("retire",1,16384,32768,9,7,9);
 t196_lifetime("destroy",1,16384,32768,10,9,9);
 BufferCache leap;leap.add(3,8388608,32768,17);leap.CreateBuffer(8404992,32768);
 auto fn=t196_wrap_allocate(fail_allocate);
 assert(T31::va_peak.load()==8437760);
 assert(T209::policy.allow);
 const VkBufferCreateInfo buffer_ci_unsafe{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=51773440};
 const VkResult r=VK_ERROR_OUT_OF_DEVICE_MEMORY;const VkResult result=r;
 /*T196_BEGIN*/
 if(argc>2) {VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,nullptr,51773440,0};VkDeviceMemory mem{};assert(fn({},&info,nullptr,&mem)==VK_ERROR_OUT_OF_DEVICE_MEMORY);}
 /*T196_END*/
 abort();
}
"""
harness=harness.replace('/*T196_BEGIN*/',begin[1]).replace('/*T196_END*/',end[1])
(a.output/'driver.cpp').write_text(harness)
source=r/'runtime/switch/source';vulkan=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include')
command_count=0
def run(args):
 global command_count
 command_count+=1
 with (a.output/('command-%d.log'%command_count)).open('w') as log:
  subprocess.run([str(x) for x in args],check=True,stdout=log,stderr=subprocess.STDOUT)
run(['cc','-std=c11','-O2','-I'+str(source),'-c',source/'lift_session.c','-o',a.output/'session.o'])
run(['c++','-std=c++20','-O2','-D__SWITCH__','-Wall','-Wextra','-I'+str(source),'-I'+str(diag),'-I'+str(vulkan),'-I'+str(a.overlay),'-I'+str(vulkan.parents[1]/'vma/include'),a.output/'driver.cpp',diag/'t196_buffer_diag.cpp',a.output/'session.o','-lvulkan','-o',a.output/'driver'])
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
native_icds=list(Path('/usr/share/vulkan/icd.d').glob('*lvp*.json'));assert len(native_icds)==1,native_icds
env={**os.environ,'VK_DRIVER_FILES':str(native_icds[0]),'VK_ICD_FILENAMES':str(native_icds[0])}
def validate_records(directory,mode):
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
 return log,rows
results=[]
for mode in ['no-driver-call','driver-oom']:
 directory=a.output/mode;directory.mkdir()
 proc=subprocess.run([str(a.output/'driver'),str(directory),*(['driver'] if mode=='driver-oom' else [])],env=env);assert proc.returncode==-signal.SIGABRT,proc.returncode
 log,rows=validate_records(directory,mode)
 results.append({'mode':mode,'abort':True,'persisted':str(log),'records':len(rows)})
negative=[]
for missing,statement in [('begin',begin[1]),('end',end[1])]:
 mutated=a.output/('missing-'+missing+'.cpp');mutated.write_text(harness.replace(statement,'',1))
 executable=a.output/('missing-'+missing)
 run(['c++','-std=c++20','-O2','-D__SWITCH__','-I'+str(source),'-I'+str(diag),'-I'+str(vulkan),'-I'+str(a.overlay),'-I'+str(vulkan.parents[1]/'vma/include'),mutated,diag/'t196_buffer_diag.cpp',a.output/'session.o','-lvulkan','-o',executable])
 directory=a.output/('negative-'+missing);directory.mkdir()
 proc=subprocess.run([str(executable),str(directory),'driver'],env=env);assert proc.returncode==-signal.SIGABRT
 try:validate_records(directory,'driver-oom')
 except (AssertionError,StopIteration):negative.append({'removed':missing,'detected':True})
 else:raise AssertionError('Missing T196 call escaped the oracle: '+missing)
(a.output/'negative-results.json').write_text(json.dumps(negative,indent=2))
(a.output/'results.json').write_text(json.dumps(results,indent=2));print('PASS actual ResolveOverlaps normal+stream leap, lifetime byte counters, driver OOM/no-call, session identity, abort persistence',flush=True)
