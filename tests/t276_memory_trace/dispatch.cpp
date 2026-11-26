#include "t276_vk_dispatch.h"
#include "lift_session.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <sys/resource.h>
static const char* mode;
static VkResult Result(){if(!strcmp(mode,"abort"))std::abort();return !strcmp(mode,"oom")?VK_ERROR_OUT_OF_DEVICE_MEMORY:VK_SUCCESS;}
static VKAPI_ATTR VkResult VKAPI_CALL Shader(VkDevice,const VkShaderModuleCreateInfo*,const VkAllocationCallbacks*,VkShaderModule*){return Result();}
static VKAPI_ATTR VkResult VKAPI_CALL Graphics(VkDevice,VkPipelineCache,uint32_t,const VkGraphicsPipelineCreateInfo*,const VkAllocationCallbacks*,VkPipeline*){return Result();}
static VKAPI_ATTR VkResult VKAPI_CALL Compute(VkDevice,VkPipelineCache,uint32_t,const VkComputePipelineCreateInfo*,const VkAllocationCallbacks*,VkPipeline*){return Result();}
int main(int c,char**v){assert(c==4);struct rlimit limit{0,0};setrlimit(RLIMIT_CORE,&limit);mode=v[2];assert(lift_session_reserve(v[1],"00000000000000000000000000000276",1,2));
 vk::detail::DispatchLoaderDynamic dispatch{};dispatch.vkCreateShaderModule=Shader;dispatch.vkCreateGraphicsPipelines=Graphics;dispatch.vkCreateComputePipelines=Compute;T276::Install(dispatch);VkResult r;
 if(!strcmp(v[3],"shader")){VkShaderModuleCreateInfo ci{};ci.codeSize=64;r=dispatch.vkCreateShaderModule({},&ci,nullptr,nullptr);}
 else if(!strcmp(v[3],"graphics")){VkGraphicsPipelineCreateInfo ci{};ci.stageCount=2;r=dispatch.vkCreateGraphicsPipelines({},{},1,&ci,nullptr,nullptr);}
 else {VkComputePipelineCreateInfo ci{};r=dispatch.vkCreateComputePipelines({},{},1,&ci,nullptr,nullptr);}
 assert((r==VK_SUCCESS)==!strcmp(mode,"success"));lift_session_end();}
