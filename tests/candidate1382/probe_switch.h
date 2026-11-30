// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "probe_core.h"
#include "probe_config.h"
#include <fcntl.h>
#include <unistd.h>
#include <cstdlib>
#include <vulkan/vulkan.hpp>
namespace Probe1382 {
struct FileIO {
 int fd;
 long Write(const char* s,size_t n){return ::write(fd,s,n);}
 int Sync(){return ::fsync(fd);}
};
struct DriverOps {
 VkDevice device{}; VkDeviceMemory handles[Slots]{};
 uint32_t type{}; uint64_t live{},initial{}; FileIO io{-1};
 bool Emit(const char* phase,size_t index,int rc,uint64_t additional,uint64_t recovered,const char* reason){
  char line[768];int n=snprintf(line,sizeof line,"T1383 phase=%s type=%u index=%zu block=%llu result=%d live=%llu initial_import=%llu additional=%llu import_plus_additional=%llu recovered=%llu reason=%s initial_total_unknown=1 snapshot=E1_PENDING allocator_counters=UNAVAILABLE ledger_is_direct_only=1\n",phase,type,index,(unsigned long long)Block,rc,(unsigned long long)live,(unsigned long long)initial,(unsigned long long)additional,(unsigned long long)(initial+additional),(unsigned long long)recovered,reason);
  return n>0 && size_t(n)<sizeof line && Durable(io,line,size_t(n));
 }
 int Allocate(size_t i){
  VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};info.allocationSize=Block;info.memoryTypeIndex=type;
  VkDeviceMemory h{};int rc=VULKAN_HPP_DEFAULT_DISPATCHER.vkAllocateMemory(device,&info,nullptr,&h);
  if(rc==VK_SUCCESS){handles[i]=h;live+=Block;}return rc;
 }
 void Free(size_t i){
  // Free is mandatory even after persistence failure; never pass direct
  // allocations through VMA or T198's accounting callbacks.
  bool before=Emit("free_attempt",i,0,live,0,"cleanup");
  VULKAN_HPP_DEFAULT_DISPATCHER.vkFreeMemory(device,handles[i],nullptr);handles[i]={};live-=Block;
  bool after=Emit("free_result",i,0,live,0,"cleanup");
  cleanup_durable &= before && after;
 }
 bool cleanup_durable{true};
 bool Empty(){return live==0 && cleanup_durable;}
 bool Record(const char* phase,size_t i,int rc,const Result& r){
  return cleanup_durable && Emit(phase,i,rc,r.additional,r.recovered,r.first_failure?"first_failure":r.bounded?"test_cap":"running");
 }
};
inline void Execute(VkPhysicalDevice physical,VkDevice device,uint64_t imported,const char* path){
 if(!requested)return;
 DriverOps ops;ops.device=device;ops.initial=imported;
 ops.io.fd=::open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
 if(ops.io.fd<0){std::fprintf(stderr,"T1383 log_open_failed errno=%d no_allocations\n",errno);std::exit(EXIT_FAILURE);}
 VkPhysicalDeviceMemoryProperties props{};
 VULKAN_HPP_DEFAULT_DISPATCHER.vkGetPhysicalDeviceMemoryProperties(physical,&props);
 bool ok=true;
 for(uint32_t t=0;t<props.memoryTypeCount;++t){
  char line[256];auto heap=props.memoryTypes[t].heapIndex;
  int n=snprintf(line,sizeof line,"T1383 table type=%u heap=%u flags=0x%x heap_size=%llu heap_flags=0x%x\n",t,heap,props.memoryTypes[t].propertyFlags,(unsigned long long)props.memoryHeaps[heap].size,props.memoryHeaps[heap].flags);
  ok=ok && n>0 && size_t(n)<sizeof line && Durable(ops.io,line,size_t(n));
 }
 ok=ok && props.memoryTypeCount>=3 && props.memoryTypes[0].heapIndex==0 && props.memoryTypes[1].heapIndex==0 && props.memoryTypes[2].heapIndex==0;
 for(uint32_t t=0;ok && t<3;++t){
  ops.type=t;auto r=Run(ops);ok=r.durable && r.recovery;
 }
 bool final=ops.Emit("all_series_summary",0,ok?0:-1,0,0,ok?"complete_no_guest":"error_no_guest");
 bool closed=::close(ops.io.fd)==0;
 std::fprintf(stderr,"T1383 completed=%u durable=%u no_guest=1\n",unsigned(ok),unsigned(final && closed));
 std::exit(ok && final && closed?EXIT_SUCCESS:EXIT_FAILURE);
}
}

