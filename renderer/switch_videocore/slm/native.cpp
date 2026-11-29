#define VK_NO_PROTOTYPES
#include "trial.h"
#include "hooks.h"
#include "arena.h"
#include "modules.h"
#include "oracle.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
#include <cstdarg>
extern "C" PFN_vkVoidFunction vkGetDeviceProcAddr(VkDevice,const char*);
extern "C" PFN_vkVoidFunction vkGetInstanceProcAddr(VkInstance,const char*);
extern "C" const char* lift_session_build(void);
extern "C" const char* lift_session_run(void);
extern "C" int lift_session_path(char*,size_t,const char*);
namespace {
static PFN_vkAllocateCommandBuffers vkAllocateCommandBuffers;
static PFN_vkAllocateDescriptorSets vkAllocateDescriptorSets;
static PFN_vkAllocateMemory vkAllocateMemory;
static PFN_vkBeginCommandBuffer vkBeginCommandBuffer;
static PFN_vkBindBufferMemory vkBindBufferMemory;
static PFN_vkCmdBindDescriptorSets vkCmdBindDescriptorSets;
static PFN_vkCmdBindPipeline vkCmdBindPipeline;
static PFN_vkCmdDispatch vkCmdDispatch;
static PFN_vkCmdPipelineBarrier vkCmdPipelineBarrier;
static PFN_vkCreateBuffer vkCreateBuffer;
static PFN_vkCreateCommandPool vkCreateCommandPool;
static PFN_vkCreateComputePipelines vkCreateComputePipelines;
static PFN_vkCreateDescriptorPool vkCreateDescriptorPool;
static PFN_vkCreateDescriptorSetLayout vkCreateDescriptorSetLayout;
static PFN_vkCreateFence vkCreateFence;
static PFN_vkCreatePipelineCache vkCreatePipelineCache;
static PFN_vkCreatePipelineLayout vkCreatePipelineLayout;
static PFN_vkCreateShaderModule vkCreateShaderModule;
static PFN_vkDestroyBuffer vkDestroyBuffer;
static PFN_vkDestroyCommandPool vkDestroyCommandPool;
static PFN_vkDestroyDescriptorPool vkDestroyDescriptorPool;
static PFN_vkDestroyDescriptorSetLayout vkDestroyDescriptorSetLayout;
static PFN_vkDestroyFence vkDestroyFence;
static PFN_vkDestroyPipeline vkDestroyPipeline;
static PFN_vkDestroyPipelineCache vkDestroyPipelineCache;
static PFN_vkDestroyPipelineLayout vkDestroyPipelineLayout;
static PFN_vkDestroyShaderModule vkDestroyShaderModule;
static PFN_vkEndCommandBuffer vkEndCommandBuffer;
static PFN_vkFlushMappedMemoryRanges vkFlushMappedMemoryRanges;
static PFN_vkFreeMemory vkFreeMemory;
static PFN_vkGetBufferMemoryRequirements vkGetBufferMemoryRequirements;
static PFN_vkGetPhysicalDeviceMemoryProperties vkGetPhysicalDeviceMemoryProperties;
static PFN_vkGetPipelineExecutableInternalRepresentationsKHR vkGetPipelineExecutableInternalRepresentationsKHR;
static PFN_vkGetPipelineExecutableStatisticsKHR vkGetPipelineExecutableStatisticsKHR;
static PFN_vkInvalidateMappedMemoryRanges vkInvalidateMappedMemoryRanges;
static PFN_vkMapMemory vkMapMemory;
static PFN_vkQueueSubmit vkQueueSubmit;
static PFN_vkUnmapMemory vkUnmapMemory;
static PFN_vkUpdateDescriptorSets vkUpdateDescriptorSets;
static PFN_vkWaitForFences vkWaitForFences;
}
namespace SlmTrial {
static bool frozen,private_arm;
static int logfd=-1,nakfd[2]={-1,-1},codefd=-1;
static int OpenOutput(const char* name){char path[512];if(!lift_session_path(path,sizeof(path),name))::_Exit(88);return open(path,O_WRONLY|O_CREAT|O_EXCL,0666);}
static uint32_t native_slm[2],native_bytes[2];
static void SaveObservations();
static void Log(const char* format,...){
 char b[1024];va_list a;va_start(a,format);int n=vsnprintf(b,sizeof(b),format,a);va_end(a);
 if(n<0||size_t(n)>=sizeof(b))::_Exit(81);
 const char* p=b;while(n){auto done=write(logfd,p,n);if(done<=0)::_Exit(82);p+=done;n-=int(done);}
 if(fsync(logfd))::_Exit(83);
}
[[noreturn]] static void Abort(const char* step,int r){
 SlmHooks::Fault(80);SaveObservations();
 auto s=SlmHooks::Read();Log("T1149 ABORT step=%s result=%d error=%d peak=%llu live=%llu submits=%llu\n",step,r,s.error,(unsigned long long)s.peak,(unsigned long long)s.live,(unsigned long long)s.submits);
 // No driver cleanup/wait-idle after loss, timeout or missing evidence.
 ::_Exit(84);
}
static void Check(VkResult r,const char* step){Log("T1149 result step=%s code=%d\n",step,int(r));if(r!=VK_SUCCESS||!SlmHooks::Good())Abort(step,int(r));}
[[noreturn]] void Reject(const char* reason,int code){Abort(reason,code);}
void Freeze(){
 if(frozen)return;
 logfd=OpenOutput("me1-slm.log");if(logfd<0)::_Exit(80);
 int fd=open("sdmc:/switch/me1-slm-arm.txt",O_RDONLY);char b[4]{};ssize_t n=fd<0?-1:read(fd,b,4);if(fd>=0)close(fd);
 if(!((n==1||n==2)&&(b[0]=='A'||b[0]=='B')&&(n==1||b[1]=='\n')))Abort("arm file",int(n));
 if(b[0]=='B')Abort("T1159 arm B disabled",-1);
 private_arm=false;frozen=true;
 nakfd[0]=OpenOutput("me1-slm-control.nak");nakfd[1]=OpenOutput("me1-slm-private.nak");codefd=OpenOutput("me1-slm-native.bin");
 if(nakfd[0]<0||nakfd[1]<0||codefd<0)Abort("evidence descriptors",-1);
 if(setenv("MESA_SHADER_CACHE_DISABLE","true",1))Abort("cache policy",-1);
 Log("T1149 identity build=%s run=%s driver=06d7dbdf8346325a171c117bf29414724f10a8b2\n",lift_session_build(),lift_session_run());
 Log("T1149 frozen arm=%c source_private_bytes=256 lanes=32 groups=1 extra_limit=33554432 timeout_ns=5000000000\n",b[0]);
}
static void NativeProof(VkDevice dev,VkPipeline pipeline,unsigned index){
 VkPipelineExecutableInfoKHR info{VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_INFO_KHR};info.pipeline=pipeline;
 uint32_t n=0;Check(vkGetPipelineExecutableStatisticsKHR(dev,&info,&n,nullptr),"stats count");
 if(n>128)Abort("stats capacity",-1);VkPipelineExecutableStatisticKHR stats[128]{};
 for(auto& v:stats)v.sType=VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_STATISTIC_KHR;
 Check(vkGetPipelineExecutableStatisticsKHR(dev,&info,&n,stats),"stats");
 uint64_t instructions=0;
 for(uint32_t i=0;i<n;++i)if(strcmp(stats[i].name,"Instruction count")==0&&stats[i].format==VK_PIPELINE_EXECUTABLE_STATISTIC_FORMAT_UINT64_KHR)instructions=stats[i].value.u64;
 if(!instructions||instructions>8192)Abort("native code size",-1);native_bytes[index]=uint32_t(instructions*16);
 bool found=false;uint64_t slm=0;
 for(uint32_t i=0;i<n;++i)if(strcmp(stats[i].name,"SLM size")==0&&stats[i].format==VK_PIPELINE_EXECUTABLE_STATISTIC_FORMAT_UINT64_KHR){found=true;slm=stats[i].value.u64;}
 Log("T1149 native pipeline=%u slm=%llu found=%d\n",index,(unsigned long long)slm,int(found));
 native_slm[index]=uint32_t(slm);
 if(!found||slm>0xfffff0||(!index&&slm)||(index&&!slm))Abort("native SLM size",-1);
 uint32_t count=0;Check(vkGetPipelineExecutableInternalRepresentationsKHR(dev,&info,&count,nullptr),"IR count");
 if(count>8)Abort("IR capacity",-1);VkPipelineExecutableInternalRepresentationKHR ir[8]{};
 for(auto& v:ir)v.sType=VK_STRUCTURE_TYPE_PIPELINE_EXECUTABLE_INTERNAL_REPRESENTATION_KHR;
 Check(vkGetPipelineExecutableInternalRepresentationsKHR(dev,&info,&count,ir),"IR sizes");
 static char text[256*1024];bool native=false;
 for(uint32_t i=0;i<count;++i){
  if(strcmp(ir[i].name,"NAK assembly"))continue;
  if(!ir[i].isText||ir[i].dataSize>sizeof(text))Abort("assembly capacity",-1);
  memset(text,0xff,sizeof(text));ir[i].pData=text;Check(vkGetPipelineExecutableInternalRepresentationsKHR(dev,&info,&count,ir),"assembly");
  // Driver returns NUL-terminated text; do not accept truncation or binary storage.
  if(!memchr(text,0,ir[i].dataSize))Abort("assembly NUL",-1);
  native=true;bool load=strstr(text,"ld.local"),store=strstr(text,"st.local");
  Log("T1149 native_instructions pipeline=%u local_load=%d local_store=%d\n",index,int(load),int(store));
  int fd=nakfd[index];if(fd<0)Abort("assembly file",-1);
  size_t left=strlen(text);const char* p=text;while(left){ssize_t done=write(fd,p,left);if(done<=0)Abort("assembly write",-1);p+=done;left-=done;}
  if(fsync(fd))Abort("assembly sync",-1);close(fd);
  if(index&&(!load||!store))Abort("native local instructions",-1);
 }
 if(!native)Abort("no native assembly",-1);
}
static void SaveObservations(){
    // CPU copies only: safe on the error path, without touching device memory.
    SlmHooks::Stop();const SlmHooks::Event* events=nullptr;size_t n=SlmHooks::Events(&events);
    for(size_t i=0;i<n;++i){auto e=events[i];Log("T1149 event seq=%llu kind=%llu a=0x%llx b=0x%llx c=0x%llx result=%lld\n",(unsigned long long)e.seq,(unsigned long long)e.kind,(unsigned long long)e.a,(unsigned long long)e.b,(unsigned long long)e.c,(long long)e.result);}
    const void* bytes=nullptr;size_t count=SlmHooks::NativeCode(&bytes);
    if(count){
      int fd=codefd;if(fd<0)::_Exit(85);
      const char* p=(const char*)bytes;while(count){auto done=write(fd,p,count);if(done<=0)::_Exit(86);p+=done;count-=done;}
      if(fsync(fd))::_Exit(87);close(fd);
      for(unsigned i=0;i<64;++i)Log("T1149 qmd word=%u value=0x%08x\n",i,SlmHooks::Qmd()[i]);
    }
}
void Run(VkInstance inst,VkPhysicalDevice phys,VkDevice dev,VkQueue queue,uint32_t family){
 Freeze();
    ::vkAllocateCommandBuffers=reinterpret_cast<PFN_vkAllocateCommandBuffers>(vkGetDeviceProcAddr(dev,"vkAllocateCommandBuffers"));if(!::vkAllocateCommandBuffers)Abort("vkAllocateCommandBuffers",-1);
    ::vkAllocateDescriptorSets=reinterpret_cast<PFN_vkAllocateDescriptorSets>(vkGetDeviceProcAddr(dev,"vkAllocateDescriptorSets"));if(!::vkAllocateDescriptorSets)Abort("vkAllocateDescriptorSets",-1);
    ::vkAllocateMemory=reinterpret_cast<PFN_vkAllocateMemory>(vkGetDeviceProcAddr(dev,"vkAllocateMemory"));if(!::vkAllocateMemory)Abort("vkAllocateMemory",-1);
    ::vkBeginCommandBuffer=reinterpret_cast<PFN_vkBeginCommandBuffer>(vkGetDeviceProcAddr(dev,"vkBeginCommandBuffer"));if(!::vkBeginCommandBuffer)Abort("vkBeginCommandBuffer",-1);
    ::vkBindBufferMemory=reinterpret_cast<PFN_vkBindBufferMemory>(vkGetDeviceProcAddr(dev,"vkBindBufferMemory"));if(!::vkBindBufferMemory)Abort("vkBindBufferMemory",-1);
    ::vkCmdBindDescriptorSets=reinterpret_cast<PFN_vkCmdBindDescriptorSets>(vkGetDeviceProcAddr(dev,"vkCmdBindDescriptorSets"));if(!::vkCmdBindDescriptorSets)Abort("vkCmdBindDescriptorSets",-1);
    ::vkCmdBindPipeline=reinterpret_cast<PFN_vkCmdBindPipeline>(vkGetDeviceProcAddr(dev,"vkCmdBindPipeline"));if(!::vkCmdBindPipeline)Abort("vkCmdBindPipeline",-1);
    ::vkCmdDispatch=reinterpret_cast<PFN_vkCmdDispatch>(vkGetDeviceProcAddr(dev,"vkCmdDispatch"));if(!::vkCmdDispatch)Abort("vkCmdDispatch",-1);
    ::vkCmdPipelineBarrier=reinterpret_cast<PFN_vkCmdPipelineBarrier>(vkGetDeviceProcAddr(dev,"vkCmdPipelineBarrier"));if(!::vkCmdPipelineBarrier)Abort("vkCmdPipelineBarrier",-1);
    ::vkCreateBuffer=reinterpret_cast<PFN_vkCreateBuffer>(vkGetDeviceProcAddr(dev,"vkCreateBuffer"));if(!::vkCreateBuffer)Abort("vkCreateBuffer",-1);
    ::vkCreateCommandPool=reinterpret_cast<PFN_vkCreateCommandPool>(vkGetDeviceProcAddr(dev,"vkCreateCommandPool"));if(!::vkCreateCommandPool)Abort("vkCreateCommandPool",-1);
    ::vkCreateComputePipelines=reinterpret_cast<PFN_vkCreateComputePipelines>(vkGetDeviceProcAddr(dev,"vkCreateComputePipelines"));if(!::vkCreateComputePipelines)Abort("vkCreateComputePipelines",-1);
    ::vkCreateDescriptorPool=reinterpret_cast<PFN_vkCreateDescriptorPool>(vkGetDeviceProcAddr(dev,"vkCreateDescriptorPool"));if(!::vkCreateDescriptorPool)Abort("vkCreateDescriptorPool",-1);
    ::vkCreateDescriptorSetLayout=reinterpret_cast<PFN_vkCreateDescriptorSetLayout>(vkGetDeviceProcAddr(dev,"vkCreateDescriptorSetLayout"));if(!::vkCreateDescriptorSetLayout)Abort("vkCreateDescriptorSetLayout",-1);
    ::vkCreateFence=reinterpret_cast<PFN_vkCreateFence>(vkGetDeviceProcAddr(dev,"vkCreateFence"));if(!::vkCreateFence)Abort("vkCreateFence",-1);
    ::vkCreatePipelineCache=reinterpret_cast<PFN_vkCreatePipelineCache>(vkGetDeviceProcAddr(dev,"vkCreatePipelineCache"));if(!::vkCreatePipelineCache)Abort("vkCreatePipelineCache",-1);
    ::vkCreatePipelineLayout=reinterpret_cast<PFN_vkCreatePipelineLayout>(vkGetDeviceProcAddr(dev,"vkCreatePipelineLayout"));if(!::vkCreatePipelineLayout)Abort("vkCreatePipelineLayout",-1);
    ::vkCreateShaderModule=reinterpret_cast<PFN_vkCreateShaderModule>(vkGetDeviceProcAddr(dev,"vkCreateShaderModule"));if(!::vkCreateShaderModule)Abort("vkCreateShaderModule",-1);
    ::vkDestroyBuffer=reinterpret_cast<PFN_vkDestroyBuffer>(vkGetDeviceProcAddr(dev,"vkDestroyBuffer"));if(!::vkDestroyBuffer)Abort("vkDestroyBuffer",-1);
    ::vkDestroyCommandPool=reinterpret_cast<PFN_vkDestroyCommandPool>(vkGetDeviceProcAddr(dev,"vkDestroyCommandPool"));if(!::vkDestroyCommandPool)Abort("vkDestroyCommandPool",-1);
    ::vkDestroyDescriptorPool=reinterpret_cast<PFN_vkDestroyDescriptorPool>(vkGetDeviceProcAddr(dev,"vkDestroyDescriptorPool"));if(!::vkDestroyDescriptorPool)Abort("vkDestroyDescriptorPool",-1);
    ::vkDestroyDescriptorSetLayout=reinterpret_cast<PFN_vkDestroyDescriptorSetLayout>(vkGetDeviceProcAddr(dev,"vkDestroyDescriptorSetLayout"));if(!::vkDestroyDescriptorSetLayout)Abort("vkDestroyDescriptorSetLayout",-1);
    ::vkDestroyFence=reinterpret_cast<PFN_vkDestroyFence>(vkGetDeviceProcAddr(dev,"vkDestroyFence"));if(!::vkDestroyFence)Abort("vkDestroyFence",-1);
    ::vkDestroyPipeline=reinterpret_cast<PFN_vkDestroyPipeline>(vkGetDeviceProcAddr(dev,"vkDestroyPipeline"));if(!::vkDestroyPipeline)Abort("vkDestroyPipeline",-1);
    ::vkDestroyPipelineCache=reinterpret_cast<PFN_vkDestroyPipelineCache>(vkGetDeviceProcAddr(dev,"vkDestroyPipelineCache"));if(!::vkDestroyPipelineCache)Abort("vkDestroyPipelineCache",-1);
    ::vkDestroyPipelineLayout=reinterpret_cast<PFN_vkDestroyPipelineLayout>(vkGetDeviceProcAddr(dev,"vkDestroyPipelineLayout"));if(!::vkDestroyPipelineLayout)Abort("vkDestroyPipelineLayout",-1);
    ::vkDestroyShaderModule=reinterpret_cast<PFN_vkDestroyShaderModule>(vkGetDeviceProcAddr(dev,"vkDestroyShaderModule"));if(!::vkDestroyShaderModule)Abort("vkDestroyShaderModule",-1);
    ::vkEndCommandBuffer=reinterpret_cast<PFN_vkEndCommandBuffer>(vkGetDeviceProcAddr(dev,"vkEndCommandBuffer"));if(!::vkEndCommandBuffer)Abort("vkEndCommandBuffer",-1);
    ::vkFlushMappedMemoryRanges=reinterpret_cast<PFN_vkFlushMappedMemoryRanges>(vkGetDeviceProcAddr(dev,"vkFlushMappedMemoryRanges"));if(!::vkFlushMappedMemoryRanges)Abort("vkFlushMappedMemoryRanges",-1);
    ::vkFreeMemory=reinterpret_cast<PFN_vkFreeMemory>(vkGetDeviceProcAddr(dev,"vkFreeMemory"));if(!::vkFreeMemory)Abort("vkFreeMemory",-1);
    ::vkGetBufferMemoryRequirements=reinterpret_cast<PFN_vkGetBufferMemoryRequirements>(vkGetDeviceProcAddr(dev,"vkGetBufferMemoryRequirements"));if(!::vkGetBufferMemoryRequirements)Abort("vkGetBufferMemoryRequirements",-1);
    ::vkGetPhysicalDeviceMemoryProperties=reinterpret_cast<PFN_vkGetPhysicalDeviceMemoryProperties>(vkGetInstanceProcAddr(inst,"vkGetPhysicalDeviceMemoryProperties"));if(!::vkGetPhysicalDeviceMemoryProperties)Abort("vkGetPhysicalDeviceMemoryProperties",-1);
    ::vkGetPipelineExecutableInternalRepresentationsKHR=reinterpret_cast<PFN_vkGetPipelineExecutableInternalRepresentationsKHR>(vkGetDeviceProcAddr(dev,"vkGetPipelineExecutableInternalRepresentationsKHR"));if(!::vkGetPipelineExecutableInternalRepresentationsKHR)Abort("vkGetPipelineExecutableInternalRepresentationsKHR",-1);
    ::vkGetPipelineExecutableStatisticsKHR=reinterpret_cast<PFN_vkGetPipelineExecutableStatisticsKHR>(vkGetDeviceProcAddr(dev,"vkGetPipelineExecutableStatisticsKHR"));if(!::vkGetPipelineExecutableStatisticsKHR)Abort("vkGetPipelineExecutableStatisticsKHR",-1);
    ::vkInvalidateMappedMemoryRanges=reinterpret_cast<PFN_vkInvalidateMappedMemoryRanges>(vkGetDeviceProcAddr(dev,"vkInvalidateMappedMemoryRanges"));if(!::vkInvalidateMappedMemoryRanges)Abort("vkInvalidateMappedMemoryRanges",-1);
    ::vkMapMemory=reinterpret_cast<PFN_vkMapMemory>(vkGetDeviceProcAddr(dev,"vkMapMemory"));if(!::vkMapMemory)Abort("vkMapMemory",-1);
    ::vkQueueSubmit=reinterpret_cast<PFN_vkQueueSubmit>(vkGetDeviceProcAddr(dev,"vkQueueSubmit"));if(!::vkQueueSubmit)Abort("vkQueueSubmit",-1);
    ::vkUnmapMemory=reinterpret_cast<PFN_vkUnmapMemory>(vkGetDeviceProcAddr(dev,"vkUnmapMemory"));if(!::vkUnmapMemory)Abort("vkUnmapMemory",-1);
    ::vkUpdateDescriptorSets=reinterpret_cast<PFN_vkUpdateDescriptorSets>(vkGetDeviceProcAddr(dev,"vkUpdateDescriptorSets"));if(!::vkUpdateDescriptorSets)Abort("vkUpdateDescriptorSets",-1);
    ::vkWaitForFences=reinterpret_cast<PFN_vkWaitForFences>(vkGetDeviceProcAddr(dev,"vkWaitForFences"));if(!::vkWaitForFences)Abort("vkWaitForFences",-1);
    if(!SlmHooks::Install(dev))Abort("native ABI install",-1);auto initial=SlmHooks::Snapshot();
    Log("T1149 initial_backing mem=0x%llx va=0x%llx bytes=%llu warp=%llu tpc=%llu\n",(unsigned long long)initial.mem,(unsigned long long)initial.va,(unsigned long long)initial.size,(unsigned long long)initial.per_warp,(unsigned long long)initial.per_tpc);
    SlmHooks::Start();
    VkBufferCreateInfo bci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bci.size=256;bci.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;
    VkBuffer buffer;Check(vkCreateBuffer(dev,&bci,nullptr,&buffer),"buffer");VkMemoryRequirements req;vkGetBufferMemoryRequirements(dev,buffer,&req);
    if(req.size>SlmTrial::AdditionalLimit) Abort("host allocation limit",-1);
    VkPhysicalDeviceMemoryProperties mp;vkGetPhysicalDeviceMemoryProperties(phys,&mp);uint32_t type=mp.memoryTypeCount;
    for(uint32_t i=0;i<mp.memoryTypeCount;++i) if((req.memoryTypeBits&(1u<<i))&&(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)){type=i;break;}
    if(type==mp.memoryTypeCount) Abort("host memory",-1);
    VkMemoryAllocateInfo mai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};mai.allocationSize=req.size;mai.memoryTypeIndex=type;
    VkDeviceMemory memory;Check(vkAllocateMemory(dev,&mai,nullptr,&memory),"memory");Check(vkBindBufferMemory(dev,buffer,memory,0),"bind");
    void* mapped;Check(vkMapMemory(dev,memory,0,VK_WHOLE_SIZE,0,&mapped),"map");auto words=static_cast<uint32_t*>(mapped);
    for(uint32_t i=0;i<32;++i){words[i]=0x9e3779b9u*(i+1);words[32+i]=0xdeadbeefu;}
    VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};range.memory=memory;range.size=VK_WHOLE_SIZE;
    Check(vkFlushMappedMemoryRanges(dev,1,&range),"flush");
    VkDescriptorSetLayoutBinding binding{0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};
    VkDescriptorSetLayoutCreateInfo lci{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};lci.bindingCount=1;lci.pBindings=&binding;
    VkDescriptorSetLayout layout;Check(vkCreateDescriptorSetLayout(dev,&lci,nullptr,&layout),"descriptor layout");
    VkPipelineLayoutCreateInfo plci{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};plci.setLayoutCount=1;plci.pSetLayouts=&layout;
    VkPipelineLayout pipeline_layout;Check(vkCreatePipelineLayout(dev,&plci,nullptr,&pipeline_layout),"pipeline layout");
    VkPipelineCacheCreateInfo pci{VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};VkPipelineCache cache;
    Check(vkCreatePipelineCache(dev,&pci,nullptr,&cache),"empty pipeline cache");
    VkShaderModule modules[2];VkPipeline pipelines[2];
    for(unsigned i=0;i<2;++i){const uint32_t* code=i?SlmModules::Private:SlmModules::Control;size_t code_bytes=i?sizeof(SlmModules::Private):sizeof(SlmModules::Control);VkShaderModuleCreateInfo sci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};sci.codeSize=code_bytes;sci.pCode=code;
        Check(vkCreateShaderModule(dev,&sci,nullptr,&modules[i]),"shader");VkComputePipelineCreateInfo ci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};ci.layout=pipeline_layout;ci.flags=VK_PIPELINE_CREATE_CAPTURE_STATISTICS_BIT_KHR|VK_PIPELINE_CREATE_CAPTURE_INTERNAL_REPRESENTATIONS_BIT_KHR;
        ci.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;ci.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT;ci.stage.module=modules[i];ci.stage.pName="main";
        Check(vkCreateComputePipelines(dev,cache,1,&ci,nullptr,&pipelines[i]),"pipeline");NativeProof(dev,pipelines[i],i);}
    VkDescriptorPoolSize pool_size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};VkDescriptorPoolCreateInfo dpci{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dpci.maxSets=1;dpci.poolSizeCount=1;dpci.pPoolSizes=&pool_size;
    VkDescriptorPool pool;Check(vkCreateDescriptorPool(dev,&dpci,nullptr,&pool),"descriptor pool");VkDescriptorSetAllocateInfo dsai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};dsai.descriptorPool=pool;dsai.descriptorSetCount=1;dsai.pSetLayouts=&layout;
    VkDescriptorSet set;Check(vkAllocateDescriptorSets(dev,&dsai,&set),"set");VkDescriptorBufferInfo bi{buffer,0,256};VkWriteDescriptorSet write{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};write.dstSet=set;write.descriptorCount=1;write.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;write.pBufferInfo=&bi;vkUpdateDescriptorSets(dev,1,&write,0,nullptr);
    VkCommandPoolCreateInfo cpci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cpci.queueFamilyIndex=family;VkCommandPool cmdpool;Check(vkCreateCommandPool(dev,&cpci,nullptr,&cmdpool),"command pool");
    VkCommandBufferAllocateInfo cbai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cbai.commandPool=cmdpool;cbai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cbai.commandBufferCount=1;VkCommandBuffer cmd;Check(vkAllocateCommandBuffers(dev,&cbai,&cmd),"command buffer");VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};Check(vkBeginCommandBuffer(cmd,&begin),"begin");
    VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER};barrier.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_SHADER_READ_BIT;
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&barrier,0,nullptr,0,nullptr);
    vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipelines[private_arm]);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline_layout,0,1,&set,0,nullptr);
    auto backing=SlmHooks::Snapshot();
    Log("T1149 backing arm=%c mem=0x%llx va=0x%llx bytes=%llu warp=%llu tpc=%llu\n",private_arm?'B':'A',(unsigned long long)backing.mem,(unsigned long long)backing.va,(unsigned long long)backing.size,(unsigned long long)backing.per_warp,(unsigned long long)backing.per_tpc);
    if(private_arm&&(!backing.mem||!backing.va||!backing.size||backing.size>SlmHooks::Limit))Abort("SLM backing",-1);
    SlmHooks::Expect(backing,private_arm,native_slm[private_arm],native_bytes[private_arm]);
    if(!SlmHooks::Good())Abort("allocation latch",-1);
    vkCmdDispatch(cmd,1,1,1);
    barrier.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_HOST_READ_BIT;vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,nullptr,0,nullptr);Check(vkEndCommandBuffer(cmd),"end");
    VkFenceCreateInfo fci{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;Check(vkCreateFence(dev,&fci,nullptr,&fence),"fence");VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};submit.commandBufferCount=1;submit.pCommandBuffers=&cmd;Log("T1149 submit_enter\n");Check(vkQueueSubmit(queue,1,&submit,fence),"submit");
    Log("T1149 wait_enter timeout_ns=5000000000\n");
    Check(vkWaitForFences(dev,1,&fence,VK_TRUE,SlmTrial::TimeoutNs),"final wait"); // Never inspect mapped output on failure.
    if(!SlmHooks::Matched())Abort("native submission proof",-1);
    Check(vkInvalidateMappedMemoryRanges(dev,1,&range),"invalidate");
    for(uint32_t i=0;i<32;++i) if(words[i]!=0x9e3779b9u*(i+1)||words[32+i]!=SlmTrial::Expected(0x9e3779b9u*(i+1),private_arm)) Abort("incorrect output",int(i));
    Log("T1149 correct_output arm=%c\n",private_arm?'B':'A');
    vkDestroyFence(dev,fence,nullptr);vkDestroyCommandPool(dev,cmdpool,nullptr);vkDestroyDescriptorPool(dev,pool,nullptr);
    for(unsigned i=0;i<2;++i){vkDestroyPipeline(dev,pipelines[i],nullptr);vkDestroyShaderModule(dev,modules[i],nullptr);}vkDestroyPipelineCache(dev,cache,nullptr);vkDestroyPipelineLayout(dev,pipeline_layout,nullptr);vkDestroyDescriptorSetLayout(dev,layout,nullptr);vkUnmapMemory(dev,memory);vkDestroyBuffer(dev,buffer,nullptr);vkFreeMemory(dev,memory,nullptr);
    SlmArena::Refresh();
    auto stats=SlmHooks::Read();SaveObservations();
    Log("T1149 complete arm=%c peak=%llu hooks_ticks=%llu events=%llu submits=%llu error=%d\n",private_arm?'B':'A',(unsigned long long)stats.peak,(unsigned long long)stats.ticks,(unsigned long long)stats.events,(unsigned long long)stats.submits,stats.error);
    if(stats.error)Abort("observer",stats.error);
    // Initial reviewed build is a probe. It ALWAYS exits here, never starts the guest.
    Log("T1149 PROBE_ONLY guest_started=0\n");close(logfd);::_Exit(0);
}
}
