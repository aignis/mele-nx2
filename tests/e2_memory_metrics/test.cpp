#include "lift_gc_submit.h"
/* Real VMA metadata/pooling over a fake Vulkan allocation driver; no GPU reservation. */
#define VMA_IMPLEMENTATION
#define VMA_STATIC_VULKAN_FUNCTIONS 0
#define VMA_DYNAMIC_VULKAN_FUNCTIONS 0
#define VMA_VULKAN_VERSION 1000000
#include <vk_mem_alloc.h>
#include <atomic>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <vector>
#include <string>
#include <thread>
#include <unistd.h>
#include "t8_memory_metrics.h"
#include "lift_vma_json.h"
extern "C" {
#include "lift_session.h"
#include "lift_2c0.h"
#include "lift_vc_profile.h"
void lift_profile_integration_register(void);
}
static std::map<VkDeviceMemory,VkDeviceSize> memories;
static uint64_t next_handle=1;
static VkPhysicalDeviceMemoryProperties memory_properties;
static VkPhysicalDeviceProperties properties;
static VKAPI_ATTR void VKAPI_CALL props(VkPhysicalDevice,VkPhysicalDeviceProperties *out){*out=properties;}
static VKAPI_ATTR void VKAPI_CALL memprops(VkPhysicalDevice,VkPhysicalDeviceMemoryProperties *out){*out=memory_properties;}
static VKAPI_ATTR VkResult VKAPI_CALL allocmem(VkDevice,const VkMemoryAllocateInfo *i,const VkAllocationCallbacks*,VkDeviceMemory *out){*out=(VkDeviceMemory)(uintptr_t)next_handle++;memories[*out]=i->allocationSize;return VK_SUCCESS;}
static VKAPI_ATTR void VKAPI_CALL freemem(VkDevice,VkDeviceMemory m,const VkAllocationCallbacks*){assert(memories.erase(m)==1);}
static VKAPI_ATTR VkResult VKAPI_CALL mapmem(VkDevice,VkDeviceMemory,VkDeviceSize,VkDeviceSize,VkMemoryMapFlags,void **){return VK_ERROR_MEMORY_MAP_FAILED;}
static VKAPI_ATTR void VKAPI_CALL unmapmem(VkDevice,VkDeviceMemory){}
static VKAPI_ATTR VkResult VKAPI_CALL mapped(VkDevice,uint32_t,const VkMappedMemoryRange*){return VK_SUCCESS;}
static VKAPI_ATTR VkResult VKAPI_CALL bindbuf(VkDevice,VkBuffer,VkDeviceMemory,VkDeviceSize){return VK_SUCCESS;}
static VKAPI_ATTR VkResult VKAPI_CALL bindimg(VkDevice,VkImage,VkDeviceMemory,VkDeviceSize){return VK_SUCCESS;}
static VKAPI_ATTR void VKAPI_CALL reqbuf(VkDevice,VkBuffer,VkMemoryRequirements*){assert(false);}
static VKAPI_ATTR void VKAPI_CALL reqimg(VkDevice,VkImage,VkMemoryRequirements*){assert(false);}
static VKAPI_ATTR VkResult VKAPI_CALL createbuf(VkDevice,const VkBufferCreateInfo*,const VkAllocationCallbacks*,VkBuffer*){assert(false);return VK_ERROR_UNKNOWN;}
static VKAPI_ATTR VkResult VKAPI_CALL createimg(VkDevice,const VkImageCreateInfo*,const VkAllocationCallbacks*,VkImage*){assert(false);return VK_ERROR_UNKNOWN;}
static VKAPI_ATTR void VKAPI_CALL destroybuf(VkDevice,VkBuffer,const VkAllocationCallbacks*){}
static VKAPI_ATTR void VKAPI_CALL destroyimg(VkDevice,VkImage,const VkAllocationCallbacks*){}
static VKAPI_ATTR void VKAPI_CALL copybuf(VkCommandBuffer,VkBuffer,VkBuffer,uint32_t,const VkBufferCopy*){}
extern "C" int lift_vc_memory_snapshot(LiftVcMemorySample *s){return T8::MemoryMetrics::snapshots.Read(*s);}
extern "C" int lift_vc_telemetry_snapshot(LiftVcProfile *p,LiftVcProfileError *e,LiftVcShutdownStatus *s){*p={};p->frames=10;*e={};*s={};return 1;}
extern "C" void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile *p){*p={};}
extern "C" int lift_2c0_try_snapshot(Lift2c0Snapshot *p){*p={};return 1;}
extern "C" void lift_2c0_set_fatal_sink(Lift2c0FatalSink,void*){}
extern "C" void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink,void*){}
static void expect(bool value,const char *message){if(!value){std::fprintf(stderr,"FAIL %s\n",message);std::abort();}}
int main(){
 properties.apiVersion=VK_API_VERSION_1_0;properties.limits.bufferImageGranularity=1;properties.limits.nonCoherentAtomSize=1;properties.limits.maxMemoryAllocationCount=64;
 memory_properties.memoryHeapCount=2;memory_properties.memoryHeaps[0]={64*1024*1024,VK_MEMORY_HEAP_DEVICE_LOCAL_BIT};memory_properties.memoryHeaps[1]={32*1024*1024,0};memory_properties.memoryTypeCount=2;memory_properties.memoryTypes[0]={VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,0};memory_properties.memoryTypes[1]={VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,1};
 VmaVulkanFunctions f{};f.vkGetPhysicalDeviceProperties=props;f.vkGetPhysicalDeviceMemoryProperties=memprops;f.vkAllocateMemory=allocmem;f.vkFreeMemory=freemem;f.vkMapMemory=mapmem;f.vkUnmapMemory=unmapmem;f.vkFlushMappedMemoryRanges=mapped;f.vkInvalidateMappedMemoryRanges=mapped;f.vkBindBufferMemory=bindbuf;f.vkBindImageMemory=bindimg;f.vkGetBufferMemoryRequirements=reqbuf;f.vkGetImageMemoryRequirements=reqimg;f.vkCreateBuffer=createbuf;f.vkDestroyBuffer=destroybuf;f.vkCreateImage=createimg;f.vkDestroyImage=destroyimg;f.vkCmdCopyBuffer=copybuf;
 VmaAllocatorCreateInfo ci{};ci.physicalDevice=(VkPhysicalDevice)(uintptr_t)1;ci.device=(VkDevice)(uintptr_t)2;ci.instance=(VkInstance)(uintptr_t)3;ci.pVulkanFunctions=&f;ci.preferredLargeHeapBlockSize=1024*1024;
 VmaAllocator a{};assert(vmaCreateAllocator(&ci,&a)==VK_SUCCESS);
 auto allocate=[&](uint32_t bits,VmaAllocationCreateFlags flags){VkMemoryRequirements req{4096,256,bits};VmaAllocationCreateInfo info{};info.flags=flags;VmaAllocation out{};assert(vmaAllocateMemory(a,&req,&info,&out,nullptr)==VK_SUCCESS);return out;};
 std::vector<VmaAllocation> allocations;
 for(int i=0;i<8;i++)allocations.push_back(allocate(1,0));
 auto initial=T8::MemoryMetrics::Collect(a,1,0);assert(initial.vma_allocation_count==8);assert(initial.vk_device_memory_count_vma_owned==memories.size());assert(initial.vk_device_memory_count_vma_owned<initial.vma_allocation_count);
 allocations.push_back(allocate(1,VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT));allocations.push_back(allocate(2,VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT));
 auto sample=T8::MemoryMetrics::Collect(a,2,16);assert(sample.vk_device_memory_count_vma_owned==memories.size());assert(sample.vma_allocation_count==10&&sample.max_memory_allocation_count==64&&sample.heap_count==2);assert(sample.heaps[1].vk_device_memory_count==1&&sample.heaps[1].vma_allocation_count==1);assert(sample.heaps[0].largest_unused_range_bytes>0&&sample.heaps[0].unused_range_count>0);assert(sample.heaps[0].size_bytes==64*1024*1024);
 T8::MemoryMetrics::Sampler sampler;T8::MemoryMetrics::snapshots.Reset();sampler.Sample(a,0,true);LiftVcMemorySample current{};assert(lift_vc_memory_snapshot(&current)==1&&current.sample_id==1);sampler.Sample(a,15);assert(lift_vc_memory_snapshot(&current)==1&&current.sample_id==1);sampler.Sample(a,16);assert(lift_vc_memory_snapshot(&current)==1&&current.sample_id==2&&current.gpu_submit_id==16);
 // Coherent bounded publication while a producer and reader contend.
 T8::MemoryMetrics::Store store;std::atomic<bool> done{false};std::atomic<unsigned> reads{0};
 std::thread producer([&]{for(uint64_t i=1;i<=50000;i++){LiftVcMemorySample x{};x.sample_id=i;x.gpu_submit_id=i*16;x.heap_count=2;x.heaps[0].block_bytes=i;x.heaps[1].block_bytes=i;if(i==1){while(!store.Publish(x))std::this_thread::yield();while(!reads.load())std::this_thread::yield();}else store.Publish(x);}done=true;});
 while(!done.load()){LiftVcMemorySample x{};if(store.Read(x)==1){reads++;assert(x.gpu_submit_id==x.sample_id*16&&x.heaps[0].block_bytes==x.sample_id&&x.heaps[1].block_bytes==x.sample_id);}}
 producer.join();assert(reads.load()>0);
 // Exact session writer/formatter path after startup; each record is synced by the real session API.
 char dir[]="/tmp/memory-series-XXXXXX";assert(mkdtemp(dir));std::string partial=std::string(dir)+"/session.partial",telemetry=std::string(dir)+"/t8-telemetry.log";
 assert(lift_session_start(partial.c_str(),"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(telemetry.c_str()));lift_profile_integration_register();uint64_t series_start=T8::Profile::Now();assert(lift_profile_sample(5000,0));
 sampler.Sample(a,32);assert(lift_profile_sample(10000,0));sampler.Sample(a,48);assert(lift_profile_sample(15000,0));sampler.Sample(a,48,true);assert(lift_profile_sample(16000,1));lift_session_end();uint64_t series_elapsed=T8::Profile::Now()-series_start;
 FILE *log=fopen(telemetry.c_str(),"r");assert(log);fseek(log,0,SEEK_END);long n=ftell(log);rewind(log);std::string text((size_t)n,'\0');assert(fread(text.data(),1,(size_t)n,log)==(size_t)n);fclose(log);
 expect(text.find("build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002 tick=10000")!=std::string::npos,"post-start identity");expect(text.find("MEMORY valid=1 sample=3 gpu_submit=32")!=std::string::npos,"second submitted record");expect(text.find("sample=4 gpu_submit=48")!=std::string::npos,"third submitted record");expect(text.find("selection_available=0")!=std::string::npos,"E3 counters unavailable explicit");expect(text.find("max_vk_allocations=64")!=std::string::npos,"limit");
 auto start=T8::Profile::Now();uint64_t sum=0,peak=0;for(int i=0;i<10000;i++){auto value=T8::MemoryMetrics::Collect(a,(uint64_t)i+10,64);sum+=value.collection_ns;peak=std::max(peak,value.collection_ns);}auto elapsed=T8::Profile::Now()-start;
 std::printf("HOST_SERIES_BENCH records=4 wall_ns=%llu includes_collection_format_write_fsync_close=1 tmp_filesystem_not_sd=1 store_reads=%u\n",(unsigned long long)series_elapsed,reads.load());
 std::printf("MEMORY_METRICS_REAL_VMA_FAKE_VULKAN_PASS vk_memory=%zu vma_objects=10 heaps=2\n",memories.size());std::printf("COLLECTION_BENCH samples=10000 total_wall_ns=%llu measured_collect_ns=%llu max_collect_ns=%llu allocator=fake-vulkan-real-vma not_gpu=1\n",(unsigned long long)elapsed,(unsigned long long)sum,(unsigned long long)peak);
 remove(telemetry.c_str());remove(partial.c_str());rmdir(dir);for(auto allocation:allocations)vmaFreeMemory(a,allocation);auto freed=T8::MemoryMetrics::Collect(a,10001,64);assert(!freed.vma_allocation_count&&freed.vk_device_memory_count_vma_owned==memories.size());vmaDestroyAllocator(a);assert(memories.empty());
}

extern "C" void lift_vma_json_snapshot(LiftVmaJsonStatus *out){*out={};}

extern "C" int lift_vc_gc_submit_snapshot(LiftGcSubmitSample *out){(void)out;return 0;}
