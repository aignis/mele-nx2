// SPDX-License-Identifier: GPL-2.0-or-later
// Real Vulkan queue/timeline/payload. Generated fragments are exact production
// EOS case, packet decoder, enqueue method and priority worker (see run.py).
#include <vulkan/vulkan.hpp>
#include <atomic>
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <functional>
#include <mutex>
#include <queue>
#include <thread>
#include <vector>
#include <span>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include "t662_eos.h"
#include "common/bit_field.h"
using u8=uint8_t;using u32=uint32_t;using u64=uint64_t;using VAddr=uint64_t;
#define ASSERT(x) assert(x)
#define ASSERT_MSG(x,...) assert(x)
#define UNREACHABLE_MSG(...) std::abort()
#define UNREACHABLE() std::abort()
namespace Common {inline void SetCurrentThreadName(const char*){} template<class T>using UniqueFunction=std::function<T()>;}
namespace T249 {struct CallbackScope{};}
namespace T8 {inline uintptr_t GuestOffset(void*p){return reinterpret_cast<uintptr_t>(p);} namespace Profile {
enum class FinishSite {Eop,Buffer};struct FinishScope{FinishScope(FinishSite){}};
}}
static u32* watched_label;static std::vector<u32> label_history;
namespace Core {struct Memory {static Memory* Instance(){static Memory m;return &m;}bool TryWriteBacking(void*p,const void*v,u32 n){if(p==watched_label&&n==4)label_history.push_back(*static_cast<const u32*>(v));memcpy(p,v,n);return true;}};}
enum class PM4ItOpcode {EventWriteEos,EventWriteEop};
struct PM4Type3Header{u32 raw;};
#include "packet.inc"
inline u64 GetGpuClock64(){return 0;}inline u64 GetGpuPerfCounter(){return 0;}
#include "eop-packet.inc"
#include "t8_diag_switches.h"
static std::atomic<u64> t419_eop_finishes{};
namespace Platform {enum class InterruptId{GfxEop};struct IrqC{static IrqC*Instance(){static IrqC c;return &c;}std::function<void()> hook;void Signal(InterruptId){if(hook)hook();}};}

