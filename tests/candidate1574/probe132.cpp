// SPDX-License-Identifier: GPL-2.0-or-later
#include "copy132.h"
#include <vulkan/vulkan.hpp>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstdarg>
#include <cerrno>
#include <thread>
#include <mutex>
#include <condition_variable>
#include <fcntl.h>
#include <unistd.h>
namespace {
using Clock=std::chrono::steady_clock;
uint64_t Ns(){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();}
struct Deadline {
 std::mutex mutex;std::condition_variable cv;bool done=false;std::thread worker;
 Deadline():worker([this]{std::unique_lock lock(mutex);if(!cv.wait_for(lock,std::chrono::seconds(55),[this]{return done;}))std::_Exit(124);}){}
 ~Deadline(){{std::lock_guard lock(mutex);done=true;}cv.notify_one();worker.join();}
};
struct Log {
 int fd;bool good=true;
 void Put(const char* fmt,...){if(!good)return;char b[2048];va_list a;va_start(a,fmt);int n=vsnprintf(b,sizeof b,fmt,a);va_end(a);
 if(n<=0||size_t(n)>=sizeof b){good=false;return;}
 size_t pos=0;while(pos<size_t(n)){auto r=write(fd,b+pos,size_t(n)-pos);if(r<0&&errno==EINTR)continue;if(r<=0){good=false;return;}pos+=size_t(r);}good=fsync(fd)==0;}
};
}
extern "C" int lift_cpu_memory_probe132(VkPhysicalDevice physical,VkDevice device,const char* path){
 Deadline deadline;
 using namespace Cpu132;auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;
 int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0){fprintf(stderr,"CPU132 open errno=%d\n",errno);return 2;}Log log{fd};
 const auto start=Ns();bool ok=true;
 VkPhysicalDeviceMemoryProperties mp{};d.vkGetPhysicalDeviceMemoryProperties(physical,&mp);
 VkPhysicalDeviceProperties props{};d.vkGetPhysicalDeviceProperties(physical,&props);
 log.Put("CPU132 begin bytes=%zu iterations=1 cpu_only=1 vendor=%u device=%u driver_version=%u device_name=%s atom=%llu deadline_s=45 hard_process_exit_s=55 hard_exit_code=124 incomplete_log_is_failure=1\n",Bytes,props.vendorID,props.deviceID,props.driverVersion,props.deviceName,(unsigned long long)props.limits.nonCoherentAtomSize);
 for(uint32_t t=0;t<mp.memoryTypeCount;++t){auto h=mp.memoryTypes[t].heapIndex;log.Put("CPU132 type=%u flags=0x%x heap=%u heap_size=%llu heap_flags=0x%x\n",t,mp.memoryTypes[t].propertyFlags,h,(unsigned long long)mp.memoryHeaps[h].size,mp.memoryHeaps[h].flags);}
 void* scratch=malloc(Bytes);if(!scratch){log.Put("CPU132 error=scratch_allocation\n");ok=false;}
 auto query=(PFN_vkGetMemoryHostPointerPropertiesEXT)d.vkGetDeviceProcAddr(device,"vkGetMemoryHostPointerPropertiesEXT");
 const char* names[]={"coherent","host_cached_noncoherent","imported"};
 for(unsigned mode=0;scratch && mode<3 && log.good;++mode){
  if(Ns()-start>45000000000ull){log.Put("CPU132 error=deadline before=%s\n",names[mode]);ok=false;break;}
  uint32_t bits=~0u,type=UINT32_MAX;void* host=nullptr;size_t alignment=0;
  if(mode==2){
   if(!query){log.Put("CPU132 category=imported status=ABSENT reason=extension_not_enabled_or_unsupported\n");continue;}
   VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT};
   VkPhysicalDeviceProperties2 p2{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,&hp};d.vkGetPhysicalDeviceProperties2(physical,&p2);
   alignment=hp.minImportedHostPointerAlignment;
   if(alignment<sizeof(void*) || (alignment&(alignment-1)) || Bytes%alignment){log.Put("CPU132 category=imported error=unsupported_alignment value=%zu\n",alignment);ok=false;continue;}
   if(posix_memalign(&host,alignment,Bytes)){log.Put("CPU132 category=imported error=host_allocation\n");ok=false;continue;}
   VkMemoryHostPointerPropertiesEXT pp{VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
   auto rc=query(device,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,host,&pp);
   log.Put("CPU132 category=imported query_rc=%d pointer_bits=0x%x alignment=%zu\n",rc,pp.memoryTypeBits,alignment);
   if(rc!=VK_SUCCESS){free(host);ok=false;continue;}bits=pp.memoryTypeBits;
  }
  for(uint32_t t=0;t<mp.memoryTypeCount;++t){auto f=mp.memoryTypes[t].propertyFlags;
   if(!(bits&(1u<<t)) || !(f&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT))continue;
   if(mode==0 && !(f&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))continue;
   if(mode==1 && (!(f&VK_MEMORY_PROPERTY_HOST_CACHED_BIT)||(f&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)))continue;
   type=t;break;
  }
  if(type==UINT32_MAX){log.Put("CPU132 category=%s status=ABSENT reason=no_matching_type bits=0x%x\n",names[mode],bits);free(host);continue;}
  VkImportMemoryHostPointerInfoEXT imp{VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,nullptr,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,host};
  VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,mode==2?&imp:nullptr,Bytes,type};VkDeviceMemory mem{};
  auto rc=d.vkAllocateMemory(device,&ai,nullptr,&mem);
  log.Put("CPU132 category=%s type=%u flags=0x%x allocate_rc=%d bytes=%zu\n",names[mode],type,mp.memoryTypes[type].propertyFlags,rc,Bytes);
  if(rc!=VK_SUCCESS){free(host);ok=false;continue;}
  void* mapped=nullptr;rc=d.vkMapMemory(device,mem,0,Bytes,0,&mapped);
  log.Put("CPU132 category=%s map_rc=%d\n",names[mode],rc);
  if(rc==VK_SUCCESS){
   VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,mem,0,VK_WHOLE_SIZE};
   bool coherent=mp.memoryTypes[type].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
   Fill(scratch,Bytes);
   auto a=Ns();Copy(mapped,scratch,Bytes);auto write_ns=Ns()-a;
   uint64_t flush_ns=0,invalidate_ns=0;VkResult frc=VK_SUCCESS,irc=VK_SUCCESS;
   if(!coherent){a=Ns();frc=d.vkFlushMappedMemoryRanges(device,1,&range);flush_ns=Ns()-a;}
   bool write_check=Check(mapped,Bytes);memset(scratch,0,Bytes);
   if(!coherent){a=Ns();irc=d.vkInvalidateMappedMemoryRanges(device,1,&range);invalidate_ns=Ns()-a;}
   a=Ns();Copy(scratch,mapped,Bytes);auto read_ns=Ns()-a;bool read_check=Check(scratch,Bytes);
   log.Put("CPU132 category=%s write_ns=%llu read_ns=%llu flush_ns=%llu invalidate_ns=%llu flush_rc=%d invalidate_rc=%d sync_called=%u write_check=%u read_check=%u validation_outside_timing=1 no_gpu_visibility_claim=1\n",names[mode],(unsigned long long)write_ns,(unsigned long long)read_ns,(unsigned long long)flush_ns,(unsigned long long)invalidate_ns,frc,irc,!coherent,write_check,read_check);
   ok &= frc==VK_SUCCESS && irc==VK_SUCCESS && write_check && read_check;
   d.vkUnmapMemory(device,mem);
  }else ok=false;
  d.vkFreeMemory(device,mem,nullptr);free(host);
 }
 free(scratch);auto elapsed=Ns()-start;ok &= elapsed<55000000000ull;
 log.Put("CPU132 end ok=%u elapsed_ns=%llu no_guest=1\n",ok,(unsigned long long)elapsed);
 bool durable=log.good;if(close(fd))durable=false;return durable?(ok?0:1):2;
}
