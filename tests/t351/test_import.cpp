#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#define VULKAN_HPP_NO_CONSTRUCTORS
#include <dlfcn.h>
#include <vulkan/vulkan.hpp>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
#include "t351_host_import.h"
#include <cassert>
#include <cstdlib>
int main(){
 auto lib=dlopen("libvulkan.so.1",RTLD_NOW);assert(lib);auto gp=reinterpret_cast<PFN_vkGetInstanceProcAddr>(dlsym(lib,"vkGetInstanceProcAddr"));assert(gp);VULKAN_HPP_DEFAULT_DISPATCHER.init(gp);
 vk::ApplicationInfo app{.apiVersion=VK_API_VERSION_1_3};vk::InstanceCreateInfo ci{.pApplicationInfo=&app};auto instance=vk::createInstanceUnique(ci);VULKAN_HPP_DEFAULT_DISPATCHER.init(*instance);
 auto physical=instance->enumeratePhysicalDevices().at(0);auto available=physical.enumerateDeviceExtensionProperties();bool found=false;for(auto &e:available)if(std::string(e.extensionName)==VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME)found=true;assert(found);
 auto q=physical.getQueueFamilyProperties();uint32_t qi=0;while(qi<q.size()&&!(q[qi].queueFlags&vk::QueueFlagBits::eGraphics))++qi;assert(qi<q.size());float priority=1;
 vk::DeviceQueueCreateInfo queue{.queueFamilyIndex=qi,.queueCount=1,.pQueuePriorities=&priority};const char* exts[]={VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME};vk::PhysicalDeviceBufferDeviceAddressFeatures bda{.bufferDeviceAddress=VK_TRUE};vk::DeviceCreateInfo dc{.pNext=&bda,.queueCreateInfoCount=1,.pQueueCreateInfos=&queue,.enabledExtensionCount=1,.ppEnabledExtensionNames=exts};auto device=physical.createDeviceUnique(dc);VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);
 VkPhysicalDeviceMaintenance3Properties m3{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_3_PROPERTIES};VkPhysicalDeviceMaintenance4Properties m4{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_4_PROPERTIES,&m3};VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT,&m4};VkPhysicalDeviceProperties2 pp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,&hp};VULKAN_HPP_DEFAULT_DISPATCHER.vkGetPhysicalDeviceProperties2(static_cast<VkPhysicalDevice>(physical),&pp);fprintf(stderr,"maxBuffer=%llu maxAllocation=%llu align=%llu atom=%llu\n",(unsigned long long)m4.maxBufferSize,(unsigned long long)m3.maxMemoryAllocationSize,(unsigned long long)hp.minImportedHostPointerAlignment,(unsigned long long)pp.properties.limits.nonCoherentAtomSize);
 size_t n=4*1024*1024;void* host=std::aligned_alloc(65536,n);assert(host);std::memset(host,0,n);
 assert(!T351::Create(static_cast<VkPhysicalDevice>(physical),static_cast<VkDevice>(*device),nullptr,n,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT));
 assert(T351::Create(static_cast<VkPhysicalDevice>(physical),static_cast<VkDevice>(*device),host,n,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT));
 std::vector<T351::Range> flushed;
 assert(T351::QueueFlush(65,20) && T351::QueueFlush(120,40) && T351::QueueFlush(4096,64));
 assert(T351::FlushPending(flushed) && T351::pending_ranges.empty());T351::Submitted();assert(T351::pending_ranges.empty());
 assert(T351::imported.buffer && T351::Sync(65,200,true)&&T351::Sync(65,200,false));assert(!T351::Sync(n-10,20,true));
 VkBufferDeviceAddressInfo bi{VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO,nullptr,T351::imported.buffer};assert(VULKAN_HPP_DEFAULT_DISPATCHER.vkGetBufferDeviceAddress(static_cast<VkDevice>(*device),&bi)!=0);
 auto &v=VULKAN_HPP_DEFAULT_DISPATCHER;VkDevice raw=static_cast<VkDevice>(*device);
 VkCommandPoolCreateInfo pci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,nullptr,0,qi};VkCommandPool pool{};assert(v.vkCreateCommandPool(raw,&pci,nullptr,&pool)==VK_SUCCESS);
 VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,nullptr,pool,VK_COMMAND_BUFFER_LEVEL_PRIMARY,1};VkCommandBuffer cmd{};assert(v.vkAllocateCommandBuffers(raw,&cai,&cmd)==VK_SUCCESS);
 VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};assert(v.vkBeginCommandBuffer(cmd,&begin)==VK_SUCCESS);v.vkCmdFillBuffer(cmd,T351::imported.buffer,0x140,4,0x7abcef12);
 VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER,nullptr,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT};v.vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,nullptr,0,nullptr);assert(v.vkEndCommandBuffer(cmd)==VK_SUCCESS);
 VkQueue gpu{};v.vkGetDeviceQueue(raw,qi,0,&gpu);VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};submit.commandBufferCount=1;submit.pCommandBuffers=&cmd;assert(v.vkQueueSubmit(gpu,1,&submit,VK_NULL_HANDLE)==VK_SUCCESS);assert(v.vkQueueWaitIdle(gpu)==VK_SUCCESS);
 assert(T351::Sync(0x140,4,false));assert(*reinterpret_cast<uint32_t*>(static_cast<char*>(host)+0x140)==0x7abcef12);v.vkDestroyCommandPool(raw,pool,nullptr);
 T351::Destroy();std::free(host);
}
