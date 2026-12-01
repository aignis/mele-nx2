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
 VkExtensionProperties ext[1024]{};char path[256]{};
 Outcome Return(int code,const char* what,int raw=0){return {code,what,"backend",raw,errno};}
 Outcome Marker() override {
  return ReadMarker("sdmc:/switch/me1-cpu-memory-probe.cfg");
 }
 Outcome Step(unsigned step) override {
  auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;VkResult rc=VK_SUCCESS;errno=0;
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
 void Debug(const char* line) override {svcOutputDebugString(line,strlen(line));svcOutputDebugString("\n",1);}
 void Cleanup(Journal& j) override {
  auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;
  if(device){Record(j,*this,"BEFORE",{0,"destroy device","destroy_device"},false);errno=0;d.vkDestroyDevice(device,nullptr);int error=errno;device={};Record(j,*this,"AFTER",{0,"vkDestroyDevice returned (void)","destroy_device",0,error},false);}
  if(instance){Record(j,*this,"BEFORE",{0,"destroy instance","destroy_instance"},false);errno=0;d.vkDestroyInstance(instance,nullptr);int error=errno;instance={};Record(j,*this,"AFTER",{0,"vkDestroyInstance returned (void)","destroy_instance",0,error},false);}
 }
 struct Console final:Display {
  PadState pad{};const char* results;
  explicit Console(const char* p):results(p){}
  bool Init() override {PrintConsole* c=consoleInit(nullptr);if(!c||!c->consoleInitialised)return false;padConfigureInput(1,HidNpadStyleSet_NpadStandard);padInitializeDefault(&pad);return true;}
  void Text(Outcome r,const char* journal) override {printf("CPU132 selfcheck\ncode=%d stage=%s raw=%ld errno=%d\n%s\njournal: %s\nresults: %s\nRelease buttons, then press + to exit.\n",r.code,r.stage,r.raw,r.error,r.reason,journal,results);}
  void Frame() override {consoleUpdate(nullptr);svcSleepThread(1000000000ll/60);}
  bool Active() override {return appletMainLoop();}
  unsigned Buttons() override {padUpdate(&pad);auto buttons=padGetButtons(&pad);return (buttons&HidNpadButton_Plus?1u:0u)|(buttons&~HidNpadButton_Plus?2u:0u);}
  void Close() override {consoleExit(nullptr);}
 };
 Outcome Show(Outcome r,Journal& j,const char* journal) override {Console screen(path);return Present(r,j,*this,screen,journal);}

};
int main(){
 char path[256];snprintf(path,sizeof path,"sdmc:/switch/cpu132-start-%llu.log",(unsigned long long)armGetSystemTick());
 Journal journal(path); // First SD action. START is fsynced before constructing Vulkan backend.
 SwitchBackend backend;
 return Execute(journal,backend,path).code;
}
