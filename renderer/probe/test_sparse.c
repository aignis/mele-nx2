#include <assert.h>
#include "sparse_probe.c"
static int mode,creates,buffers,destroys;
VKAPI_ATTR VkResult VKAPI_CALL vkCreateInstance(const VkInstanceCreateInfo*a,const VkAllocationCallbacks*b,VkInstance*c){(void)a;(void)b;*c=(VkInstance)1;return mode==5?VK_ERROR_INITIALIZATION_FAILED:VK_SUCCESS;}
VKAPI_ATTR void VKAPI_CALL vkDestroyInstance(VkInstance a,const VkAllocationCallbacks*b){(void)a;(void)b;}
VKAPI_ATTR VkResult VKAPI_CALL vkEnumeratePhysicalDevices(VkInstance a,uint32_t*b,VkPhysicalDevice*c){(void)a;*b=1;if(c)*c=(VkPhysicalDevice)1;return VK_SUCCESS;}
VKAPI_ATTR void VKAPI_CALL vkGetPhysicalDeviceProperties2(VkPhysicalDevice a,VkPhysicalDeviceProperties2*b){(void)a;strcpy(b->properties.deviceName,"mock");b->properties.limits.sparseAddressSpaceSize=1ull<<34;((VkPhysicalDeviceVulkan13Properties*)b->pNext)->maxBufferSize=1ull<<34;}
VKAPI_ATTR void VKAPI_CALL vkGetPhysicalDeviceFeatures(VkPhysicalDevice a,VkPhysicalDeviceFeatures*b){(void)a;memset(b,0,sizeof(*b));b->sparseBinding=mode!=1;b->sparseResidencyBuffer=mode!=2;}
VKAPI_ATTR void VKAPI_CALL vkGetPhysicalDeviceMemoryProperties(VkPhysicalDevice a,VkPhysicalDeviceMemoryProperties*b){(void)a;memset(b,0,sizeof(*b));}
VKAPI_ATTR void VKAPI_CALL vkGetPhysicalDeviceQueueFamilyProperties(VkPhysicalDevice a,uint32_t*b,VkQueueFamilyProperties*c){(void)a;*b=1;if(c){memset(c,0,sizeof(*c));c->queueCount=1;c->queueFlags=mode==3?0:VK_QUEUE_SPARSE_BINDING_BIT;}}
VKAPI_ATTR VkResult VKAPI_CALL vkCreateDevice(VkPhysicalDevice a,const VkDeviceCreateInfo*b,const VkAllocationCallbacks*c,VkDevice*d){(void)a;(void)c;assert(b->pEnabledFeatures->sparseBinding&&b->pEnabledFeatures->sparseResidencyBuffer);creates++;*d=(VkDevice)1;return VK_SUCCESS;}
VKAPI_ATTR void VKAPI_CALL vkDestroyDevice(VkDevice a,const VkAllocationCallbacks*b){(void)a;(void)b;}
VKAPI_ATTR VkResult VKAPI_CALL vkCreateBuffer(VkDevice a,const VkBufferCreateInfo*b,const VkAllocationCallbacks*c,VkBuffer*d){(void)a;(void)c;assert(b->flags==(VK_BUFFER_CREATE_SPARSE_BINDING_BIT|VK_BUFFER_CREATE_SPARSE_RESIDENCY_BIT));buffers++;if(mode==4)return VK_ERROR_OUT_OF_DEVICE_MEMORY;*d=(VkBuffer)1;return VK_SUCCESS;}
VKAPI_ATTR void VKAPI_CALL vkDestroyBuffer(VkDevice a,VkBuffer b,const VkAllocationCallbacks*c){(void)a;(void)b;(void)c;destroys++;}
VKAPI_ATTR void VKAPI_CALL vkGetBufferMemoryRequirements(VkDevice a,VkBuffer b,VkMemoryRequirements*c){(void)a;(void)b;c->size=64ull<<20;c->alignment=65536;c->memoryTypeBits=1;}
int main(void){
 for(mode=0;mode<6;mode++){
  creates=buffers=destroys=0;FILE*f=tmpfile();assert(f);int rc=sparse_probe_run(f);rewind(f);char text[8192];size_t n=fread(text,1,sizeof(text)-1,f);text[n]=0;fclose(f);
  assert(rc==(mode==0?0:mode<=3?2:1));assert(strstr(text,mode==0?"status=SUPPORTED":mode<=3?"status=UNSUPPORTED":"status=ERROR"));
  if(mode>=1&&mode<=3)assert(creates==0&&buffers==0);
  if(mode==0)assert(buffers==2&&destroys==2);
 }
 puts("PASS sparse query: supported, binding false, residency false, no sparse queue, buffer failure, instance failure; no binds");return 0;
}
