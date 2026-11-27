#include "t577_progress.h"
#include <cassert>
#include <thread>
#include <string>
#include <cstring>
#include <vector>
#include <unistd.h>
#include <memory>
#define OK(x) assert((x)==VK_SUCCESS)
int main(){setbuf(stdout,nullptr);puts("start");
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_2;
 VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&app;
 VkInstance inst;OK(vkCreateInstance(&ii,nullptr,&inst));unsigned n=1;VkPhysicalDevice phy;OK(vkEnumeratePhysicalDevices(inst,&n,&phy));
 uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(phy,&count,nullptr);std::vector<VkQueueFamilyProperties> families(count);vkGetPhysicalDeviceQueueFamilyProperties(phy,&count,families.data());unsigned family=0;while(!(families[family].queueFlags&VK_QUEUE_GRAPHICS_BIT))++family;assert(families[family].timestampValidBits);
 float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
 VkPhysicalDeviceTimelineSemaphoreFeatures tf{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES};tf.timelineSemaphore=VK_TRUE;
 VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.pNext=&tf;di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;VkDevice dev;OK(vkCreateDevice(phy,&di,nullptr,&dev));VkQueue q;vkGetDeviceQueue(dev,family,0,&q);
 auto& w=T577::windows[0];assert(w.Init(dev,1,vkCreateEvent));VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pi.queueFamilyIndex=family;VkCommandPool pool;OK(vkCreateCommandPool(dev,&pi,nullptr,&pool));VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ai.commandPool=pool;ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ai.commandBufferCount=2;VkCommandBuffer cmds[2];OK(vkAllocateCommandBuffers(dev,&ai,cmds));
 for(unsigned i=0;i<2;++i){VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};OK(vkBeginCommandBuffer(cmds[i],&bi));w.Mark(cmds[i],i+1,0x100+i,0,vkCmdSetEvent);if(i==1){for(unsigned j=2;j<=T577::Capacity;++j)w.Mark(cmds[i],2,0x101,0,vkCmdSetEvent);assert(w.saturated.load()==1);}OK(vkEndCommandBuffer(cmds[i]));}
 VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;OK(vkCreateFence(dev,&fi,nullptr,&fence));VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmds[0];OK(vkQueueSubmit(q,1,&si,fence));OK(vkWaitForFences(dev,1,&fence,VK_TRUE,10000000000ull));w.submitted=1;puts("A fence done");w.Poll(vkGetEventStatus);assert((w.latest.load()==1));
 VkSemaphoreTypeCreateInfo type{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO};type.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE;VkSemaphoreCreateInfo sci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};sci.pNext=&type;VkSemaphore sem;OK(vkCreateSemaphore(dev,&sci,nullptr,&sem));uint64_t value=1;VkTimelineSemaphoreSubmitInfo tsi{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};tsi.waitSemaphoreValueCount=1;tsi.pWaitSemaphoreValues=&value;VkPipelineStageFlags stage=VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT;si.pNext=&tsi;si.waitSemaphoreCount=1;si.pWaitSemaphores=&sem;si.pWaitDstStageMask=&stage;si.pCommandBuffers=&cmds[1];OK(vkQueueSubmit(q,1,&si,VK_NULL_HANDLE));
 auto dump=[&](){std::string s;w.Dump([&](const char* p,int n){s.append(p,n);});return s;};
 std::atomic<bool> timed_out{false};std::thread watchdog([&]{char c;assert(read(STDIN_FILENO,&c,1)==1);timed_out=(c!='R');VkSemaphoreSignalInfo sig{VK_STRUCTURE_TYPE_SEMAPHORE_SIGNAL_INFO};sig.semaphore=sem;sig.value=1;OK(vkSignalSemaphore(dev,&sig));});puts("B_BLOCKED");
 w.submitted=w.used;for(int i=0;i<1000;++i)w.Poll(vkGetEventStatus);assert(dump().find("submit=1 id=1")!=std::string::npos);puts("B_RESET_OK");
 std::atomic<bool> stop{false};std::thread reader([&]{while(!stop.load()){auto s=dump();assert(s.find("lower_bound=1")!=s.npos);}});
 watchdog.join();assert(!timed_out.load());OK(vkQueueWaitIdle(q));for(unsigned i=0;i<T577::Capacity/T577::PollBudget+1;++i)w.Poll(vkGetEventStatus);stop=true;reader.join();assert(dump().find("submit=2 id=4096")!=std::string::npos);puts("B_SET_OK");
 // Force fatal between a successful driver observation and CPU publication.
 auto race=std::make_unique<T577::Window>();race->enabled=true;race->submitted=2;
 race->rows[0]={9,1,1,1,0,1};race->rows[1]={9,2,2,2,0,0};race->observed[0]=true;race->latest.store(1);
 static std::atomic<bool> entered{false},release{false};
 std::thread producer([&]{race->Poll(+[](VkDevice,VkEvent)->VkResult{entered=true;while(!release.load())std::this_thread::yield();return VK_EVENT_SET;});});
 while(!entered.load())std::this_thread::yield();race->Freeze();release=true;producer.join();assert((race->latest.load()&~T577::Frozen)==1);puts("concurrent fatal preserves previous observation PASS");
 // Fatal dumps retain the last publication and never call the GPU, even after destruction.
 T577::Freeze();auto frozen=w.latest.load();w.Poll(+[](VkDevice,VkEvent)->VkResult{assert(false);return VK_ERROR_DEVICE_LOST;});assert(w.latest.load()==frozen);w.Destroy(vkDestroyEvent);assert(dump().find("submit=2 id=4096")!=std::string::npos);puts(dump().c_str());
 vkDestroySemaphore(dev,sem,nullptr);vkDestroyFence(dev,fence,nullptr);vkDestroyCommandPool(dev,pool,nullptr);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);puts("PASS");
}
