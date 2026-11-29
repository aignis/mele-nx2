#pragma once
#include <vulkan/vulkan.h>
namespace SlmTrial {
void Freeze();
[[noreturn]] void Reject(const char* reason,int code);
void Run(VkInstance instance,VkPhysicalDevice phys,VkDevice device,VkQueue queue,uint32_t family);
}
