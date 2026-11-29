
#include "lift_overlay.h"
#include "t8_frame_profile.h"
#include <array>
#include <unordered_map>
#include <cassert>
#include <cstdio>
using VkQueryPool=unsigned;using VkDevice=unsigned;using VkCommandBuffer=unsigned;
constexpr unsigned VK_SUCCESS=0,VK_QUERY_RESULT_64_BIT=1,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT=1,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT=2;
unsigned begins,ends,reads,resets;bool ready=false;
struct Api {
 unsigned vkGetQueryPoolResults(unsigned,unsigned,unsigned,unsigned,size_t,uint64_t*v,size_t,unsigned){++reads;v[0]=10;v[1]=30;return VK_SUCCESS;}
 void vkCmdResetQueryPool(unsigned,unsigned,unsigned,unsigned){++resets;}
 void vkCmdWriteTimestamp(unsigned,unsigned stage,unsigned,unsigned){if(stage==1)++begins;else ++ends;}
} VULKAN_HPP_DEFAULT_DISPATCHER;
struct Semaphore {bool IsFree(uint64_t){return ready;}} semaphore;
struct Scheduler {Semaphore*GetMasterSemaphore(){return &semaphore;}unsigned CommandBuffer(){return 1;}};
