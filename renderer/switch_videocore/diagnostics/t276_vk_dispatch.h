#pragma once
#include "video_core/renderer_vulkan/vk_common.h"
#include "t276_memory_scope.h"
namespace T276 {
inline PFN_vkCreateShaderModule shader_real;
inline PFN_vkCreateGraphicsPipelines graphics_real;
inline PFN_vkCreateComputePipelines compute_real;
inline VKAPI_ATTR VkResult VKAPI_CALL Shader(VkDevice d,const VkShaderModuleCreateInfo*c,const VkAllocationCallbacks*a,VkShaderModule*m){Scope s("Vulkan.shader_module",c->codeSize);auto r=shader_real(d,c,a,m);s.End(r);return r;}
inline VKAPI_ATTR VkResult VKAPI_CALL Graphics(VkDevice d,VkPipelineCache cache,uint32_t n,const VkGraphicsPipelineCreateInfo*c,const VkAllocationCallbacks*a,VkPipeline*p){Scope s("Vulkan.graphics_pipeline",0,0);if(s.attempt.id)lift_memory_note("pipeline_count_stages",n,n?c->stageCount:0,0,0,0,(uintptr_t)__builtin_return_address(0));auto r=graphics_real(d,cache,n,c,a,p);s.End(r);return r;}
inline VKAPI_ATTR VkResult VKAPI_CALL Compute(VkDevice d,VkPipelineCache cache,uint32_t n,const VkComputePipelineCreateInfo*c,const VkAllocationCallbacks*a,VkPipeline*p){Scope s("Vulkan.compute_pipeline",0,0);if(s.attempt.id)lift_memory_note("pipeline_count",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));auto r=compute_real(d,cache,n,c,a,p);s.End(r);return r;}
inline PFN_vkCreatePipelineLayout realPipelineLayout;
inline VKAPI_ATTR VkResult VKAPI_CALL CreatePipelineLayout(VkDevice d,const VkPipelineLayoutCreateInfo*c,const VkAllocationCallbacks*a,VkPipelineLayout*p){Scope s("Vulkan.PipelineLayout",0,0);auto r=realPipelineLayout(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateDescriptorSetLayout realDescriptorSetLayout;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateDescriptorSetLayout(VkDevice d,const VkDescriptorSetLayoutCreateInfo*c,const VkAllocationCallbacks*a,VkDescriptorSetLayout*p){Scope s("Vulkan.DescriptorSetLayout",0,0);auto r=realDescriptorSetLayout(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateDescriptorPool realDescriptorPool;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateDescriptorPool(VkDevice d,const VkDescriptorPoolCreateInfo*c,const VkAllocationCallbacks*a,VkDescriptorPool*p){Scope s("Vulkan.DescriptorPool",0,0);auto r=realDescriptorPool(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateCommandPool realCommandPool;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateCommandPool(VkDevice d,const VkCommandPoolCreateInfo*c,const VkAllocationCallbacks*a,VkCommandPool*p){Scope s("Vulkan.CommandPool",0,0);auto r=realCommandPool(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateSemaphore realSemaphore;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateSemaphore(VkDevice d,const VkSemaphoreCreateInfo*c,const VkAllocationCallbacks*a,VkSemaphore*p){Scope s("Vulkan.Semaphore",0,0);auto r=realSemaphore(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateFence realFence;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateFence(VkDevice d,const VkFenceCreateInfo*c,const VkAllocationCallbacks*a,VkFence*p){Scope s("Vulkan.Fence",0,0);auto r=realFence(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateBufferView realBufferView;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateBufferView(VkDevice d,const VkBufferViewCreateInfo*c,const VkAllocationCallbacks*a,VkBufferView*p){Scope s("Vulkan.BufferView",0,0);auto r=realBufferView(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateImageView realImageView;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateImageView(VkDevice d,const VkImageViewCreateInfo*c,const VkAllocationCallbacks*a,VkImageView*p){Scope s("Vulkan.ImageView",0,0);auto r=realImageView(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreateSampler realSampler;
inline VKAPI_ATTR VkResult VKAPI_CALL CreateSampler(VkDevice d,const VkSamplerCreateInfo*c,const VkAllocationCallbacks*a,VkSampler*p){Scope s("Vulkan.Sampler",0,0);auto r=realSampler(d,c,a,p);s.End(r);return r;}
inline PFN_vkCreatePipelineCache realPipelineCache;
inline VKAPI_ATTR VkResult VKAPI_CALL CreatePipelineCache(VkDevice d,const VkPipelineCacheCreateInfo*c,const VkAllocationCallbacks*a,VkPipelineCache*p){Scope s("Vulkan.PipelineCache",0,0);auto r=realPipelineCache(d,c,a,p);s.End(r);return r;}
inline PFN_vkAllocateDescriptorSets realDescriptorSets;
inline VKAPI_ATTR VkResult VKAPI_CALL AllocateDescriptorSets(VkDevice d,const VkDescriptorSetAllocateInfo*c,VkDescriptorSet*p){Scope s("Vulkan.allocateDescriptorSets",0,0);if(s.attempt.id)lift_memory_note("object_count",c->descriptorSetCount,0,0,0,0,(uintptr_t)__builtin_return_address(0));auto r=realDescriptorSets(d,c,p);s.End(r);return r;}
inline PFN_vkAllocateCommandBuffers realCommandBuffers;
inline VKAPI_ATTR VkResult VKAPI_CALL AllocateCommandBuffers(VkDevice d,const VkCommandBufferAllocateInfo*c,VkCommandBuffer*p){Scope s("Vulkan.allocateCommandBuffers",0,0);if(s.attempt.id)lift_memory_note("object_count",c->commandBufferCount,0,0,0,0,(uintptr_t)__builtin_return_address(0));auto r=realCommandBuffers(d,c,p);s.End(r);return r;}
template<class Dispatch> inline void Install(Dispatch& dispatch){shader_real=dispatch.vkCreateShaderModule;graphics_real=dispatch.vkCreateGraphicsPipelines;compute_real=dispatch.vkCreateComputePipelines;dispatch.vkCreateShaderModule=Shader;dispatch.vkCreateGraphicsPipelines=Graphics;dispatch.vkCreateComputePipelines=Compute;realPipelineLayout=dispatch.vkCreatePipelineLayout;dispatch.vkCreatePipelineLayout=CreatePipelineLayout;realDescriptorSetLayout=dispatch.vkCreateDescriptorSetLayout;dispatch.vkCreateDescriptorSetLayout=CreateDescriptorSetLayout;realDescriptorPool=dispatch.vkCreateDescriptorPool;dispatch.vkCreateDescriptorPool=CreateDescriptorPool;realCommandPool=dispatch.vkCreateCommandPool;dispatch.vkCreateCommandPool=CreateCommandPool;realSemaphore=dispatch.vkCreateSemaphore;dispatch.vkCreateSemaphore=CreateSemaphore;realFence=dispatch.vkCreateFence;dispatch.vkCreateFence=CreateFence;realBufferView=dispatch.vkCreateBufferView;dispatch.vkCreateBufferView=CreateBufferView;realImageView=dispatch.vkCreateImageView;dispatch.vkCreateImageView=CreateImageView;realSampler=dispatch.vkCreateSampler;dispatch.vkCreateSampler=CreateSampler;realPipelineCache=dispatch.vkCreatePipelineCache;dispatch.vkCreatePipelineCache=CreatePipelineCache;realDescriptorSets=dispatch.vkAllocateDescriptorSets;dispatch.vkAllocateDescriptorSets=AllocateDescriptorSets;realCommandBuffers=dispatch.vkAllocateCommandBuffers;dispatch.vkAllocateCommandBuffers=AllocateCommandBuffers;}
}
