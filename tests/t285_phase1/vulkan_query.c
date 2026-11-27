#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(void) {
 VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="T590 ARM64 query",.apiVersion=VK_API_VERSION_1_3};
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
 VkInstance inst;VkResult rc=vkCreateInstance(&ci,0,&inst);
 if(rc){printf("T590_QUERY create_instance=%d\n",rc);return 1;}
 uint32_t n=0;rc=vkEnumeratePhysicalDevices(inst,&n,0);
 if(rc||!n){printf("T590_QUERY enumerate=%d count=%u\n",rc,n);vkDestroyInstance(inst,0);return 2;}
 VkPhysicalDevice *devs=calloc(n,sizeof(*devs));vkEnumeratePhysicalDevices(inst,&n,devs);
 for(uint32_t i=0;i<n;i++) {
  VkPhysicalDeviceExternalMemoryHostPropertiesEXT host={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT};
  VkPhysicalDeviceMaintenance4Properties m4={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_4_PROPERTIES,.pNext=&host};
  VkPhysicalDeviceProperties2 p={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&m4};vkGetPhysicalDeviceProperties2(devs[i],&p);
  VkPhysicalDeviceVulkan12Features f12={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
  VkPhysicalDeviceVulkan13Features f13={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES,.pNext=&f12};
  VkPhysicalDeviceFeatures2 f={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&f13};vkGetPhysicalDeviceFeatures2(devs[i],&f);
  uint32_t ne=0;vkEnumerateDeviceExtensionProperties(devs[i],0,&ne,0);VkExtensionProperties* ex=calloc(ne,sizeof(*ex));vkEnumerateDeviceExtensionProperties(devs[i],0,&ne,ex);
  unsigned external=0,robust=0;for(uint32_t j=0;j<ne;j++){external|=!strcmp(ex[j].extensionName,"VK_EXT_external_memory_host");robust|=!strcmp(ex[j].extensionName,"VK_EXT_robustness2");}
  printf("T590_QUERY device=%s api=%u.%u.%u type=%u external_memory_host=%u robustness2=%u BDA=%u timeline=%u synchronization2=%u dynamicRendering=%u maxBufferSize=%llu maxUniformBufferRange=%u uniformAlignment=%llu nonCoherentAtomSize=%llu hostAlignment=%llu\n",p.properties.deviceName,VK_API_VERSION_MAJOR(p.properties.apiVersion),VK_API_VERSION_MINOR(p.properties.apiVersion),VK_API_VERSION_PATCH(p.properties.apiVersion),p.properties.deviceType,external,robust,f12.bufferDeviceAddress,f12.timelineSemaphore,f13.synchronization2,f13.dynamicRendering,(unsigned long long)m4.maxBufferSize,p.properties.limits.maxUniformBufferRange,(unsigned long long)p.properties.limits.minUniformBufferOffsetAlignment,(unsigned long long)p.properties.limits.nonCoherentAtomSize,(unsigned long long)host.minImportedHostPointerAlignment);
  free(ex);
 }
 free(devs);vkDestroyInstance(inst,0);return 0;
}
