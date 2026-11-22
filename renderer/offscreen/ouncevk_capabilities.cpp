// SPDX-License-Identifier: GPL-2.0-or-later
// Feature queries adapted from shadPS4 Instance::CreateDevice and replay ensure_context.
// This diagnostic intentionally does not claim to execute a video_core submit.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>
#include <vulkan/vulkan.h>
#ifdef __SWITCH__
#include <switch.h>
#endif
static void check(VkResult rc,const char* call) {
    if(rc!=VK_SUCCESS){printf("ERROR call=%s VkResult=%d\n",call,rc);throw std::runtime_error(call);}
}
int main() {
#ifdef __SWITCH__
    fsdevMountSdmc();
    if(!freopen("sdmc:/ME1-UPSTREAM-CAPS.txt","w",stdout))return 3;
    if(!freopen("sdmc:/ME1-UPSTREAM-CAPS-driver.txt","w",stderr))return 3;
    const u64 started=armGetSystemTick();
#endif
    setvbuf(stdout,nullptr,_IONBF,0);
    VkInstance instance=VK_NULL_HANDLE;
    try {
        printf("UPSTREAM_CAPS_BEGIN schema=1 submit_executed=0\n");
        VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
        app.pApplicationName="ME1 upstream capabilities";app.apiVersion=VK_API_VERSION_1_3;
        VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ci.pApplicationInfo=&app;
        check(vkCreateInstance(&ci,nullptr,&instance),"vkCreateInstance");
        uint32_t count=0;check(vkEnumeratePhysicalDevices(instance,&count,nullptr),"physical count");
        if(!count)throw std::runtime_error("no physical devices");
        std::vector<VkPhysicalDevice> devices(count);
        check(vkEnumeratePhysicalDevices(instance,&count,devices.data()),"physical devices");
        for(uint32_t index=0;index<count;++index) {
            const auto device=devices[index];
            VkPhysicalDeviceProperties props{};vkGetPhysicalDeviceProperties(device,&props);
            printf("DEVICE index=%u name=%s api=%u driver=%u vendor=%u device=%u\n",index,props.deviceName,props.apiVersion,props.driverVersion,props.vendorID,props.deviceID);
            uint32_t ne=0;check(vkEnumerateDeviceExtensionProperties(device,nullptr,&ne,nullptr),"extensions count");
            std::vector<VkExtensionProperties> extensions(ne);
            check(vkEnumerateDeviceExtensionProperties(device,nullptr,&ne,extensions.data()),"extensions");
            for(const auto& e:extensions)printf("EXT name=%s version=%u\n",e.extensionName,e.specVersion);
            auto has=[&](const char* name){return std::any_of(extensions.begin(),extensions.end(),[&](auto& e){return !strcmp(name,e.extensionName);});};
            VkPhysicalDeviceRobustness2FeaturesEXT robustness{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ROBUSTNESS_2_FEATURES_EXT};
            VkPhysicalDeviceVulkan13Features v13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
            VkPhysicalDeviceVulkan12Features v12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
            VkPhysicalDeviceVulkan11Features v11{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES};
            VkPhysicalDeviceFeatures2 features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
            features.pNext=&v11;v11.pNext=&v12;v12.pNext=&v13;
            if(has(VK_EXT_ROBUSTNESS_2_EXTENSION_NAME))v13.pNext=&robustness;
            const auto query=reinterpret_cast<PFN_vkGetPhysicalDeviceFeatures2>(vkGetInstanceProcAddr(instance,"vkGetPhysicalDeviceFeatures2"));
            if(!query)throw std::runtime_error("features2 entry point absent");query(device,&features);
            unsigned missing=0;
            auto requirement=[&](const char* name,bool supported){printf("REQUIREMENT name=%s supported=%u\n",name,unsigned(supported));missing+=!supported;};
            for(const char* name:{VK_KHR_SWAPCHAIN_EXTENSION_NAME,VK_KHR_PUSH_DESCRIPTOR_EXTENSION_NAME,VK_EXT_VERTEX_ATTRIBUTE_DIVISOR_EXTENSION_NAME,VK_EXT_ROBUSTNESS_2_EXTENSION_NAME})requirement(name,has(name));
            requirement("robustBufferAccess2",robustness.robustBufferAccess2);
            requirement("robustImageAccess2",robustness.robustImageAccess2);
            requirement("nullDescriptor",robustness.nullDescriptor);
            requirement("sparseBinding",features.features.sparseBinding);
            requirement("sparseResidencyBuffer",features.features.sparseResidencyBuffer);
            requirement("bufferDeviceAddress",v12.bufferDeviceAddress);
            requirement("timelineSemaphore",v12.timelineSemaphore);
            requirement("dynamicRendering",v13.dynamicRendering);
            requirement("synchronization2",v13.synchronization2);
            requirement("scalarBlockLayout",v12.scalarBlockLayout);
            printf("FEATURE shaderInt64=%u shaderInt16=%u shaderFloat64=%u storageBuffer16BitAccess=%u storageBuffer8BitAccess=%u shaderFloat16=%u shaderInt8=%u maintenance4=%u\n",features.features.shaderInt64,features.features.shaderInt16,features.features.shaderFloat64,v11.storageBuffer16BitAccess,v12.storageBuffer8BitAccess,v12.shaderFloat16,v12.shaderInt8,v13.maintenance4);
            uint32_t nq=0;vkGetPhysicalDeviceQueueFamilyProperties(device,&nq,nullptr);
            std::vector<VkQueueFamilyProperties> queues(nq);vkGetPhysicalDeviceQueueFamilyProperties(device,&nq,queues.data());
            bool graphics_compute=false,sparse=false;
            for(uint32_t q=0;q<nq;++q) {
                printf("QUEUE index=%u flags=0x%x count=%u timestamp_bits=%u\n",q,queues[q].queueFlags,queues[q].queueCount,queues[q].timestampValidBits);
                graphics_compute|=queues[q].queueCount && (queues[q].queueFlags&(VK_QUEUE_GRAPHICS_BIT|VK_QUEUE_COMPUTE_BIT))==(VK_QUEUE_GRAPHICS_BIT|VK_QUEUE_COMPUTE_BIT);
                sparse|=queues[q].queueCount && (queues[q].queueFlags&VK_QUEUE_SPARSE_BINDING_BIT);
            }
            requirement("graphics_compute_queue",graphics_compute);requirement("sparse_queue",sparse);
            VkPhysicalDeviceMemoryProperties memory{};vkGetPhysicalDeviceMemoryProperties(device,&memory);
            for(uint32_t h=0;h<memory.memoryHeapCount;++h)printf("HEAP index=%u bytes=%llu flags=0x%x\n",h,(unsigned long long)memory.memoryHeaps[h].size,memory.memoryHeaps[h].flags);
            printf("LIMIT maxStorageBufferRange=%u maxPushConstantsSize=%u maxImageDimension2D=%u maxMemoryAllocationCount=%u\n",props.limits.maxStorageBufferRange,props.limits.maxPushConstantsSize,props.limits.maxImageDimension2D,props.limits.maxMemoryAllocationCount);
            for(VkFormat format:{VK_FORMAT_R8G8B8A8_UNORM,VK_FORMAT_R32_UINT,VK_FORMAT_D32_SFLOAT,VK_FORMAT_BC1_RGBA_UNORM_BLOCK}) {
                VkFormatProperties fp{};vkGetPhysicalDeviceFormatProperties(device,format,&fp);
                printf("FORMAT id=%u optimal=0x%x linear=0x%x buffer=0x%x\n",unsigned(format),fp.optimalTilingFeatures,fp.linearTilingFeatures,fp.bufferFeatures);
            }
            printf("CAPABILITY_GATE device=%u missing=%u scope=necessary_not_sufficient\n",index,missing);
        }
        vkDestroyInstance(instance,nullptr);instance=VK_NULL_HANDLE;
#ifdef __SWITCH__
        printf("QUERY_TIME wall_ns=%llu\n",(unsigned long long)armTicksToNs(armGetSystemTick()-started));
#endif
        printf("UPSTREAM_CAPS_PASS submit_executed=0 hardware_result_required=1\n");return 0;
    }catch(const std::exception& e) {
        printf("UPSTREAM_CAPS_FAIL reason=%s submit_executed=0\n",e.what());
        if(instance)vkDestroyInstance(instance,nullptr);return 1;
    }
}
