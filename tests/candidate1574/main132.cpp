// SPDX-License-Identifier: GPL-2.0-or-later
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#include <vulkan/vulkan.hpp>
#include <switch.h>
#include <thread>
#include <chrono>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <sys/stat.h>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
extern "C" int lift_cpu_memory_probe132(VkPhysicalDevice,VkDevice,const char*);
int main(){
 // libnx standard startup mounts sdmc. Explicit opt-in; absence/malformed is OFF.
 FILE* cfg=fopen("sdmc:/switch/me1-cpu-memory-probe.cfg","rb");
 bool on=false;if(cfg){char b[4]{};auto n=fread(b,1,sizeof b,cfg);on=n==2 && b[0]=='1' && b[1]=='\n' && !ferror(cfg);fclose(cfg);}if(!on)return 0;
 std::thread([]{std::this_thread::sleep_for(std::chrono::seconds(55));std::_Exit(124);}).detach();
 auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;d.init(vkGetInstanceProcAddr);
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO,nullptr,"CPU memory probe 132",132,"standalone",1,VK_API_VERSION_1_1};
 VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,nullptr,0,&app};VkInstance instance{};
 if(d.vkCreateInstance(&ci,nullptr,&instance)!=VK_SUCCESS)return 10;d.init(vk::Instance(instance));
 uint32_t count=0;if(d.vkEnumeratePhysicalDevices(instance,&count,nullptr)!=VK_SUCCESS || !count || count>16)return 11;
 VkPhysicalDevice physical[16]{};if(d.vkEnumeratePhysicalDevices(instance,&count,physical)!=VK_SUCCESS)return 12;
 uint32_t queues=0;d.vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,nullptr);if(!queues||queues>64)return 13;
 VkQueueFamilyProperties q[64]{};d.vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,q);uint32_t family=0;while(family<queues&&!q[family].queueCount)++family;if(family==queues)return 14;
 uint32_t extn=0;if(d.vkEnumerateDeviceExtensionProperties(physical[0],nullptr,&extn,nullptr)!=VK_SUCCESS || extn>1024)return 15;
 VkExtensionProperties ext[1024]{};if(d.vkEnumerateDeviceExtensionProperties(physical[0],nullptr,&extn,ext)!=VK_SUCCESS)return 16;
 const char* enable=VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME;bool host=false;for(uint32_t i=0;i<extn;++i)host|=strcmp(ext[i].extensionName,enable)==0;
 float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,nullptr,0,family,1,&priority};
 VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,nullptr,0,1,&qi,0,nullptr,host?1u:0u,host?&enable:nullptr};VkDevice device{};
 if(d.vkCreateDevice(physical[0],&dc,nullptr,&device)!=VK_SUCCESS)return 17;d.init(vk::Device(device));
 mkdir("sdmc:/switch/cpu132",0777);char path[256];snprintf(path,sizeof path,"sdmc:/switch/cpu132/run-%llu.log",(unsigned long long)armGetSystemTick());
 int rc=lift_cpu_memory_probe132(physical[0],device,path);
 // No GPU work submitted. Probe has released its allocations. Process exits immediately.
 return rc;
}
