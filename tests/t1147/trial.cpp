// Host semantics harness only. This deliberately cannot run on Switch or authorize an NRO.
#include <vulkan/vulkan.h>
#include "oracle.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <vector>
#include <string>
static void Abort(const char* step, int result) {
    std::fprintf(stderr,"ABORT step=%s result=%d; no retry, no escalation\n",step,result);
    std::fflush(nullptr); std::_Exit(1); // No wait-idle/destruction after a failed wait.
}
static void Check(VkResult r, const char* step) { if(r!=VK_SUCCESS) Abort(step,r); }
static std::vector<uint32_t> Read(const char* path) {
    std::ifstream f(path,std::ios::binary|std::ios::ate); if(!f) Abort(path,-1);
    size_t size=size_t(f.tellg()); if(size%4) Abort(path,-2);
    std::vector<uint32_t> data(size/4); f.seekg(0);f.read((char*)data.data(),size);
    if(!f) Abort(path,-3);
    return data;
}
int main(int argc,char** argv) {
    if(argc!=4 || (std::string(argv[1])!="A" && std::string(argv[1])!="B")) return 2;
    const bool use_private=std::string(argv[1])=="B"; // Frozen before ANY Vulkan object.
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO}; app.apiVersion=VK_API_VERSION_1_1;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;
    VkInstance inst;Check(vkCreateInstance(&ici,nullptr,&inst),"instance");
    uint32_t count=0;Check(vkEnumeratePhysicalDevices(inst,&count,nullptr),"devices");
    if(!count) Abort("no device",-1);
    std::vector<VkPhysicalDevice> devices(count);Check(vkEnumeratePhysicalDevices(inst,&count,devices.data()),"devices");
    VkPhysicalDevice phys=devices[0]; VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(phys,&props);
    if(!std::strstr(props.deviceName,"llvmpipe")) Abort("host test requires llvmpipe",-1);
    vkGetPhysicalDeviceQueueFamilyProperties(phys,&count,nullptr);std::vector<VkQueueFamilyProperties> families(count);
    vkGetPhysicalDeviceQueueFamilyProperties(phys,&count,families.data()); uint32_t family=count;
    for(uint32_t i=0;i<count;++i) if(families[i].queueFlags&VK_QUEUE_COMPUTE_BIT) {family=i;break;}
    if(family==count) Abort("compute family",-1);
    float priority=1;VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    qci.queueFamilyIndex=family;qci.queueCount=1;qci.pQueuePriorities=&priority;
    VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dci.queueCreateInfoCount=1;dci.pQueueCreateInfos=&qci;
    VkDevice dev;Check(vkCreateDevice(phys,&dci,nullptr,&dev),"device");VkQueue queue;vkGetDeviceQueue(dev,family,0,&queue);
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
    for(unsigned i=0;i<2;++i){auto code=Read(argv[2+i]);VkShaderModuleCreateInfo sci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};sci.codeSize=code.size()*4;sci.pCode=code.data();
        Check(vkCreateShaderModule(dev,&sci,nullptr,&modules[i]),"shader");VkComputePipelineCreateInfo ci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};ci.layout=pipeline_layout;
        ci.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;ci.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT;ci.stage.module=modules[i];ci.stage.pName="main";
        Check(vkCreateComputePipelines(dev,cache,1,&ci,nullptr,&pipelines[i]),"pipeline");}
    VkDescriptorPoolSize pool_size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};VkDescriptorPoolCreateInfo dpci{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dpci.maxSets=1;dpci.poolSizeCount=1;dpci.pPoolSizes=&pool_size;
    VkDescriptorPool pool;Check(vkCreateDescriptorPool(dev,&dpci,nullptr,&pool),"descriptor pool");VkDescriptorSetAllocateInfo dsai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};dsai.descriptorPool=pool;dsai.descriptorSetCount=1;dsai.pSetLayouts=&layout;
    VkDescriptorSet set;Check(vkAllocateDescriptorSets(dev,&dsai,&set),"set");VkDescriptorBufferInfo bi{buffer,0,256};VkWriteDescriptorSet write{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};write.dstSet=set;write.descriptorCount=1;write.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;write.pBufferInfo=&bi;vkUpdateDescriptorSets(dev,1,&write,0,nullptr);
    VkCommandPoolCreateInfo cpci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};cpci.queueFamilyIndex=family;VkCommandPool cmdpool;Check(vkCreateCommandPool(dev,&cpci,nullptr,&cmdpool),"command pool");
    VkCommandBufferAllocateInfo cbai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cbai.commandPool=cmdpool;cbai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cbai.commandBufferCount=1;VkCommandBuffer cmd;Check(vkAllocateCommandBuffers(dev,&cbai,&cmd),"command buffer");VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};Check(vkBeginCommandBuffer(cmd,&begin),"begin");
    VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER};barrier.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_SHADER_READ_BIT;
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,1,&barrier,0,nullptr,0,nullptr);
    vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipelines[use_private]);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline_layout,0,1,&set,0,nullptr);vkCmdDispatch(cmd,1,1,1);
    barrier.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_HOST_READ_BIT;vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,nullptr,0,nullptr);Check(vkEndCommandBuffer(cmd),"end");
    VkFenceCreateInfo fci{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;Check(vkCreateFence(dev,&fci,nullptr,&fence),"fence");VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};submit.commandBufferCount=1;submit.pCommandBuffers=&cmd;Check(vkQueueSubmit(queue,1,&submit,fence),"submit");
    Check(vkWaitForFences(dev,1,&fence,VK_TRUE,SlmTrial::TimeoutNs),"final wait"); // Never inspect mapped output on failure.
    Check(vkInvalidateMappedMemoryRanges(dev,1,&range),"invalidate");
    for(uint32_t i=0;i<32;++i) if(words[i]!=0x9e3779b9u*(i+1)||words[32+i]!=SlmTrial::Expected(0x9e3779b9u*(i+1),use_private)) Abort("incorrect output",int(i));
    std::printf("PASS host semantics arm=%c pipelines=2 groups=1 lanes=32 source_private_bytes=256 allocation=%llu native_SLM=UNPROVEN\n",use_private?'B':'A',(unsigned long long)req.size);
    vkDestroyFence(dev,fence,nullptr);vkDestroyCommandPool(dev,cmdpool,nullptr);vkDestroyDescriptorPool(dev,pool,nullptr);
    for(unsigned i=0;i<2;++i){vkDestroyPipeline(dev,pipelines[i],nullptr);vkDestroyShaderModule(dev,modules[i],nullptr);}vkDestroyPipelineCache(dev,cache,nullptr);vkDestroyPipelineLayout(dev,pipeline_layout,nullptr);vkDestroyDescriptorSetLayout(dev,layout,nullptr);vkUnmapMemory(dev,memory);vkDestroyBuffer(dev,buffer,nullptr);vkFreeMemory(dev,memory,nullptr);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);
}
