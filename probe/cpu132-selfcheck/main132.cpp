// SPDX-License-Identifier: GPL-2.0-or-later
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#include <vulkan/vulkan.hpp>
#include <switch.h>
#include <sys/stat.h>
#include "workflow.h"
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
extern "C" int lift_cpu_memory_probe132(VkPhysicalDevice,VkDevice,const char*);
using namespace Selfcheck132;
struct SwitchBackend final:Backend {
 VkInstance instance{};VkDevice device{};VkPhysicalDevice physical[16]{};
 uint32_t count=0,queues=0,family=0,extn=0;VkQueueFamilyProperties q[64]{};
 VkExtensionProperties ext[1024]{};char detail[160]{};char path[256]{};
 Outcome Return(int code,const char* what,int raw=0){snprintf(detail,sizeof detail,"%s raw=%d",what,raw);return {code,detail};}
 Outcome Marker() override {
  return ReadMarker("sdmc:/switch/me1-cpu-memory-probe.cfg");
 }
 Outcome Step(unsigned step) override {
  auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;VkResult rc=VK_SUCCESS;
  switch(step){
  case 0:{d.init(vkGetInstanceProcAddr);VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO,nullptr,"CPU memory probe selfcheck",132,"standalone",1,VK_API_VERSION_1_1};VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,nullptr,0,&app};rc=d.vkCreateInstance(&ci,nullptr,&instance);if(rc==VK_SUCCESS)d.init(vk::Instance(instance));return Return(rc==VK_SUCCESS?0:10,"vkCreateInstance",rc);}
  case 1:rc=d.vkEnumeratePhysicalDevices(instance,&count,nullptr);return Return(rc==VK_SUCCESS&&count&&count<=16?0:11,"device_count",rc);
  case 2:rc=d.vkEnumeratePhysicalDevices(instance,&count,physical);return Return(rc==VK_SUCCESS?0:12,"enumerate_devices",rc);
  case 3:d.vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,nullptr);return Return(queues&&queues<=64?0:13,"queue_count",queues);
  case 4:d.vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,q);while(family<queues&&!q[family].queueCount)++family;return Return(family<queues?0:14,"queue_family",family);
  case 5:rc=d.vkEnumerateDeviceExtensionProperties(physical[0],nullptr,&extn,nullptr);return Return(rc==VK_SUCCESS&&extn<=1024?0:15,"extension_count",rc);
  case 6:rc=d.vkEnumerateDeviceExtensionProperties(physical[0],nullptr,&extn,ext);return Return(rc==VK_SUCCESS?0:16,"enumerate_extensions",rc);
  case 7:{const char* enable=VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME;bool host=false;for(uint32_t i=0;i<extn;++i)host|=strcmp(ext[i].extensionName,enable)==0;float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,nullptr,0,family,1,&priority};VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,nullptr,0,1,&qi,0,nullptr,host?1u:0u,host?&enable:nullptr};rc=d.vkCreateDevice(physical[0],&dc,nullptr,&device);if(rc==VK_SUCCESS)d.init(vk::Device(device));return Return(rc==VK_SUCCESS?0:17,"vkCreateDevice",rc);}
  case 8:if(mkdir("sdmc:/switch/cpu132",0777)&&errno!=EEXIST)return Return(2,"mkdir results errno",errno);snprintf(path,sizeof path,"sdmc:/switch/cpu132/run-%llu.log",(unsigned long long)armGetSystemTick());return {0,"results directory ready"};
  case 9:{int code=lift_cpu_memory_probe132(physical[0],device,path);return Return(code,"measurement return",code);}
  }
  return {3,"invalid stage"};
 }
 void Cleanup(Journal& j) override {
  auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;
  if(device){j.Put("BEFORE destroy_device");d.vkDestroyDevice(device,nullptr);device={};j.Put("AFTER destroy_device");}
  if(instance){j.Put("BEFORE destroy_instance");d.vkDestroyInstance(instance,nullptr);instance={};j.Put("AFTER destroy_instance");}
 }
 void Show(Outcome r,const char* journal) override {
  consoleInit(nullptr);padConfigureInput(1,HidNpadStyleSet_NpadStandard);PadState pad;padInitializeDefault(&pad);
  printf("CPU132 selfcheck\ncode=%d\n%s\njournal: %s\nresults: %s\nRelease buttons, then press + to exit.\n",r.code,r.reason,journal,path);
  bool released=false;
  while(appletMainLoop()) {padUpdate(&pad);if(!padGetButtons(&pad))released=true;if(released&&(padGetButtonsDown(&pad)&HidNpadButton_Plus))break;consoleUpdate(nullptr);svcSleepThread(1000000000ll/60);}
  consoleExit(nullptr);
 }
};
int main(){
 char path[256];snprintf(path,sizeof path,"sdmc:/switch/cpu132-start-%llu.log",(unsigned long long)armGetSystemTick());
 Journal journal(path); // First SD action. START is fsynced before constructing Vulkan backend.
 SwitchBackend backend;
 return Execute(journal,backend,path).code;
}
