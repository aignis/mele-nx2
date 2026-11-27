// SPDX-License-Identifier: GPL-2.0-or-later
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#include <vulkan/vulkan.hpp>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
#include "t514_device_fault.h"
#include <cassert>
#include <fstream>
#include <iterator>
#include <cstring>
static VKAPI_ATTR VkResult VKAPI_CALL Fault(VkDevice, VkDeviceFaultCountsEXT* c, VkDeviceFaultInfoEXT* i) {
 if(!i) { c->addressInfoCount=1; c->vendorInfoCount=1; return VK_SUCCESS; }
 strcpy(i->description,"injected GPU page fault");
 i->pAddressInfos[0]={VK_DEVICE_FAULT_ADDRESS_TYPE_READ_INVALID_EXT,0x12340000,4096};
 strcpy(i->pVendorInfos[0].description,"injected vendor");
 return VK_SUCCESS;
}
static unsigned checkpoints{};
static VKAPI_ATTR void VKAPI_CALL SetCheckpoint(VkCommandBuffer,const void* marker) {
 assert(marker==T514::checkpoint); ++checkpoints;
}
static VKAPI_ATTR void VKAPI_CALL GetCheckpoint(VkQueue,uint32_t* count,VkCheckpointDataNV* data) {
 assert(*count>=1); *count=1;
 data[0].stage=VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT; data[0].pCheckpointMarker=(void*)T514::checkpoint;
}
int main() {
 unlink("t8-fatal.log");
 T514::DeviceLost({}, {}, "unsupported");
 T514::fault_enabled=true;
 T514::checkpoints_enabled=true;
 VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdSetCheckpointNV=SetCheckpoint;
 VULKAN_HPP_DEFAULT_DISPATCHER.vkGetQueueCheckpointDataNV=GetCheckpoint;
 T514::Checkpoint({}); assert(checkpoints==1);
 VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceFaultInfoEXT=Fault;
 T8::Diag::options[T8_DIAG_EOP]=T8_EOP_FINISH;
 T8::Diag::options[T8_DIAG_HASH]=T8_HASH_FULL;
 T514::DeviceLost({}, {}, "injected");
 std::ifstream file("t8-fatal.log");
 std::string s((std::istreambuf_iterator<char>(file)),{});
 assert(s.find("fault=0")!=std::string::npos);
 assert(s.find("EOP=1 Hash=1")!=std::string::npos);
 assert(s.find("VA=0x12340000")!=std::string::npos);
 assert(s.find("injected GPU page fault")!=std::string::npos);
 assert(s.find("checkpoint stage=")!=std::string::npos);
 unlink("t8-fatal.log");
}
