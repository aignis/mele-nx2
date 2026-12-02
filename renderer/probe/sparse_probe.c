/* Query-only #5047 probe. Reuse existing robust enumeration helpers, no game. */
#ifdef __SWITCH__
#include <switch.h>
#define VK_USE_PLATFORM_VI_NN 1
#endif
#define main existing_capability_probe_main
#include "vulkan_probe.c"
#undef main
#include <unistd.h>

#define RECORD(...) do { fprintf(log, __VA_ARGS__); fflush(log); fsync(fileno(log)); } while (0)
#define TRY(stage, call) do { RECORD("stage=%s\n", stage); rc=(call); if(rc!=VK_SUCCESS){RECORD("status=ERROR stage=%s VkResult=%d\n",stage,(int)rc);goto done;} } while(0)

int sparse_probe_run(FILE *log) {
    VkInstance instance=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;
    VkBuffer buffer=VK_NULL_HANDLE;
#ifdef __SWITCH__
    VkSurfaceKHR surface=VK_NULL_HANDLE;
#endif
    VkPhysicalDevice *devices=NULL;
    VkQueueFamilyProperties *queues=NULL;
    uint32_t count=0,queue_count=0,family=UINT32_MAX;
    VkResult rc=VK_SUCCESS;
    int result=1;
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="me1-5047-query",.apiVersion=VK_API_VERSION_1_3};
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    RECORD("probe=T2124 version=1 no_binds=1 no_memory_allocation=1\n");
#ifdef __SWITCH__
    /* Reuse probe/nro's early VI surface prerequisite for Ounce GPU enumeration. */
    VkExtensionProperties *extensions=NULL;uint32_t extension_count=0;
    TRY("instance_extensions",enumerate_extensions(VK_NULL_HANDLE,&extensions,&extension_count));
    int vi=extension_present(extensions,extension_count,VK_NN_VI_SURFACE_EXTENSION_NAME) && extension_present(extensions,extension_count,VK_KHR_SURFACE_EXTENSION_NAME);
    free(extensions);
    const char *names[]={VK_KHR_SURFACE_EXTENSION_NAME,VK_NN_VI_SURFACE_EXTENSION_NAME};
    if(vi){ci.enabledExtensionCount=2;ci.ppEnabledExtensionNames=names;}
#endif
    TRY("instance",vkCreateInstance(&ci,NULL,&instance));
#ifdef __SWITCH__
    if(vi){
        VkViSurfaceCreateInfoNN sci={.sType=VK_STRUCTURE_TYPE_VI_SURFACE_CREATE_INFO_NN,.window=nwindowGetDefault()};
        TRY("enumeration_surface",vkCreateViSurfaceNN(instance,&sci,NULL,&surface));
    }
