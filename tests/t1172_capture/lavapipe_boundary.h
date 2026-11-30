// Test-only Instance adapter: real Vulkan handles, no emulated timeline or resources.
#pragma once
#include "video_core/renderer_vulkan/vk_common.h"
#include <cstdio>
#include <cstdlib>
extern "C" void t33_submit(uint64_t,unsigned);
extern "C" void t33_fatal(const char*,int32_t);
namespace Vulkan {
class Instance {
public:
 vk::PhysicalDevice physical; vk::Device device; vk::Queue queue; uint32_t family;
 auto GetPhysicalDevice() const{return physical;} auto GetDevice()const{return device;}
 auto GetGraphicsQueue()const{return queue;} auto GetGraphicsQueueFamilyIndex()const{return family;}
 bool IsDepthBoundsSupported()const{return false;}
 bool IsDynamicColorWriteMaskSupported()const{return false;}
 bool IsAttachmentFeedbackLoopLayoutSupported()const{return false;}
};
inline void Check(vk::Result r){if(r!=vk::Result::eSuccess)std::abort();}
template<class... A> void SetObjectName(A&&...) {} // Debug labels only.
}
