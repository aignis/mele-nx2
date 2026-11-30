/* Positive/negative synchronization gate; no guest or production runtime. */
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned hazards;
static VKAPI_ATTR VkBool32 VKAPI_CALL message(VkDebugUtilsMessageSeverityFlagBitsEXT s,VkDebugUtilsMessageTypeFlagsEXT t,const VkDebugUtilsMessengerCallbackDataEXT* d,void* p){
 fprintf(stderr,"GATE_VALIDATION %s %s\n",d->pMessageIdName?d->pMessageIdName:"",d->pMessage);
 if(d->pMessageIdName && strstr(d->pMessageIdName,"SYNC-HAZARD-WRITE-AFTER-WRITE"))hazards++;
 return VK_FALSE;
}
#define CHECK(call) do{VkResult rc=(call);if(rc){fprintf(stderr,"GATE_FAIL %s rc=%d\n",#call,rc);return 2;}}while(0)
int main(void){
 VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="T1309 synchronization gate",.apiVersion=VK_API_VERSION_1_3};
 const char* ext=VK_EXT_DEBUG_UTILS_EXTENSION_NAME;
 VkDebugUtilsMessengerCreateInfoEXT dbg={.sType=VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT,.messageSeverity=0x1111,.messageType=7,.pfnUserCallback=message};
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pNext=&dbg,.pApplicationInfo=&ai,.enabledExtensionCount=1,.ppEnabledExtensionNames=&ext};
 VkInstance inst;CHECK(vkCreateInstance(&ci,0,&inst));
 VkDebugUtilsMessengerEXT messenger;PFN_vkCreateDebugUtilsMessengerEXT create=(PFN_vkCreateDebugUtilsMessengerEXT)vkGetInstanceProcAddr(inst,"vkCreateDebugUtilsMessengerEXT");
 CHECK(create(inst,&dbg,0,&messenger));
 uint32_t n=1;VkPhysicalDevice gpu;CHECK(vkEnumeratePhysicalDevices(inst,&n,&gpu));
 VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(gpu,&props);printf("GATE_DEVICE %s type=%u\n",props.deviceName,props.deviceType);
 uint32_t nf=0;vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nf,0);VkQueueFamilyProperties* fs=calloc(nf,sizeof(*fs));vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nf,fs);
 uint32_t family=0;while(family<nf && !(fs[family].queueFlags&VK_QUEUE_TRANSFER_BIT))family++;if(family==nf)return 3;free(fs);
 float priority=1;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
 VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};VkDevice dev;CHECK(vkCreateDevice(gpu,&di,0,&dev));VkQueue queue;vkGetDeviceQueue(dev,family,0,&queue);
 VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=4096,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT};VkBuffer buffer;CHECK(vkCreateBuffer(dev,&bi,0,&buffer));
 VkMemoryRequirements mr;vkGetBufferMemoryRequirements(dev,buffer,&mr);VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(gpu,&mp);uint32_t mt=0;while(mt<mp.memoryTypeCount && (!(mr.memoryTypeBits&(1u<<mt)) || (mp.memoryTypes[mt].propertyFlags&(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT))!=(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)))mt++;if(mt==mp.memoryTypeCount)return 4;
 VkMemoryAllocateInfo ma={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=mt};VkDeviceMemory mem;CHECK(vkAllocateMemory(dev,&ma,0,&mem));CHECK(vkBindBufferMemory(dev,buffer,mem,0));
 VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=family};VkCommandPool pool;CHECK(vkCreateCommandPool(dev,&pi,0,&pool));
 VkCommandBufferAllocateInfo ca={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};VkCommandBuffer cmd;CHECK(vkAllocateCommandBuffers(dev,&ca,&cmd));VkCommandBufferBeginInfo cb={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
 CHECK(vkBeginCommandBuffer(cmd,&cb));vkCmdFillBuffer(cmd,buffer,0,4096,0x11111111);vkCmdFillBuffer(cmd,buffer,0,4096,0x22222222);CHECK(vkEndCommandBuffer(cmd));
 printf("GATE_NEGATIVE sync_waw=%u submitted=0\n",hazards);if(hazards!=1)return 5;
 CHECK(vkResetCommandPool(dev,pool,0));CHECK(vkBeginCommandBuffer(cmd,&cb));vkCmdFillBuffer(cmd,buffer,0,4096,0x11111111);
 VkMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT};vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&barrier,0,0,0,0);
 vkCmdFillBuffer(cmd,buffer,0,4096,0x22222222);barrier.dstAccessMask=VK_ACCESS_HOST_READ_BIT;vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,0,0,0);CHECK(vkEndCommandBuffer(cmd));
 VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};CHECK(vkQueueSubmit(queue,1,&si,VK_NULL_HANDLE));CHECK(vkQueueWaitIdle(queue));
 void* mapped;CHECK(vkMapMemory(dev,mem,0,4096,0,&mapped));unsigned bad=0;for(unsigned i=0;i<1024;i++)bad+=((unsigned*)mapped)[i]!=0x22222222;vkUnmapMemory(dev,mem);
 printf("GATE_POSITIVE queue_idle=1 words=1024 mismatches=%u extra_sync_hazards=%u\n",bad,hazards-1);
 vkDestroyCommandPool(dev,pool,0);vkDestroyBuffer(dev,buffer,0);vkFreeMemory(dev,mem,0);vkDestroyDevice(dev,0);
 ((PFN_vkDestroyDebugUtilsMessengerEXT)vkGetInstanceProcAddr(inst,"vkDestroyDebugUtilsMessengerEXT"))(inst,messenger,0);vkDestroyInstance(inst,0);
 return bad || hazards!=1;
}
