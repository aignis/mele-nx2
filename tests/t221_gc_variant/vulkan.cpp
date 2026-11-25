// SPDX-License-Identifier: GPL-3.0-or-later
// Diagnostic fixture only: Vulkan objects are real; cache/GC/budget are modeled.
// Does not enable eviction in19. No concurrent C++ reads/writes: semaphore gates.
#include <vulkan/vulkan.h>
#include <array>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <semaphore>
#include <thread>
#include <sys/mman.h>
#include "t8_invalidation_queue.h"
static void ck(bool x){if(!x)std::abort();}
static void ok(VkResult x){if(x!=VK_SUCCESS){std::fprintf(stderr,"VkResult=%d\n",x);std::abort();}}
extern "C" {
unsigned hle_guard_hits=0;int lift_vc_active=1;
uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t);
void* __real_memmove(void*,const void*,size_t);
}
static T8::InvalidationQueue invalidations;
static std::binary_semaphore half{0},resume{0};
static thread_local bool writer=false;
extern "C" void lift_vc_invalidate_memory(uint64_t a,size_t n){
 ck(invalidations.Push(a,n).state==T8::InvalidationQueue::State::Accepted);
}
extern "C" void* __wrap_memmove(void* d,const void* s,size_t n){
 if(!writer)return __real_memmove(d,s,n);
 __real_memmove(d,s,n/2);half.release();resume.acquire();
 __real_memmove(static_cast<char*>(d)+n/2,static_cast<const char*>(s)+n/2,n-n/2);return d;
}
struct Allocation{VkBuffer buffer{};VkDeviceMemory memory{};VkDeviceSize size{};};
struct Device{
 VkInstance instance{};VkPhysicalDevice physical{};VkDevice device{};VkQueue queue{};
 VkCommandPool pool{};VkCommandBuffer command{};VkFence fence{};uint32_t family{};
 uint64_t live=0,returned=0,peak=0,budget=0;unsigned completed=0;
 VkPhysicalDeviceProperties props{};
 Device(){
  VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_1;
  VkInstanceCreateInfo ic{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ic.pApplicationInfo=&app;ok(vkCreateInstance(&ic,nullptr,&instance));
  uint32_t n=0;ok(vkEnumeratePhysicalDevices(instance,&n,nullptr));ck(n>0);std::array<VkPhysicalDevice,16> devs{};ck(n<=devs.size());
  ok(vkEnumeratePhysicalDevices(instance,&n,devs.data()));physical=devs[0];vkGetPhysicalDeviceProperties(physical,&props);
  uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&nq,nullptr);std::array<VkQueueFamilyProperties,64> qs{};ck(nq<=qs.size());
  vkGetPhysicalDeviceQueueFamilyProperties(physical,&nq,qs.data());bool found=false;
  for(uint32_t i=0;i<nq;i++)if(qs[i].queueFlags&VK_QUEUE_GRAPHICS_BIT){family=i;found=true;break;}ck(found);
  float priority=1;VkDeviceQueueCreateInfo qc{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qc.queueFamilyIndex=family;qc.queueCount=1;qc.pQueuePriorities=&priority;
  VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dc.queueCreateInfoCount=1;dc.pQueueCreateInfos=&qc;ok(vkCreateDevice(physical,&dc,nullptr,&device));vkGetDeviceQueue(device,family,0,&queue);
  VkCommandPoolCreateInfo pc{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pc.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;pc.queueFamilyIndex=family;ok(vkCreateCommandPool(device,&pc,nullptr,&pool));
  VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ca.commandPool=pool;ca.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ca.commandBufferCount=1;ok(vkAllocateCommandBuffers(device,&ca,&command));
  VkFenceCreateInfo fc{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};ok(vkCreateFence(device,&fc,nullptr,&fence));
 }
 bool allocate(Allocation& a,uint64_t bytes){
  ck(!a.buffer&&!a.memory);VkBufferCreateInfo bc{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bc.size=bytes;bc.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT;bc.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
  ok(vkCreateBuffer(device,&bc,nullptr,&a.buffer));VkMemoryRequirements req{};vkGetBufferMemoryRequirements(device,a.buffer,&req);
  if(budget&&live+req.size>budget){vkDestroyBuffer(device,a.buffer,nullptr);a={};return false;}
  VkPhysicalDeviceMemoryProperties mp{};vkGetPhysicalDeviceMemoryProperties(physical,&mp);bool found=false;uint32_t type=0;
  for(uint32_t i=0;i<mp.memoryTypeCount;i++)if((req.memoryTypeBits&(1u<<i))&&((mp.memoryTypes[i].propertyFlags&(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))==(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))){type=i;found=true;break;}ck(found);
  VkMemoryAllocateInfo ma{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};ma.allocationSize=req.size;ma.memoryTypeIndex=type;ok(vkAllocateMemory(device,&ma,nullptr,&a.memory));a.size=req.size;ok(vkBindBufferMemory(device,a.buffer,a.memory,0));live+=a.size;peak=std::max(peak,live);return true;
 }
 void release(Allocation& a){if(!a.memory)return;vkDestroyBuffer(device,a.buffer,nullptr);vkFreeMemory(device,a.memory,nullptr);live-=a.size;returned+=a.size;a={};}
 void upload(Allocation& a,const void* src){void* data;ok(vkMapMemory(device,a.memory,0,128,0,&data));std::memcpy(data,src,128);vkUnmapMemory(device,a.memory);}
 std::array<unsigned char,128> copy(Allocation& a,Allocation& b){
  ok(vkResetCommandBuffer(command,0));VkCommandBufferBeginInfo cb{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};ok(vkBeginCommandBuffer(command,&cb));
  VkMemoryBarrier before{VK_STRUCTURE_TYPE_MEMORY_BARRIER};before.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT;before.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
  vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&before,0,nullptr,0,nullptr);
  VkBufferCopy region{0,0,128};vkCmdCopyBuffer(command,a.buffer,b.buffer,1,&region);
  VkMemoryBarrier after{VK_STRUCTURE_TYPE_MEMORY_BARRIER};after.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;after.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
  vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&after,0,nullptr,0,nullptr);ok(vkEndCommandBuffer(command));
  ok(vkResetFences(device,1,&fence));VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&command;ok(vkQueueSubmit(queue,1,&si,fence));
  ok(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_MAX));completed++;void* mapped;ok(vkMapMemory(device,b.memory,0,128,0,&mapped));std::array<unsigned char,128> out{};std::memcpy(out.data(),mapped,128);vkUnmapMemory(device,b.memory);return out;
 }
 ~Device(){ck(live==0);vkDestroyFence(device,fence,nullptr);vkDestroyCommandPool(device,pool,nullptr);vkDestroyDevice(device,nullptr);vkDestroyInstance(instance,nullptr);}
};
int main(){
 Device vk;Allocation old,readback,pressure;
 constexpr uint64_t chunk=8*1024*1024;
 ck(vk.allocate(old,chunk));const auto unit=old.size;vk.budget=unit*2;ck(vk.allocate(readback,chunk));
 ck(!vk.allocate(pressure,chunk)); // injected budget denial, NOT a driver OOM or execution of19
 constexpr uint64_t size=0xe0000000ULL,src=0x40001000ULL,dst=0x40002000ULL;
 auto* guest=static_cast<unsigned char*>(mmap(nullptr,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));ck(guest!=MAP_FAILED);
 invalidations.Open(0x40000000ULL,size);std::memset(guest+src,0x5a,128);std::memset(guest+dst,0,128);
 vk.upload(old,guest+dst);auto initial=vk.copy(old,readback);for(auto v:initial)ck(v==0);
 std::thread producer([=]{writer=true;ck(lift_fast_memcpy(guest,dst,src,128)==dst);});half.acquire();
 ck(invalidations.Take().count==0); // CPU writer active despite no dirty publication
 // A model CP api lock cannot exclude an unmodified19 HLE producer.
 std::mutex api_mutex;std::unique_lock cp_lock(api_mutex);
 // Actual last-use fence from the previous copy is signaled before vkFreeMemory.
 ck(vkGetFenceStatus(vk.device,vk.fence)==VK_SUCCESS);auto freed_before=vk.returned;vk.release(old);
 const auto recovered=vk.returned-freed_before;ck(recovered==unit);ck(vk.allocate(pressure,chunk));
 vk.upload(pressure,guest+dst);auto mixed=vk.copy(pressure,readback);
 for(size_t i=0;i<128;i++)ck(mixed[i]==(i<64?0x5a:0));
 // Finish the real writer while CP's mutex is still held: it cannot be a writer lease.
 resume.release();producer.join();ck(cp_lock.owns_lock());
 unsigned mismatch=0;for(size_t i=0;i<128;i++){ck(guest[dst+i]==0x5a);mismatch+=mixed[i]!=guest[dst+i];}ck(mismatch==64);
 auto published=invalidations.Take();ck(published.count==1);ck(published.ranges[0].begin==dst&&published.ranges[0].end==dst+128);cp_lock.unlock();
 // Positive control: serialized writer completion + forced CPU reload at same address.
 vk.upload(pressure,guest+dst);auto final=vk.copy(pressure,readback);for(auto v:final)ck(v==0x5a);
 auto peak=vk.peak;vk.release(pressure);vk.release(readback);ck(vk.live==0);ck(vk.returned==3*unit);
 ck(munmap(guest,size)==0);ck(hle_guard_hits==0);
 std::printf("{\"device\":\"%s\",\"injected_budget\":%llu,\"fixture_peak_bytes\":%llu,\"budget_denial_before_free\":true,\"vkFreeMemory_returned_bytes\":%llu,\"reservation_after_free\":true,\"last_use_fence_signaled\":true,\"gpu_completed_copies\":%u,\"real_writer_completes_with_cp_mutex_held\":true,\"partial_reload_mismatched_bytes\":%u,\"same_guest_address_reload_after_publication_pass\":true,\"fixture_final_live_bytes\":0,\"production_gc_enabled\":false,\"production_reclaimed_bytes\":0}\n",vk.props.deviceName,(unsigned long long)vk.budget,(unsigned long long)peak,(unsigned long long)recovered,vk.completed,mismatch);
}
