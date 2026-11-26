#include <cstdlib>
#include <cstring>
#include "../../renderer/switch_videocore/diagnostics/t8_oom_diag.cpp"
extern "C" uint64_t t8_oom_test_tick(void){return 123;}
extern "C" uint64_t t8_oom_test_tick_freq(void){return 1000;}
extern "C" void vmaGetPhysicalDeviceProperties(VmaAllocator,const VkPhysicalDeviceProperties**){std::abort();}
extern "C" void vmaGetMemoryProperties(VmaAllocator,const VkPhysicalDeviceMemoryProperties**){std::abort();}
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics*){std::abort();}
extern "C" void vmaGetHeapBudgets(VmaAllocator,VmaBudget*){std::abort();}
void assert_fail_impl();
extern "C" void t149_vulkan_failure(){
 busy=1;fd=-1; // the actual OOM diagnostic lock occupied AND reporting disabled
 VkBufferCreateInfo buffer{};buffer.size=20955136;
 VmaAllocationCreateInfo info{};info.memoryTypeBits=7;
 t8_oom_report(reinterpret_cast<VmaAllocator>(1),&buffer,&info,VK_ERROR_OUT_OF_DEVICE_MEMORY);
 assert_fail_impl();
}
