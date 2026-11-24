// Targeted Vulkan preflight shared by Linux/Windows, linked to the real loader.
#include <vulkan/vulkan.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
static std::string quote(const char* text) {
    std::string result="\"";
    for(;*text;text++){if(*text=='"'||*text=='\\')result+='\\';
        if(*text=='\n')result+="\\n";else result+=*text;}
    return result+'"';
}
int main() {
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_3;
    VkInstanceCreateInfo create{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};create.pApplicationInfo=&app;
    VkInstance instance{};VkResult rc=vkCreateInstance(&create,nullptr,&instance);
    if(rc){std::printf("{\"vkCreateInstance\":%d}\n",rc);return 2;}
    uint32_t count{};vkEnumeratePhysicalDevices(instance,&count,nullptr);
    std::vector<VkPhysicalDevice> devices(count);vkEnumeratePhysicalDevices(instance,&count,devices.data());
    std::printf("{\"devices\":[");bool any=false;bool first=true;
    for(auto device:devices) {
        VkPhysicalDeviceDriverProperties driver{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};
        VkPhysicalDeviceSubgroupProperties subgroup{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_PROPERTIES};
        driver.pNext=&subgroup;
        VkPhysicalDeviceProperties2 props{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};props.pNext=&driver;
        vkGetPhysicalDeviceProperties2(device,&props);
        VkPhysicalDeviceRobustness2FeaturesEXT robust{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ROBUSTNESS_2_FEATURES_EXT};
        VkPhysicalDeviceVulkan13Features v13{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};v13.pNext=&robust;
        VkPhysicalDeviceVulkan12Features v12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};v12.pNext=&v13;
        VkPhysicalDeviceFeatures2 features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};features.pNext=&v12;
        vkGetPhysicalDeviceFeatures2(device,&features);
        uint32_t n{};vkEnumerateDeviceExtensionProperties(device,nullptr,&n,nullptr);
        std::vector<VkExtensionProperties> extensions(n);vkEnumerateDeviceExtensionProperties(device,nullptr,&n,extensions.data());
        const char* required[]={"VK_KHR_swapchain","VK_KHR_push_descriptor","VK_EXT_vertex_attribute_divisor","VK_EXT_robustness2"};
        bool extension_ok=true;
        if(!first)std::printf(",");first=false;
        std::printf("{\"name\":%s,\"vendor\":%u,\"device\":%u,\"driver_raw\":%u,\"driver_name\":%s,\"driver_info\":%s,"
            "\"api\":%u,\"subgroup_size\":%u,\"maxStorageBufferRange\":%u,\"bda_table_bytes\":536870912,\"extensions\":{",
            quote(props.properties.deviceName).c_str(),props.properties.vendorID,props.properties.deviceID,props.properties.driverVersion,
            quote(driver.driverName).c_str(),quote(driver.driverInfo).c_str(),props.properties.apiVersion,subgroup.subgroupSize,props.properties.limits.maxStorageBufferRange);
        for(unsigned i=0;i<4;i++){bool found=false;for(auto&e:extensions)found|=!strcmp(e.extensionName,required[i]);
            if(i)std::printf(",");std::printf("%s:%s",quote(required[i]).c_str(),found?"true":"false");extension_ok&=found;}
        const bool bda_range_ok=props.properties.limits.maxStorageBufferRange>=536870912;
        bool ok=extension_ok && features.features.shaderInt64 && v12.bufferDeviceAddress && v12.timelineSemaphore
            && v13.synchronization2 && v13.dynamicRendering && robust.robustBufferAccess2 && robust.robustImageAccess2
            && robust.nullDescriptor && bda_range_ok && props.properties.apiVersion>=VK_API_VERSION_1_3;
        std::printf("},\"shaderInt64\":%u,\"bufferDeviceAddress\":%u,\"timelineSemaphore\":%u,\"synchronization2\":%u,"
            "\"dynamicRendering\":%u,\"robustBufferAccess2\":%u,\"robustImageAccess2\":%u,\"nullDescriptor\":%u,"
            "\"full_bda_descriptor_fits\":%s,\"required_cut_supported\":%s}",
            features.features.shaderInt64,v12.bufferDeviceAddress,v12.timelineSemaphore,v13.synchronization2,v13.dynamicRendering,
            robust.robustBufferAccess2,robust.robustImageAccess2,robust.nullDescriptor,bda_range_ok?"true":"false",ok?"true":"false");
        any|=ok;
    }
    std::printf("]}\n");vkDestroyInstance(instance,nullptr);return any?0:1;
}
