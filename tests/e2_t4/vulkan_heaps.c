/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Headless Vulkan memory allocation experiment. No resources are bound or touched. */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include "allocation_limit.h"
#ifdef __SWITCH__
#include <switch.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
#endif
static int persist(FILE *out) {
 if (fflush(out)) return -1;
#ifdef __SWITCH__
 if (fsync(fileno(out))) return -1;
#endif
 return 0;
}
#define CHECK(x) do { VkResult r_=(x); if(r_!=VK_SUCCESS) {fprintf(out,"FAIL %s result=%d\n",#x,(int)r_); goto cleanup;} }while(0)
int main(int argc,char **argv){
 FILE *out=stdout;
#ifdef __SWITCH__
 (void)argc;(void)argv; out=NULL;
 for(unsigned run=0;run<10000;run++) {
  char path[80]; snprintf(path,sizeof path,"sdmc:/e2-t4-vulkan-heaps-%04u.txt",run);
  int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0666);
  if(fd>=0) { out=fdopen(fd,"w"); if(!out) close(fd); else fprintf(out,"RUN id=%u path=%s\n",run,path); break; }
  if(errno!=EEXIST)break;
 }
 if(!out)return 2;
 uint64_t cap=UINT64_MAX;
#else
 uint64_t cap=argc>1?strtoull(argv[1],0,0):64ULL*1024*1024;
#endif
 const uint64_t block=64ULL*1024*1024; int status=1;
 VkInstance inst=VK_NULL_HANDLE; VkDevice dev=VK_NULL_HANDLE; VkPhysicalDevice *physical=NULL; VkQueueFamilyProperties *queues=NULL; VkDeviceMemory *allocs=NULL; uint32_t live_count=0;
 VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="e2-t4-heaps",.apiVersion=VK_API_VERSION_1_0};
 VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai}; CHECK(vkCreateInstance(&ici,NULL,&inst));
 uint32_t nd=0; CHECK(vkEnumeratePhysicalDevices(inst,&nd,NULL)); if(!nd){fprintf(out,"FAIL no_device\n");goto cleanup;}
 physical=calloc(nd,sizeof(*physical)); if(!physical){fprintf(out,"FAIL calloc physical\n");goto cleanup;} CHECK(vkEnumeratePhysicalDevices(inst,&nd,physical));
 for(uint32_t d=0;d<nd;d++){
  VkPhysicalDeviceProperties p; VkPhysicalDeviceMemoryProperties m; vkGetPhysicalDeviceProperties(physical[d],&p); vkGetPhysicalDeviceMemoryProperties(physical[d],&m);
  fprintf(out,"DEVICE index=%u name=%s api=%u max_allocations=%u\n",d,p.deviceName,p.apiVersion,p.limits.maxMemoryAllocationCount);
  for(uint32_t h=0;h<m.memoryHeapCount;h++)fprintf(out,"HEAP index=%u size=%" PRIu64 " flags=0x%x\n",h,(uint64_t)m.memoryHeaps[h].size,m.memoryHeaps[h].flags);
  for(uint32_t t=0;t<m.memoryTypeCount;t++)fprintf(out,"TYPE index=%u heap=%u flags=0x%x\n",t,m.memoryTypes[t].heapIndex,m.memoryTypes[t].propertyFlags);
  uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(physical[d],&nq,NULL);queues=calloc(nq,sizeof(*queues)); if(!queues){fprintf(out,"FAIL calloc queues\n");goto cleanup;}vkGetPhysicalDeviceQueueFamilyProperties(physical[d],&nq,queues);
  uint32_t q=0;while(q<nq&&!queues[q].queueCount)q++;if(q==nq)goto cleanup;float priority=1.0f;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=q,.queueCount=1,.pQueuePriorities=&priority};VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};CHECK(vkCreateDevice(physical[d],&di,NULL,&dev));
  uint32_t limit=e2_t4_allocation_limit(p.limits.maxMemoryAllocationCount); allocs=calloc(limit,sizeof(*allocs));if(!allocs){fprintf(out,"FAIL calloc allocs limit=%u\n",limit);goto cleanup;}
  for(uint32_t t=0;t<m.memoryTypeCount;t++){
   uint64_t sum=0;uint32_t n=0;VkResult last=VK_SUCCESS;const char *stop="limit";
   while(n<limit && sum<cap){uint64_t size=block;if(cap-sum<size)size=cap-sum;if(!size)break;VkMemoryAllocateInfo a={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=size,.memoryTypeIndex=t};last=vkAllocateMemory(dev,&a,NULL,&allocs[n]);if(last!=VK_SUCCESS){stop="vk_failure";break;}sum+=size;n++;live_count=n;fprintf(out,"ALLOC type=%u count=%u bytes=%" PRIu64 " total=%" PRIu64 " result=%d\n",t,n,size,sum,(int)last);if(persist(out)) goto cleanup;}
   if(sum>=cap)stop="test_cap"; fprintf(out,"RESULT type=%u heap=%u bytes=%" PRIu64 " count=%u result=%d stop=%s\n",t,m.memoryTypes[t].heapIndex,sum,n,(int)last,stop);if(persist(out)) goto cleanup;
   while(n)vkFreeMemory(dev,allocs[--n],NULL);live_count=0;
  }
  free(allocs);allocs=NULL;vkDestroyDevice(dev,NULL);dev=VK_NULL_HANDLE;free(queues);queues=NULL;
 }
 fprintf(out,"COMPLETE\n");if(persist(out)) goto cleanup; status=0;
cleanup:
 if(dev && allocs) while(live_count) vkFreeMemory(dev,allocs[--live_count],NULL);
 free(allocs);free(queues);if(dev)vkDestroyDevice(dev,NULL);free(physical);if(inst)vkDestroyInstance(inst,NULL);
#ifdef __SWITCH__
 if(persist(out)) status=1;
 if(fclose(out)) status=1;
#endif
 return status;
}
