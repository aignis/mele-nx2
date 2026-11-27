#include <vulkan/vulkan.h>
#include <cstdio>
#include <atomic>
#include <unistd.h>
#include <poll.h>
#include <cstdlib>
#include <cassert>
#include <thread>
#include <string>
#include <cstring>
#include <vector>
#define OK(x) assert((x)==VK_SUCCESS)
int main(){setbuf(stdout,nullptr);puts("start");
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_2;
 VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&app;
 VkInstance inst;OK(vkCreateInstance(&ii,nullptr,&inst));unsigned n=1;VkPhysicalDevice phy;OK(vkEnumeratePhysicalDevices(inst,&n,&phy));
 uint32_t count=0;vkGetPhysicalDeviceQueueFamilyProperties(phy,&count,nullptr);std::vector<VkQueueFamilyProperties> families(count);vkGetPhysicalDeviceQueueFamilyProperties(phy,&count,families.data());unsigned family=0;while(!(families[family].queueFlags&VK_QUEUE_GRAPHICS_BIT))++family;assert(families[family].timestampValidBits);
 float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
 VkPhysicalDeviceTimelineSemaphoreFeatures tf{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES};tf.timelineSemaphore=VK_TRUE;
 VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.pNext=&tf;di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;VkDevice dev;OK(vkCreateDevice(phy,&di,nullptr,&dev));VkQueue q;vkGetDeviceQueue(dev,family,0,&q);
 VkEvent events[2];VkEventCreateInfo ei{VK_STRUCTURE_TYPE_EVENT_CREATE_INFO};for(auto& e:events)OK(vkCreateEvent(dev,&ei,nullptr,&e));
 VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pi.queueFamilyIndex=family;VkCommandPool pool;OK(vkCreateCommandPool(dev,&pi,nullptr,&pool));VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ai.commandPool=pool;ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ai.commandBufferCount=2;VkCommandBuffer cmds[2];OK(vkAllocateCommandBuffers(dev,&ai,cmds));
 for(unsigned i=0;i<2;++i){VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};OK(vkBeginCommandBuffer(cmds[i],&bi));vkCmdSetEvent(cmds[i],events[i],VK_PIPELINE_STAGE_ALL_COMMANDS_BIT);OK(vkEndCommandBuffer(cmds[i]));}
 VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;OK(vkCreateFence(dev,&fi,nullptr,&fence));VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmds[0];OK(vkQueueSubmit(q,1,&si,fence));OK(vkWaitForFences(dev,1,&fence,VK_TRUE,10000000000ull));assert(vkGetEventStatus(dev,events[0])==VK_EVENT_SET);
 VkSemaphoreTypeCreateInfo type{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO};type.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE;VkSemaphoreCreateInfo sci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};sci.pNext=&type;VkSemaphore sem;OK(vkCreateSemaphore(dev,&sci,nullptr,&sem));uint64_t value=1;VkTimelineSemaphoreSubmitInfo tsi{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};tsi.waitSemaphoreValueCount=1;tsi.pWaitSemaphoreValues=&value;VkPipelineStageFlags stage=VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT;si.pNext=&tsi;si.waitSemaphoreCount=1;si.pWaitSemaphores=&sem;si.pWaitDstStageMask=&stage;si.pCommandBuffers=&cmds[1];OK(vkQueueSubmit(q,1,&si,VK_NULL_HANDLE));

 // External parent watches stdout and writes stdin to release B on timeout.
 // A separate host thread can release B even if vkGetEventStatus blocks.
 std::atomic<bool> timed_out{false};
 std::thread watchdog([&]{char c;assert(read(STDIN_FILENO,&c,1)==1);timed_out=(c!='R');VkSemaphoreSignalInfo sig{VK_STRUCTURE_TYPE_SEMAPHORE_SIGNAL_INFO};sig.semaphore=sem;sig.value=1;OK(vkSignalSemaphore(dev,&sig));});
 puts("B_BLOCKED");
 if(std::getenv("FORCE_WATCHDOG")){watchdog.join();OK(vkQueueWaitIdle(q));assert(timed_out.load());for(auto e:events)vkDestroyEvent(dev,e,nullptr);vkDestroySemaphore(dev,sem,nullptr);vkDestroyFence(dev,fence,nullptr);vkDestroyCommandPool(dev,pool,nullptr);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);puts("WATCHDOG_RELEASED_B");return 42;}
 for(unsigned i=0;i<1000;++i)assert(vkGetEventStatus(dev,events[1])==VK_EVENT_RESET);
 puts("B_RESET_OK");
 watchdog.join();assert(!timed_out.load());OK(vkQueueWaitIdle(q));assert(vkGetEventStatus(dev,events[1])==VK_EVENT_SET);puts("B_SET_OK");
 for(auto e:events)vkDestroyEvent(dev,e,nullptr);
 vkDestroySemaphore(dev,sem,nullptr);vkDestroyFence(dev,fence,nullptr);vkDestroyCommandPool(dev,pool,nullptr);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);puts("PASS");
}
