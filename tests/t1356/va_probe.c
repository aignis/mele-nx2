/* Instrumental Vulkan capability gate; never submits or accesses sparse memory. */
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#define C(x) do { VkResult rc=(x); if(rc){fprintf(stderr,"FAIL %s rc=%d\n",#x,rc);return 2;} }while(0)
int main(void){
 VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="T1356 VA gate",.apiVersion=VK_API_VERSION_1_2};
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};VkInstance in;C(vkCreateInstance(&ci,0,&in));
 uint32_t n=1;VkPhysicalDevice gpu;C(vkEnumeratePhysicalDevices(in,&n,&gpu));
 VkPhysicalDeviceDriverProperties driver={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};VkPhysicalDeviceProperties2 props={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&driver};vkGetPhysicalDeviceProperties2(gpu,&props);
 VkPhysicalDeviceBufferDeviceAddressFeatures bda={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_BUFFER_DEVICE_ADDRESS_FEATURES};VkPhysicalDeviceFeatures2 f={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&bda};vkGetPhysicalDeviceFeatures2(gpu,&f);
 printf("DEVICE name=%s driver=%s info=%s driver_id=%u api=%u\n",props.properties.deviceName,driver.driverName,driver.driverInfo,driver.driverID,props.properties.apiVersion);
 printf("FEATURE bda=%u captureReplay=%u multiDevice=%u sparseBinding=%u sparseResidencyBuffer=%u sparseAliased=%u sparseAddressSpaceSize=%"PRIu64"\n",bda.bufferDeviceAddress,bda.bufferDeviceAddressCaptureReplay,bda.bufferDeviceAddressMultiDevice,f.features.sparseBinding,f.features.sparseResidencyBuffer,f.features.sparseResidencyAliased,props.properties.limits.sparseAddressSpaceSize);
 uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nq,0);VkQueueFamilyProperties* qs=calloc(nq,sizeof(*qs));vkGetPhysicalDeviceQueueFamilyProperties(gpu,&nq,qs);
 for(uint32_t i=0;i<nq;i++)printf("QUEUE family=%u flags=%u count=%u sparse=%u\n",i,qs[i].queueFlags,qs[i].queueCount,!!(qs[i].queueFlags&VK_QUEUE_SPARSE_BINDING_BIT));free(qs);
 float prio=1;VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=0,.queueCount=1,.pQueuePriorities=&prio};
 VkPhysicalDeviceBufferDeviceAddressFeatures enable={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_BUFFER_DEVICE_ADDRESS_FEATURES,.bufferDeviceAddress=bda.bufferDeviceAddress};
 VkPhysicalDeviceFeatures ef={.sparseBinding=f.features.sparseBinding,.sparseResidencyBuffer=f.features.sparseResidencyBuffer};
 VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.pNext=&enable,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.pEnabledFeatures=&ef};VkDevice dev;C(vkCreateDevice(gpu,&di,0,&dev));
 if(bda.bufferDeviceAddress){
  VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=65536,.usage=VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};VkBuffer buf;C(vkCreateBuffer(dev,&bi,0,&buf));VkMemoryRequirements req;vkGetBufferMemoryRequirements(dev,buf,&req);
  uint32_t mt=0;while(mt<32 && !(req.memoryTypeBits&(1u<<mt)))mt++;if(mt==32)return 3;
  VkMemoryAllocateFlagsInfo flags={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO,.flags=VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT};VkMemoryAllocateInfo ma={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.pNext=&flags,.allocationSize=req.size,.memoryTypeIndex=mt};VkDeviceMemory mem;C(vkAllocateMemory(dev,&ma,0,&mem));C(vkBindBufferMemory(dev,buf,mem,0));
  VkBufferDeviceAddressInfo ai={.sType=VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO,.buffer=buf};VkDeviceAddress addr=vkGetBufferDeviceAddress(dev,&ai);printf("BDA id=1 address=0x%"PRIx64" size=65536 requirement=%"PRIu64" alignment=%"PRIu64" bound=1\n",addr,req.size,req.alignment);if(!addr)return 4;vkDestroyBuffer(dev,buf,0);vkFreeMemory(dev,mem,0);
 }else puts("BDA unavailable");
 if(f.features.sparseBinding){
  VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.flags=VK_BUFFER_CREATE_SPARSE_BINDING_BIT|(f.features.sparseResidencyBuffer?VK_BUFFER_CREATE_SPARSE_RESIDENCY_BIT:0),.size=1048576,.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|(bda.bufferDeviceAddress?VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT:0)};VkBuffer buf;C(vkCreateBuffer(dev,&bi,0,&buf));VkMemoryRequirements req;vkGetBufferMemoryRequirements(dev,buf,&req);printf("SPARSE created=1 bound=0 allocated=0 submitted=0 flags=%u requirement=%"PRIu64" alignment=%"PRIu64"\n",bi.flags,req.size,req.alignment);if(bda.bufferDeviceAddress){VkBufferDeviceAddressInfo ai={.sType=VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO,.buffer=buf};VkDeviceAddress addr=vkGetBufferDeviceAddress(dev,&ai);printf("SPARSE_BDA address=0x%"PRIx64" bound=0 allocated=0 submitted=0\n",addr);}
 vkDestroyBuffer(dev,buf,0);
 }else puts("SPARSE created=0 reason=sparseBinding_false no_invalid_call=1");
 vkDestroyDevice(dev,0);vkDestroyInstance(in,0);return 0;
}