struct Device {
 VkInstance instance{};VkPhysicalDevice physical{};VkDevice device{};VkQueue queue{};u32 family{};
 VkBuffer buffer{};VkDeviceMemory memory{};u32* data{};VkDeviceSize allocation{};bool coherent{};u32 host_type{};
 Device(){
  VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_3;
  VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ci.pApplicationInfo=&app;assert(vkCreateInstance(&ci,nullptr,&instance)==VK_SUCCESS);
  u32 n=1;assert(vkEnumeratePhysicalDevices(instance,&n,&physical)==VK_SUCCESS);
  u32 qn=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&qn,nullptr);std::vector<VkQueueFamilyProperties> props(qn);vkGetPhysicalDeviceQueueFamilyProperties(physical,&qn,props.data());
  for(u32 i=0;i<qn;i++)if(props[i].queueFlags&VK_QUEUE_GRAPHICS_BIT){family=i;break;}
  float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
  VkPhysicalDeviceVulkan13Features f13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};f13.synchronization2=1;
  VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};f12.timelineSemaphore=1;f12.pNext=&f13;
  VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.pNext=&f12;di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;assert(vkCreateDevice(physical,&di,nullptr,&device)==VK_SUCCESS);vkGetDeviceQueue(device,family,0,&queue);
  VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=4096;bi.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT;assert(vkCreateBuffer(device,&bi,nullptr,&buffer)==VK_SUCCESS);
  VkMemoryRequirements req;vkGetBufferMemoryRequirements(device,buffer,&req);VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(physical,&mp);
  u32 type=UINT32_MAX;
  for(u32 i=0;i<mp.memoryTypeCount;i++)if((req.memoryTypeBits&(1<<i))&&(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)){
   type=i;if(!(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))break;
  }
  assert(type!=UINT32_MAX);host_type=type;coherent=mp.memoryTypes[type].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
  VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ai.allocationSize=allocation=req.size;ai.memoryTypeIndex=type;assert(vkAllocateMemory(device,&ai,nullptr,&memory)==VK_SUCCESS);assert(vkBindBufferMemory(device,buffer,memory,0)==VK_SUCCESS);
  void*p;assert(vkMapMemory(device,memory,0,VK_WHOLE_SIZE,0,&p)==VK_SUCCESS);data=static_cast<u32*>(p);memset(p,0,4096);sync(true);
  VkPhysicalDeviceProperties pp;vkGetPhysicalDeviceProperties(physical,&pp);printf("VULKAN device=%s noncoherent=%u\n",pp.deviceName,!coherent);
 }
 Device* GetAllocator(){return this;}
 void sync(bool flush){VkMappedMemoryRange m{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};m.memory=memory;m.size=VK_WHOLE_SIZE;assert((flush?vkFlushMappedMemoryRanges(device,1,&m):vkInvalidateMappedMemoryRanges(device,1,&m))==VK_SUCCESS);}
 VkSemaphore timeline(){VkSemaphoreTypeCreateInfo ti{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO};ti.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE;VkSemaphoreCreateInfo ci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};ci.pNext=&ti;VkSemaphore s;assert(vkCreateSemaphore(device,&ci,nullptr,&s)==VK_SUCCESS);return s;}
 ~Device(){assert(vkDeviceWaitIdle(device)==VK_SUCCESS);vkUnmapMemory(device,memory);vkDestroyBuffer(device,buffer,nullptr);vkFreeMemory(device,memory,nullptr);vkDestroyDevice(device,nullptr);vkDestroyInstance(instance,nullptr);}
};
struct Master {
 Device& d;VkSemaphore sem;u64 cpu=1;
 explicit Master(Device& dev):d(dev),sem(d.timeline()){}
 u64 CurrentTick()const{return cpu;}
 vk::Result Wait(u64 tick,u64 timeout){VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO};wi.semaphoreCount=1;wi.pSemaphores=&sem;wi.pValues=&tick;return vk::Result(vkWaitSemaphores(d.device,&wi,timeout));}
};
struct Scheduler {
 Device& d;Master master_semaphore;VkSemaphore gate;VkCommandPool pool;VkCommandBuffer cmd{};
 struct PendingOp{Common::UniqueFunction<void> callback;u64 gpu_tick;};
 std::queue<PendingOp> priority_pending_ops;std::mutex priority_pending_ops_mutex;std::condition_variable_any priority_pending_ops_cv;std::jthread worker;
 std::vector<VkCommandBuffer> buffers;bool hold_next=false,inject_submit_failure=false;unsigned finishes=0;
 explicit Scheduler(Device& dev):d(dev),master_semaphore(dev),gate(d.timeline()){
  VkCommandPoolCreateInfo ci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};ci.queueFamilyIndex=d.family;assert(vkCreateCommandPool(d.device,&ci,nullptr,&pool)==VK_SUCCESS);allocate();worker=std::jthread([this](std::stop_token s){PriorityPendingOpsThread(s);});
 }
 void allocate(){VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ai.commandPool=pool;ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ai.commandBufferCount=1;assert(vkAllocateCommandBuffers(d.device,&ai,&cmd)==VK_SUCCESS);buffers.push_back(cmd);VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};assert(vkBeginCommandBuffer(cmd,&bi)==VK_SUCCESS);}
 u64 CurrentTick()const{return master_semaphore.CurrentTick();}