#endif
    TRY("enumerate",enumerate_devices(instance,&devices,&count));
    if(count==0){RECORD("status=ERROR stage=enumerate reason=no_physical_device\n");goto done;}
    VkPhysicalDevice pd=devices[0];
    VkPhysicalDeviceDriverProperties driver={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};
    VkPhysicalDeviceVulkan13Properties p13={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_PROPERTIES,.pNext=&driver};
    VkPhysicalDeviceProperties2 props={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&p13};
    RECORD("stage=properties\n");vkGetPhysicalDeviceProperties2(pd,&props);
    VkPhysicalDeviceFeatures f;vkGetPhysicalDeviceFeatures(pd,&f);
    VkPhysicalDeviceMemoryProperties mem;vkGetPhysicalDeviceMemoryProperties(pd,&mem);
    RECORD("device=%s vendor=%u deviceID=%u api=%u driverVersion=%u driverID=%u\ndriverName=%s\ndriverInfo=%s\n",
        props.properties.deviceName,props.properties.vendorID,props.properties.deviceID,props.properties.apiVersion,
        props.properties.driverVersion,driver.driverID,driver.driverName,driver.driverInfo);
    RECORD("sparseBinding=%u sparseResidencyBuffer=%u sparseResidencyAliased=%u sparseAddressSpaceSize=%llu maxBufferSize=%llu bufferImageGranularity=%llu nonCoherentAtomSize=%llu\n",
        f.sparseBinding,f.sparseResidencyBuffer,f.sparseResidencyAliased,
        (unsigned long long)props.properties.limits.sparseAddressSpaceSize,(unsigned long long)p13.maxBufferSize,
        (unsigned long long)props.properties.limits.bufferImageGranularity,(unsigned long long)props.properties.limits.nonCoherentAtomSize);
    for(uint32_t i=0;i<mem.memoryTypeCount;i++) RECORD("memoryType=%u heap=%u flags=%u\n",i,mem.memoryTypes[i].heapIndex,mem.memoryTypes[i].propertyFlags);
    for(uint32_t i=0;i<mem.memoryHeapCount;i++) RECORD("memoryHeap=%u size=%llu flags=%u\n",i,(unsigned long long)mem.memoryHeaps[i].size,mem.memoryHeaps[i].flags);
    if(!f.sparseBinding || !f.sparseResidencyBuffer){RECORD("status=UNSUPPORTED reason=required_sparse_feature_false\n");result=2;goto done;}
    vkGetPhysicalDeviceQueueFamilyProperties(pd,&queue_count,NULL);
    queues=calloc(queue_count?queue_count:1,sizeof(*queues));
    if(!queues){RECORD("status=ERROR reason=host_allocation\n");goto done;}
    vkGetPhysicalDeviceQueueFamilyProperties(pd,&queue_count,queues);
    for(uint32_t i=0;i<queue_count;i++){
        RECORD("queueFamily=%u count=%u flags=%u\n",i,queues[i].queueCount,queues[i].queueFlags);
        if(family==UINT32_MAX && queues[i].queueCount && (queues[i].queueFlags&VK_QUEUE_SPARSE_BINDING_BIT))family=i;
    }
    if(family==UINT32_MAX){RECORD("status=UNSUPPORTED reason=no_sparse_queue\n");result=2;goto done;}
    float priority=1.0f;
    VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkPhysicalDeviceFeatures enabled={.sparseBinding=VK_TRUE,.sparseResidencyBuffer=VK_TRUE};
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.pEnabledFeatures=&enabled};
    TRY("device",vkCreateDevice(pd,&di,NULL,&device));
    const VkDeviceSize sizes[]={64ull<<20,0xf8000000ull};
    for(size_t i=0;i<sizeof(sizes)/sizeof(sizes[0]);i++){
        if(sizes[i]>props.properties.limits.sparseAddressSpaceSize || sizes[i]>p13.maxBufferSize){
            RECORD("buffer_size=%llu status=UNSUPPORTED reason=reported_limit\n",(unsigned long long)sizes[i]);result=2;goto done;
        }
        VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.flags=VK_BUFFER_CREATE_SPARSE_BINDING_BIT|VK_BUFFER_CREATE_SPARSE_RESIDENCY_BIT,
            .size=sizes[i],.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
        TRY("buffer",vkCreateBuffer(device,&bi,NULL,&buffer));
        VkMemoryRequirements req;vkGetBufferMemoryRequirements(device,buffer,&req);
        RECORD("buffer_size=%llu status=SUPPORTED requirements_size=%llu alignment=%llu memoryTypeBits=0x%x\n",
            (unsigned long long)sizes[i],(unsigned long long)req.size,(unsigned long long)req.alignment,req.memoryTypeBits);
        if(!req.alignment || !req.memoryTypeBits){RECORD("status=ERROR reason=invalid_requirements\n");goto done;}
        vkDestroyBuffer(device,buffer,NULL);buffer=VK_NULL_HANDLE;
    }
    RECORD("status=SUPPORTED scope=query_only_not_sparse_bind_validation\n");result=0;
done:
    if(buffer)vkDestroyBuffer(device,buffer,NULL);
    if(device)vkDestroyDevice(device,NULL);
    free(queues);free(devices);
#ifdef __SWITCH__
    if(surface)vkDestroySurfaceKHR(instance,surface,NULL);
#endif
    if(instance)vkDestroyInstance(instance,NULL);
    RECORD("exit=%d\n",result);
    return result;
}
