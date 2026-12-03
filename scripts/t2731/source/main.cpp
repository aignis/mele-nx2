// SPDX-License-Identifier: GPL-2.0-or-later
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#include <vulkan/vulkan.hpp>
#include <switch.h>
#include <sys/stat.h>
#include "workflow.h"
#include <atomic>
static std::atomic<bool> measured{false};
static char watchdog_path[256];
static void watchdog(void*){
 for(int i=0;i<500&&!measured.load();++i)svcSleepThread(100000000);
 if(!measured.load()){Selfcheck132::Journal timeout(watchdog_path);timeout.Put("T2731 GPU timestamps ERROR watchdog 50s driver call or cleanup blocked; process exit; no compatibility verdict");svcOutputDebugString("T2731 GPU timestamps watchdog TIMEOUT",21);svcExitProcess();}
}
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
extern "C" bool timestamp_pending_ticket();
extern "C" int timestamp_probe(VkPhysicalDevice,VkDevice,uint32_t,const char*);
using namespace Selfcheck132;
struct SwitchBackend final:Backend {
 VkInstance instance{};VkDevice device{};VkPhysicalDevice physical[16]{};
 uint32_t count=0,queues=0,family=0,extn=0;VkQueueFamilyProperties q[64]{};
 VkExtensionProperties ext[1024]{};char path[256]{};
 Outcome Return(int code,const char* what,int raw=0){return {code,what,"backend",raw,errno};}
 Outcome Marker() override {
  return ReadMarker("sdmc:/switch/me1-gpu-timestamp.cfg");
 }
 Outcome Step(unsigned step) override {
  auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;VkResult rc=VK_SUCCESS;errno=0;
  switch(step){
  case 0:{d.init(vkGetInstanceProcAddr);VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO,nullptr,"T2731 GPU timestamps Vulkan timestamp GPU copy",132,"standalone",1,VK_API_VERSION_1_1};VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,nullptr,0,&app};rc=d.vkCreateInstance(&ci,nullptr,&instance);if(rc==VK_SUCCESS)d.init(vk::Instance(instance));return Return(rc==VK_SUCCESS?0:10,"vkCreateInstance",rc);}
  case 1:rc=d.vkEnumeratePhysicalDevices(instance,&count,nullptr);return Return(rc==VK_SUCCESS&&count&&count<=16?0:11,"device_count",rc);
  case 2:rc=d.vkEnumeratePhysicalDevices(instance,&count,physical);return Return(rc==VK_SUCCESS?0:12,"enumerate_devices",rc);
  case 3:d.vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,nullptr);return Return(queues&&queues<=64?0:13,"queue_count",queues);
  case 4:d.vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,q);while(family<queues&&(!q[family].queueCount || !q[family].timestampValidBits || !(q[family].queueFlags & (VK_QUEUE_GRAPHICS_BIT|VK_QUEUE_COMPUTE_BIT))))++family;return Return(family<queues?0:14,"queue_family",family);
  case 5:rc=d.vkEnumerateDeviceExtensionProperties(physical[0],nullptr,&extn,nullptr);return Return(rc==VK_SUCCESS&&extn<=1024?0:15,"extension_count",rc);
  case 6:rc=d.vkEnumerateDeviceExtensionProperties(physical[0],nullptr,&extn,ext);return Return(rc==VK_SUCCESS?0:16,"enumerate_extensions",rc);
  case 7:{
   const char* enable[]={VK_EXT_EXTERNAL_MEMORY_HOST_EXTENSION_NAME,VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME};
   bool host=false,bda=false;for(uint32_t i=0;i<extn;++i){host|=strcmp(ext[i].extensionName,enable[0])==0;bda|=strcmp(ext[i].extensionName,enable[1])==0;}
   if(!host||!bda)return Return(17,"required host/BDA extension absent");
   VkPhysicalDeviceBufferDeviceAddressFeatures features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_BUFFER_DEVICE_ADDRESS_FEATURES};
   VkPhysicalDeviceFeatures2 f{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,&features};d.vkGetPhysicalDeviceFeatures2(physical[0],&f);
   if(!features.bufferDeviceAddress)return Return(17,"bufferDeviceAddress feature absent");
   features.bufferDeviceAddressCaptureReplay=VK_FALSE;features.bufferDeviceAddressMultiDevice=VK_FALSE;
   float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,nullptr,0,family,1,&priority};
   VkDeviceCreateInfo dc{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,&features,0,1,&qi,0,nullptr,2,enable};
   rc=d.vkCreateDevice(physical[0],&dc,nullptr,&device);if(rc==VK_SUCCESS)d.init(vk::Device(device));return Return(rc==VK_SUCCESS?0:17,"vkCreateDevice",rc);}
  case 8:if(mkdir("sdmc:/switch/gpu-timestamp",0777)&&errno!=EEXIST)return Return(2,"mkdir results errno",errno);snprintf(path,sizeof path,"sdmc:/switch/gpu-timestamp/run-%llu.log",(unsigned long long)armGetSystemTick());return {0,"results directory ready"};
  case 9:{int code=timestamp_probe(physical[0],device,family,path);return Return(code,"measurement return",code);}
  }
  return {3,"invalid stage"};
 }
 void Debug(const char* line) override {svcOutputDebugString(line,strlen(line));svcOutputDebugString("\n",1);}
 void Cleanup(Journal& j) override {
  if(timestamp_pending_ticket()){j.Put("T2731 unresolved GPU ticket: retain resources/device; process exit after persisted error and display");return;}
  auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;
  if(device){Record(j,*this,"BEFORE",{0,"destroy device","destroy_device"},false);errno=0;d.vkDestroyDevice(device,nullptr);int error=errno;device={};Record(j,*this,"AFTER",{0,"vkDestroyDevice returned (void)","destroy_device",0,error},false);}
  if(instance){Record(j,*this,"BEFORE",{0,"destroy instance","destroy_instance"},false);errno=0;d.vkDestroyInstance(instance,nullptr);int error=errno;instance={};Record(j,*this,"AFTER",{0,"vkDestroyInstance returned (void)","destroy_instance",0,error},false);}
 }
 struct Console final:Display {
  PadState pad{};const char* results;bool interactive;
  Console(const char* p,bool i):results(p),interactive(i){}
  bool Init() override {PrintConsole* c=consoleInit(nullptr);if(!c||!c->consoleInitialised)return false;padConfigureInput(1,HidNpadStyleSet_NpadStandard);padInitializeDefault(&pad);return true;}
  void Text(Outcome r,const char* journal) override {printf("T2731 GPU timestamps selfcheck\ncode=%d stage=%s raw=%ld errno=%d\n%s\njournal: %s\nresults: %s\n%s\n",r.code,r.stage,r.raw,r.error,r.reason,journal,results,interactive?"Release buttons, then press + to exit.":"Automatic mode: saved result, exiting.");}
  void Frame() override {consoleUpdate(nullptr);svcSleepThread(1000000000ll/60);}
  bool Active() override {return appletMainLoop();}
  unsigned Buttons() override {padUpdate(&pad);auto buttons=padGetButtons(&pad);return (buttons&HidNpadButton_Plus?1u:0u)|(buttons&~HidNpadButton_Plus?2u:0u);}
  void Close() override {consoleExit(nullptr);}
 };
 Outcome Show(Outcome r,Journal& j,const char* journal) override {
  Record(j,*this,"MODE",{0,"automatic only; result persisted then exit","output_mode"});
  Console screen(path,false);return Present(r,j,*this,screen,journal,false);
 }

};
int main(){
 char path[256];snprintf(path,sizeof path,"sdmc:/switch/gpu-timestamp-start-%llu.log",(unsigned long long)armGetSystemTick());
 Journal journal(path); // First SD action. START is fsynced before constructing Vulkan backend.
 snprintf(watchdog_path,sizeof watchdog_path,"sdmc:/switch/gpu-timestamp-timeout-%llu.log",(unsigned long long)armGetSystemTick());
 Thread timer{};alignas(4096) static unsigned char timer_stack[16384];
 Result tr=threadCreate(&timer,watchdog,nullptr,timer_stack,sizeof timer_stack,0x2b,-2);
 if(R_SUCCEEDED(tr))tr=threadStart(&timer);
 SwitchBackend backend;
 if(R_FAILED(tr)){journal.Put("ERROR watchdog unavailable; probe refused");backend.Show({5,"watchdog unavailable; probe refused","watchdog",long(tr),errno},journal,path);return 5;}
 int result=Execute(journal,backend,path).code;measured.store(true);threadWaitForExit(&timer);threadClose(&timer);if(timestamp_pending_ticket())svcExitProcess();return result;
}
