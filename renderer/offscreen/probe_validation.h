#pragma once
// Optional diagnostic layer for the standalone probes; never required by the Switch build.
#include "video_core/renderer_vulkan/vk_common.h"
#include <atomic>
#include <cstdio>
#include <stdexcept>
inline std::atomic<unsigned> e3_validation_errors{0};
inline VKAPI_ATTR VkBool32 VKAPI_CALL E3ValidationCallback(vk::DebugUtilsMessageSeverityFlagBitsEXT severity,vk::DebugUtilsMessageTypeFlagsEXT,const vk::DebugUtilsMessengerCallbackDataEXT* data,void*) {
 if(severity==vk::DebugUtilsMessageSeverityFlagBitsEXT::eError)++e3_validation_errors;
 fprintf(stderr,"E3_VULKAN_VALIDATION severity=%u %s\n",unsigned(severity),data&&data->pMessage?data->pMessage:"");return VK_FALSE;
}
inline vk::UniqueDebugUtilsMessengerEXT E3CreateValidation(vk::Instance instance,bool enabled){
 if(!enabled)return {};
 const vk::DebugUtilsMessengerCreateInfoEXT ci{.messageSeverity=vk::DebugUtilsMessageSeverityFlagBitsEXT::eWarning|vk::DebugUtilsMessageSeverityFlagBitsEXT::eError,.messageType=vk::DebugUtilsMessageTypeFlagBitsEXT::eGeneral|vk::DebugUtilsMessageTypeFlagBitsEXT::eValidation|vk::DebugUtilsMessageTypeFlagBitsEXT::ePerformance,.pfnUserCallback=E3ValidationCallback};
 auto made=instance.createDebugUtilsMessengerEXTUnique(ci);if(made.result!=vk::Result::eSuccess)throw std::runtime_error("validation messenger creation");return std::move(made.value);
}
inline void E3CheckValidation(bool enabled){printf("VALIDATION enabled=%u errors=%u\n",unsigned(enabled),e3_validation_errors.load());if(e3_validation_errors.load())throw std::runtime_error("Vulkan validation errors");}