#include "enqueue.inc"
 void PriorityPendingOpsThread(std::stop_token);
 void EndRendering(){}
 vk::CommandBuffer CommandBuffer(){return vk::CommandBuffer(cmd);}
 void fill(u32 offset,u32 value){vkCmdFillBuffer(cmd,d.buffer,offset,4,value);}
 void Flush(){
  assert(vkEndCommandBuffer(cmd)==VK_SUCCESS);u64 tick=master_semaphore.cpu++;
  u64 gateval=1;VkTimelineSemaphoreSubmitInfo ti{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};ti.signalSemaphoreValueCount=1;ti.pSignalSemaphoreValues=&tick;ti.waitSemaphoreValueCount=hold_next?1:0;ti.pWaitSemaphoreValues=&gateval;
  VkPipelineStageFlags stage=VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.pNext=&ti;si.commandBufferCount=1;si.pCommandBuffers=&cmd;si.signalSemaphoreCount=1;si.pSignalSemaphores=&master_semaphore.sem;si.waitSemaphoreCount=hold_next?1:0;si.pWaitSemaphores=&gate;si.pWaitDstStageMask=&stage;
  vk::Result submit_result=inject_submit_failure?vk::Result::eErrorOutOfHostMemory:vk::Result(vkQueueSubmit(d.queue,1,&si,VK_NULL_HANDLE));
#include "submit_check.inc"
  hold_next=false;allocate();
 }
 void Finish(){++finishes;const u64 tick=CurrentTick();Flush();assert(master_semaphore.Wait(tick,5'000'000'000)==vk::Result::eSuccess);}
 void release(){u64 current=0;assert(vkGetSemaphoreCounterValue(d.device,gate,&current)==VK_SUCCESS);if(current>=1)return;u64 value=1;VkSemaphoreSignalInfo si{VK_STRUCTURE_TYPE_SEMAPHORE_SIGNAL_INFO};si.semaphore=gate;si.value=value;assert(vkSignalSemaphore(d.device,&si)==VK_SUCCESS);}
 void stop(){if(!worker.joinable())return;worker.request_stop();priority_pending_ops_cv.notify_all();worker.join();}
 ~Scheduler(){stop();release();assert(vkQueueWaitIdle(d.queue)==VK_SUCCESS);vkDestroyCommandPool(d.device,pool,nullptr);vkDestroySemaphore(d.device,gate,nullptr);vkDestroySemaphore(d.device,master_semaphore.sem,nullptr);}
};
#include "worker.inc"
namespace VideoCore {
enum class MemoryUsage{Download};
struct Buffer {
 Device& d;VkBuffer handle{};struct{VkDeviceMemory allocation{};}buffer;
 std::span<u8> mapped_data;
 Buffer(Device& instance,Scheduler&,MemoryUsage,u64,vk::BufferUsageFlagBits,size_t size):d(instance){
  VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=size;bi.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;assert(vkCreateBuffer(d.device,&bi,nullptr,&handle)==VK_SUCCESS);
  VkMemoryRequirements req;vkGetBufferMemoryRequirements(d.device,handle,&req);assert(req.memoryTypeBits&(1<<d.host_type));
  VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ai.allocationSize=req.size;ai.memoryTypeIndex=d.host_type;assert(vkAllocateMemory(d.device,&ai,nullptr,&buffer.allocation)==VK_SUCCESS);assert(vkBindBufferMemory(d.device,handle,buffer.allocation,0)==VK_SUCCESS);
  void*p;assert(vkMapMemory(d.device,buffer.allocation,0,VK_WHOLE_SIZE,0,&p)==VK_SUCCESS);mapped_data={static_cast<u8*>(p),size};
 }
 vk::Buffer Handle()const{return vk::Buffer(handle);}
 ~Buffer(){vkUnmapMemory(d.device,buffer.allocation);vkDestroyBuffer(d.device,handle,nullptr);vkFreeMemory(d.device,buffer.allocation,nullptr);}
};
}
static VkResult vmaInvalidateAllocation(Device*d,VkDeviceMemory m,u64 offset,u64 size){VkMappedMemoryRange r{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};r.memory=m;r.offset=offset;r.size=size;return vkInvalidateMappedMemoryRanges(d->device,1,&r);}
struct GdsBuffer{Device&d;size_t SizeBytes()const{return 4096;}vk::Buffer Handle()const{return vk::Buffer(d.buffer);}};
struct BufferCache{GdsBuffer gds;GdsBuffer*GetGdsBuffer(){return &gds;}};
struct Rasterizer {
 Scheduler&scheduler;Device&instance;BufferCache buffer_cache;unsigned invalidations=0,downloads=0;
 explicit Rasterizer(Scheduler&v):scheduler(v),instance(v.d),buffer_cache{{v.d}}{}
 Scheduler& GetScheduler(){return scheduler;}void ProcessDownloadImages(){++downloads;}
 void Flush(){scheduler.Flush();}void Finish(){scheduler.Finish();}
 void InvalidateMemory(VAddr,u32){++invalidations;}
 u32 ReadDataFromGds(u32 offset);
};
#include "gds.inc"
struct Processor {
 Rasterizer*rasterizer;std::mutex mutex;std::vector<std::function<void()>> commands;
 template<bool>void SendCommand(std::function<void()>f){std::lock_guard l(mutex);commands.push_back(std::move(f));}
 void process(PM4CmdEventWriteEos packet){auto*header=&packet;switch(PM4ItOpcode::EventWriteEos){
#include "case.inc"
 default:abort();}}
 void process_eop(PM4CmdEventWriteEop packet){auto*header=&packet;switch(PM4ItOpcode::EventWriteEop){
#include "eop-case.inc"
 default:abort();}}
 void invalidate(){std::lock_guard l(mutex);for(auto&f:commands)f();commands.clear();}
};
static PM4CmdEventWriteEos packet(u32*label,u32 value,unsigned type=47,bool gds=false){PM4CmdEventWriteEos p{};p.event_control=(6<<8)|type;p.address_lo=u32(uintptr_t(label));p.cmd_info=u32(uintptr_t(label)>>32)|(u32(gds?1:2)<<29);p.data=gds?(1<<16)|value:value;return p;}
static PM4CmdEventWriteEop eop_packet(u32*label,u32 value){PM4CmdEventWriteEop p{};p.event_control=5<<8;p.address_lo=u32(uintptr_t(label));p.data_control=u32(uintptr_t(label)>>32)|(1u<<29)|(2u<<24);p.data_lo=value;return p;}
static void until(std::function<bool()>p){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(5);while(!p()){assert(std::chrono::steady_clock::now()<end);std::this_thread::sleep_for(std::chrono::milliseconds(1));}}
int main(){
 setvbuf(stdout,nullptr,_IONBF,0);
 // Injection at the real submit boundary: same production success assertion.
 // Isolate its fatal exit; it is not a physical GPU DeviceLost reproduction.
 pid_t child=fork();assert(child>=0);if(!child){Device d;Scheduler s(d);T662::mode=T662::Deferred;s.inject_submit_failure=true;T662::Post(s,[&]{s.Flush();},[]{_exit(88);});_exit(89);}
 int status;assert(waitpid(child,&status,0)==child);assert(WIFSIGNALED(status)&&WTERMSIG(status)==SIGABRT);puts("SUBMIT_ERROR no callback PASS");
 Device d;
 {
  Scheduler s(d);Rasterizer r(s);Processor p{&r};u32 label=7;watched_label=&label;
  T662::mode=T662::Immediate;s.hold_next=true;s.fill(0,0x1234);p.process(packet(&label,8));assert(label==8);assert(s.CurrentTick()==1);puts("IMMEDIATE control PASS");
  // First deferred batch is retained at the gate. The control did not flush it.
  T662::mode=T662::Deferred;p.process(packet(&label,9));assert(T662::last_tick==1&&s.CurrentTick()==2);
  std::this_thread::sleep_for(std::chrono::milliseconds(30));assert(label==8&&T662::pending==1);puts("RETAINED label intact PASS");
  // EOP callback on the SAME FIFO/timeline, then a later EOS to the same label.
  std::atomic<bool> irq{false};Platform::IrqC::Instance()->hook=[&]{assert(label==10);d.sync(false);assert(d.data[0]==0x1234);irq=true;};
  p.process_eop(eop_packet(&label,10));p.process(packet(&label,11,48));
  std::this_thread::sleep_for(std::chrono::milliseconds(30));assert(label==8);
  s.release();until([]{return T662::pending==0;});assert(label==11&&irq);assert((label_history==std::vector<u32>{8,9,10,11}));p.invalidate();assert(r.invalidations==4);Platform::IrqC::Instance()->hook={};puts("PAYLOAD_VISIBLE EOS/EOP/EOS order PASS");
  // Deferred -> Immediate drains pending writes before the control can publish.
  p.process(packet(&label,12));T662::mode=T662::Immediate;p.process(packet(&label,13));assert(label==13&&T662::pending==0);puts("HOT_SWITCH no regression PASS");
  T662::mode=T662::Finish;p.process(packet(&label,14));assert(label==14&&s.finishes>0);puts("FINISH PASS");
  T662::mode=T662::Deferred;s.fill(4,0xabcdef);p.process(packet(&label,4,47,true));assert(label==0xabcdef&&T662::gds_sync==1);puts("GDS_STORE prior payload PASS");
  Processor null{nullptr};null.process(packet(&label,15));assert(label==15);null.process(packet(&label,0,48,true));assert(label==15&&T662::null_gds==1);puts("NULL_RASTERIZER PASS");watched_label=nullptr;
 }
 {
  Scheduler s(d);Rasterizer r(s);Processor p{&r};u32 label=21;T662::mode=T662::Deferred;s.hold_next=true;p.process(packet(&label,22));
  auto start=std::chrono::steady_clock::now();s.stop();assert(std::chrono::steady_clock::now()-start<std::chrono::milliseconds(250));assert(label==21);s.release();std::this_thread::sleep_for(std::chrono::milliseconds(20));assert(label==21);puts("STOP retained tick no callback PASS");
 }
 assert(T662::cs_done>0&&T662::ps_done>0&&T662::gds==2);puts("T662 VULKAN PASS");
}
