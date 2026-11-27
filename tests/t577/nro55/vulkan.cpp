#include "t609_vulkan_trace.h"
#include <cassert>
#include <vector>
#include <string>
#include <fstream>
#include <thread>
#define OK(x) assert((x)==VK_SUCCESS)
struct Dispatcher {
PFN_vkGetBufferDeviceAddress vkGetBufferDeviceAddress{};
PFN_vkCmdClearColorImage vkCmdClearColorImage{};
PFN_vkCmdBeginRendering vkCmdBeginRendering{};
PFN_vkCmdEndRendering vkCmdEndRendering{};

PFN_vkResetDescriptorPool vkResetDescriptorPool{};
PFN_vkDestroyDescriptorPool vkDestroyDescriptorPool{};
PFN_vkResetCommandBuffer vkResetCommandBuffer{};

PFN_vkAllocateMemory vkAllocateMemory{};
PFN_vkFreeMemory vkFreeMemory{};
PFN_vkBindBufferMemory vkBindBufferMemory{};
PFN_vkBindImageMemory vkBindImageMemory{};
PFN_vkBindBufferMemory2 vkBindBufferMemory2{};
PFN_vkBindImageMemory2 vkBindImageMemory2{};

PFN_vkCreateBufferView vkCreateBufferView{};
PFN_vkDestroyBufferView vkDestroyBufferView{};
PFN_vkCreateBuffer vkCreateBuffer{};
PFN_vkDestroyBuffer vkDestroyBuffer{};
PFN_vkCreateImage vkCreateImage{};
PFN_vkDestroyImage vkDestroyImage{};
PFN_vkCreateImageView vkCreateImageView{};
PFN_vkDestroyImageView vkDestroyImageView{};
PFN_vkCreateShaderModule vkCreateShaderModule{};
PFN_vkDestroyShaderModule vkDestroyShaderModule{};
PFN_vkCreateComputePipelines vkCreateComputePipelines{};
PFN_vkCreateGraphicsPipelines vkCreateGraphicsPipelines{};
PFN_vkDestroyPipeline vkDestroyPipeline{};
PFN_vkUpdateDescriptorSets vkUpdateDescriptorSets{};
PFN_vkCmdBindPipeline vkCmdBindPipeline{};
PFN_vkCmdBindDescriptorSets vkCmdBindDescriptorSets{};
PFN_vkCmdPushConstants vkCmdPushConstants{};
PFN_vkCmdDispatch vkCmdDispatch{};
PFN_vkCmdDispatchIndirect vkCmdDispatchIndirect{};
PFN_vkCmdDraw vkCmdDraw{};
PFN_vkCmdDrawIndexed vkCmdDrawIndexed{};
PFN_vkCmdDrawIndirect vkCmdDrawIndirect{};
PFN_vkCmdDrawIndexedIndirect vkCmdDrawIndexedIndirect{};
PFN_vkCmdCopyBuffer vkCmdCopyBuffer{};
PFN_vkCmdFillBuffer vkCmdFillBuffer{};
PFN_vkCmdCopyBufferToImage vkCmdCopyBufferToImage{};
PFN_vkCmdCopyImageToBuffer vkCmdCopyImageToBuffer{};
PFN_vkCmdCopyImage vkCmdCopyImage{};
PFN_vkCmdBlitImage vkCmdBlitImage{};
PFN_vkCmdResolveImage vkCmdResolveImage{};
PFN_vkCmdPipelineBarrier vkCmdPipelineBarrier{};
PFN_vkQueueSubmit vkQueueSubmit{};
PFN_vkGetSemaphoreCounterValue vkGetSemaphoreCounterValue{};
PFN_vkAllocateDescriptorSets vkAllocateDescriptorSets{};
PFN_vkFreeDescriptorSets vkFreeDescriptorSets{};
PFN_vkCmdPushDescriptorSetKHR vkCmdPushDescriptorSetKHR{};
PFN_vkCmdPipelineBarrier2 vkCmdPipelineBarrier2{};
PFN_vkCmdBindIndexBuffer vkCmdBindIndexBuffer{};
PFN_vkCmdBindVertexBuffers vkCmdBindVertexBuffers{};
PFN_vkCmdBindVertexBuffers2 vkCmdBindVertexBuffers2{};
PFN_vkCmdDrawIndirectCount vkCmdDrawIndirectCount{};
PFN_vkCmdDrawIndexedIndirectCount vkCmdDrawIndexedIndirectCount{};
PFN_vkGetDeviceProcAddr vkGetDeviceProcAddr=::vkGetDeviceProcAddr;
};

extern "C" void t33_fatal(const char*,int32_t);
int main(){
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_3;
 VkInstanceCreateInfo ii{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ii.pApplicationInfo=&app;VkInstance inst;OK(vkCreateInstance(&ii,nullptr,&inst));
 unsigned n=1;VkPhysicalDevice phy;OK(vkEnumeratePhysicalDevices(inst,&n,&phy));uint32_t nc=0;vkGetPhysicalDeviceQueueFamilyProperties(phy,&nc,nullptr);std::vector<VkQueueFamilyProperties> families(nc);vkGetPhysicalDeviceQueueFamilyProperties(phy,&nc,families.data());unsigned family=0;while(!(families[family].queueFlags&VK_QUEUE_COMPUTE_BIT))++family;
 float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
 VkPhysicalDeviceSynchronization2Features sync{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SYNCHRONIZATION_2_FEATURES};sync.synchronization2=true;
 VkPhysicalDeviceTimelineSemaphoreFeatures timeline{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES};timeline.timelineSemaphore=true;timeline.pNext=&sync;
 const char* ext="VK_KHR_push_descriptor";VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.pNext=&timeline;di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;di.enabledExtensionCount=1;di.ppEnabledExtensionNames=&ext;VkDevice device;OK(vkCreateDevice(phy,&di,nullptr,&device));VkQueue queue;vkGetDeviceQueue(device,family,0,&queue);
 Dispatcher d;
 d.vkCreateBuffer=reinterpret_cast<PFN_vkCreateBuffer>(vkGetDeviceProcAddr(device,"vkCreateBuffer"));
d.vkDestroyBuffer=reinterpret_cast<PFN_vkDestroyBuffer>(vkGetDeviceProcAddr(device,"vkDestroyBuffer"));
d.vkCreateImage=reinterpret_cast<PFN_vkCreateImage>(vkGetDeviceProcAddr(device,"vkCreateImage"));
d.vkDestroyImage=reinterpret_cast<PFN_vkDestroyImage>(vkGetDeviceProcAddr(device,"vkDestroyImage"));
d.vkCreateImageView=reinterpret_cast<PFN_vkCreateImageView>(vkGetDeviceProcAddr(device,"vkCreateImageView"));
d.vkDestroyImageView=reinterpret_cast<PFN_vkDestroyImageView>(vkGetDeviceProcAddr(device,"vkDestroyImageView"));
d.vkCreateShaderModule=reinterpret_cast<PFN_vkCreateShaderModule>(vkGetDeviceProcAddr(device,"vkCreateShaderModule"));
d.vkDestroyShaderModule=reinterpret_cast<PFN_vkDestroyShaderModule>(vkGetDeviceProcAddr(device,"vkDestroyShaderModule"));
d.vkCreateComputePipelines=reinterpret_cast<PFN_vkCreateComputePipelines>(vkGetDeviceProcAddr(device,"vkCreateComputePipelines"));
d.vkCreateGraphicsPipelines=reinterpret_cast<PFN_vkCreateGraphicsPipelines>(vkGetDeviceProcAddr(device,"vkCreateGraphicsPipelines"));
d.vkDestroyPipeline=reinterpret_cast<PFN_vkDestroyPipeline>(vkGetDeviceProcAddr(device,"vkDestroyPipeline"));
d.vkUpdateDescriptorSets=reinterpret_cast<PFN_vkUpdateDescriptorSets>(vkGetDeviceProcAddr(device,"vkUpdateDescriptorSets"));
d.vkCmdBindPipeline=reinterpret_cast<PFN_vkCmdBindPipeline>(vkGetDeviceProcAddr(device,"vkCmdBindPipeline"));
d.vkCmdBindDescriptorSets=reinterpret_cast<PFN_vkCmdBindDescriptorSets>(vkGetDeviceProcAddr(device,"vkCmdBindDescriptorSets"));
d.vkCmdPushConstants=reinterpret_cast<PFN_vkCmdPushConstants>(vkGetDeviceProcAddr(device,"vkCmdPushConstants"));
d.vkCmdDispatch=reinterpret_cast<PFN_vkCmdDispatch>(vkGetDeviceProcAddr(device,"vkCmdDispatch"));
d.vkCmdDispatchIndirect=reinterpret_cast<PFN_vkCmdDispatchIndirect>(vkGetDeviceProcAddr(device,"vkCmdDispatchIndirect"));
d.vkCmdDraw=reinterpret_cast<PFN_vkCmdDraw>(vkGetDeviceProcAddr(device,"vkCmdDraw"));
d.vkCmdDrawIndexed=reinterpret_cast<PFN_vkCmdDrawIndexed>(vkGetDeviceProcAddr(device,"vkCmdDrawIndexed"));
d.vkCmdDrawIndirect=reinterpret_cast<PFN_vkCmdDrawIndirect>(vkGetDeviceProcAddr(device,"vkCmdDrawIndirect"));
d.vkCmdDrawIndexedIndirect=reinterpret_cast<PFN_vkCmdDrawIndexedIndirect>(vkGetDeviceProcAddr(device,"vkCmdDrawIndexedIndirect"));
d.vkCmdCopyBuffer=reinterpret_cast<PFN_vkCmdCopyBuffer>(vkGetDeviceProcAddr(device,"vkCmdCopyBuffer"));
d.vkCmdFillBuffer=reinterpret_cast<PFN_vkCmdFillBuffer>(vkGetDeviceProcAddr(device,"vkCmdFillBuffer"));
d.vkCmdCopyBufferToImage=reinterpret_cast<PFN_vkCmdCopyBufferToImage>(vkGetDeviceProcAddr(device,"vkCmdCopyBufferToImage"));
d.vkCmdCopyImageToBuffer=reinterpret_cast<PFN_vkCmdCopyImageToBuffer>(vkGetDeviceProcAddr(device,"vkCmdCopyImageToBuffer"));
d.vkCmdCopyImage=reinterpret_cast<PFN_vkCmdCopyImage>(vkGetDeviceProcAddr(device,"vkCmdCopyImage"));
d.vkCmdBlitImage=reinterpret_cast<PFN_vkCmdBlitImage>(vkGetDeviceProcAddr(device,"vkCmdBlitImage"));
d.vkCmdResolveImage=reinterpret_cast<PFN_vkCmdResolveImage>(vkGetDeviceProcAddr(device,"vkCmdResolveImage"));
d.vkCmdPipelineBarrier=reinterpret_cast<PFN_vkCmdPipelineBarrier>(vkGetDeviceProcAddr(device,"vkCmdPipelineBarrier"));
d.vkQueueSubmit=reinterpret_cast<PFN_vkQueueSubmit>(vkGetDeviceProcAddr(device,"vkQueueSubmit"));
d.vkGetSemaphoreCounterValue=reinterpret_cast<PFN_vkGetSemaphoreCounterValue>(vkGetDeviceProcAddr(device,"vkGetSemaphoreCounterValue"));
d.vkAllocateDescriptorSets=reinterpret_cast<PFN_vkAllocateDescriptorSets>(vkGetDeviceProcAddr(device,"vkAllocateDescriptorSets"));
d.vkFreeDescriptorSets=reinterpret_cast<PFN_vkFreeDescriptorSets>(vkGetDeviceProcAddr(device,"vkFreeDescriptorSets"));
d.vkCmdPushDescriptorSetKHR=reinterpret_cast<PFN_vkCmdPushDescriptorSetKHR>(vkGetDeviceProcAddr(device,"vkCmdPushDescriptorSetKHR"));
d.vkCmdPipelineBarrier2=reinterpret_cast<PFN_vkCmdPipelineBarrier2>(vkGetDeviceProcAddr(device,"vkCmdPipelineBarrier2"));
d.vkCmdBindIndexBuffer=reinterpret_cast<PFN_vkCmdBindIndexBuffer>(vkGetDeviceProcAddr(device,"vkCmdBindIndexBuffer"));
d.vkCmdBindVertexBuffers=reinterpret_cast<PFN_vkCmdBindVertexBuffers>(vkGetDeviceProcAddr(device,"vkCmdBindVertexBuffers"));
d.vkCmdBindVertexBuffers2=reinterpret_cast<PFN_vkCmdBindVertexBuffers2>(vkGetDeviceProcAddr(device,"vkCmdBindVertexBuffers2"));
d.vkCmdDrawIndirectCount=reinterpret_cast<PFN_vkCmdDrawIndirectCount>(vkGetDeviceProcAddr(device,"vkCmdDrawIndirectCount"));
d.vkCmdDrawIndexedIndirectCount=reinterpret_cast<PFN_vkCmdDrawIndexedIndirectCount>(vkGetDeviceProcAddr(device,"vkCmdDrawIndexedIndirectCount"));
 d.vkCreateBufferView=reinterpret_cast<PFN_vkCreateBufferView>(vkGetDeviceProcAddr(device,"vkCreateBufferView"));d.vkDestroyBufferView=reinterpret_cast<PFN_vkDestroyBufferView>(vkGetDeviceProcAddr(device,"vkDestroyBufferView"));
 d.vkAllocateMemory=reinterpret_cast<PFN_vkAllocateMemory>(vkGetDeviceProcAddr(device,"vkAllocateMemory"));
d.vkFreeMemory=reinterpret_cast<PFN_vkFreeMemory>(vkGetDeviceProcAddr(device,"vkFreeMemory"));
d.vkBindBufferMemory=reinterpret_cast<PFN_vkBindBufferMemory>(vkGetDeviceProcAddr(device,"vkBindBufferMemory"));
d.vkBindImageMemory=reinterpret_cast<PFN_vkBindImageMemory>(vkGetDeviceProcAddr(device,"vkBindImageMemory"));
d.vkBindBufferMemory2=reinterpret_cast<PFN_vkBindBufferMemory2>(vkGetDeviceProcAddr(device,"vkBindBufferMemory2"));
d.vkBindImageMemory2=reinterpret_cast<PFN_vkBindImageMemory2>(vkGetDeviceProcAddr(device,"vkBindImageMemory2"));
d.vkResetDescriptorPool=reinterpret_cast<PFN_vkResetDescriptorPool>(vkGetDeviceProcAddr(device,"vkResetDescriptorPool"));
d.vkDestroyDescriptorPool=reinterpret_cast<PFN_vkDestroyDescriptorPool>(vkGetDeviceProcAddr(device,"vkDestroyDescriptorPool"));
d.vkResetCommandBuffer=reinterpret_cast<PFN_vkResetCommandBuffer>(vkGetDeviceProcAddr(device,"vkResetCommandBuffer"));
d.vkCmdClearColorImage=reinterpret_cast<PFN_vkCmdClearColorImage>(vkGetDeviceProcAddr(device,"vkCmdClearColorImage"));
d.vkCmdBeginRendering=reinterpret_cast<PFN_vkCmdBeginRendering>(vkGetDeviceProcAddr(device,"vkCmdBeginRendering"));
d.vkCmdEndRendering=reinterpret_cast<PFN_vkCmdEndRendering>(vkGetDeviceProcAddr(device,"vkCmdEndRendering"));
d.vkGetBufferDeviceAddress=reinterpret_cast<PFN_vkGetBufferDeviceAddress>(vkGetDeviceProcAddr(device,"vkGetBufferDeviceAddress"));T609::Install(d);
 auto create=reinterpret_cast<PFN_vkCreateBuffer>(d.vkGetDeviceProcAddr(device,"vkCreateBuffer"));assert(create==T609::Hook_vkCreateBuffer);
 VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=256;bi.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT;
 VkBuffer a,b;OK(create(device,&bi,nullptr,&a));OK(d.vkCreateBuffer(device,&bi,nullptr,&b));
 VkMemoryRequirements req;vkGetBufferMemoryRequirements(device,a,&req);VkPhysicalDeviceMemoryProperties props;vkGetPhysicalDeviceMemoryProperties(phy,&props);unsigned mt=0;while(!(req.memoryTypeBits&(1u<<mt)) || !(props.memoryTypes[mt].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT))++mt;
 VkMemoryAllocateInfo mi{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};mi.memoryTypeIndex=mt;mi.allocationSize=req.size;VkDeviceMemory ma,mb;OK(d.vkAllocateMemory(device,&mi,nullptr,&ma));OK(d.vkAllocateMemory(device,&mi,nullptr,&mb));OK(d.vkBindBufferMemory(device,a,ma,0));OK(d.vkBindBufferMemory(device,b,mb,0));
 const uint32_t spv[]={0x07230203,0x00010000,0,6,0,0x00020011,1,0x0003000e,0,1,0x0005000f,5,4,0x6e69616d,0,0x00060010,4,17,1,1,1,0x00020013,1,0x00030021,2,1,0x00050036,1,4,0,2,0x000200f8,5,0x000100fd,0x00010038};
 VkShaderModuleCreateInfo smi{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};smi.codeSize=sizeof spv;smi.pCode=spv;VkShaderModule shader;OK(d.vkCreateShaderModule(device,&smi,nullptr,&shader));
 VkDescriptorSetLayoutBinding lb{};lb.binding=0;lb.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;lb.descriptorCount=1;lb.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;
 VkDescriptorSetLayoutCreateInfo li{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};li.bindingCount=1;li.pBindings=&lb;VkDescriptorSetLayout layout,pushLayout;OK(vkCreateDescriptorSetLayout(device,&li,nullptr,&layout));li.flags=VK_DESCRIPTOR_SET_LAYOUT_CREATE_PUSH_DESCRIPTOR_BIT_KHR;OK(vkCreateDescriptorSetLayout(device,&li,nullptr,&pushLayout));
 VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=1;pli.pSetLayouts=&layout;VkPipelineLayout pl,pushPl;OK(vkCreatePipelineLayout(device,&pli,nullptr,&pl));pli.pSetLayouts=&pushLayout;OK(vkCreatePipelineLayout(device,&pli,nullptr,&pushPl));
 VkComputePipelineCreateInfo ci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};ci.layout=pl;ci.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;ci.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT;ci.stage.module=shader;ci.stage.pName="main";VkPipeline pipeline,pushPipeline;OK(d.vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&ci,nullptr,&pipeline));ci.layout=pushPl;OK(d.vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&ci,nullptr,&pushPipeline));
 VkDescriptorPoolSize size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};VkDescriptorPoolCreateInfo dpi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dpi.maxSets=1;dpi.poolSizeCount=1;dpi.pPoolSizes=&size;VkDescriptorPool dp;OK(vkCreateDescriptorPool(device,&dpi,nullptr,&dp));
 VkDescriptorSetAllocateInfo dai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};dai.descriptorPool=dp;dai.descriptorSetCount=1;dai.pSetLayouts=&layout;VkDescriptorSet set;OK(d.vkAllocateDescriptorSets(device,&dai,&set));VkDescriptorBufferInfo dbi{a,16,64};VkWriteDescriptorSet write{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};write.dstSet=set;write.dstBinding=0;write.descriptorCount=1;write.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;write.pBufferInfo=&dbi;d.vkUpdateDescriptorSets(device,1,&write,0,nullptr);
 VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pi.queueFamilyIndex=family;VkCommandPool pool;OK(vkCreateCommandPool(device,&pi,nullptr,&pool));VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ai.commandPool=pool;ai.commandBufferCount=1;ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;VkCommandBuffer cmd;OK(vkAllocateCommandBuffers(device,&ai,&cmd)); VkSemaphoreTypeCreateInfo ti{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO};ti.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE;VkSemaphoreCreateInfo sci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};sci.pNext=&ti;VkSemaphore sem;OK(vkCreateSemaphore(device,&sci,nullptr,&sem));T609::SetContext(cmd,T609::ID(queue),1,T609::ID(sem));
 VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};OK(vkBeginCommandBuffer(cmd,&begin));
 d.vkCmdFillBuffer(cmd,a,0,256,0x12345678);
 VkBufferMemoryBarrier2 bar{VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER_2};bar.srcStageMask=VK_PIPELINE_STAGE_2_TRANSFER_BIT;bar.dstStageMask=VK_PIPELINE_STAGE_2_TRANSFER_BIT;bar.srcAccessMask=VK_ACCESS_2_TRANSFER_WRITE_BIT;bar.dstAccessMask=VK_ACCESS_2_TRANSFER_READ_BIT;bar.buffer=a;bar.offset=0;bar.size=256;bar.srcQueueFamilyIndex=bar.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;VkDependencyInfo dep{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};dep.bufferMemoryBarrierCount=1;dep.pBufferMemoryBarriers=&bar;d.vkCmdPipelineBarrier2(cmd,&dep);
 VkBufferCopy copy{0,0,256};d.vkCmdCopyBuffer(cmd,a,b,1,&copy);
 bar.dstStageMask=VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT;bar.dstAccessMask=VK_ACCESS_2_SHADER_READ_BIT;d.vkCmdPipelineBarrier2(cmd,&dep);
 d.vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);d.vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,nullptr);d.vkCmdDispatch(cmd,2,3,1);
 d.vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pushPipeline);dbi={b,32,96};write.dstSet=VK_NULL_HANDLE;d.vkCmdPushDescriptorSetKHR(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pushPl,0,1,&write);d.vkCmdDispatch(cmd,4,1,1);
 OK(vkEndCommandBuffer(cmd));
 uint64_t one=1;VkTimelineSemaphoreSubmitInfo ts{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};ts.signalSemaphoreValueCount=1;ts.pSignalSemaphoreValues=&one;VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.pNext=&ts;si.commandBufferCount=1;si.pCommandBuffers=&cmd;si.signalSemaphoreCount=1;si.pSignalSemaphores=&sem;OK(d.vkQueueSubmit(queue,1,&si,VK_NULL_HANDLE));
 VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO};wi.semaphoreCount=1;wi.pSemaphores=&sem;wi.pValues=&one;OK(vkWaitSemaphores(device,&wi,10000000000ull));uint64_t completed;OK(d.vkGetSemaphoreCounterValue(device,sem,&completed));assert(completed==1);
 // Real dependency-only submit: waiting and signalling the same timeline.
 uint64_t two=2;VkPipelineStageFlags stage=VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;ts.waitSemaphoreValueCount=1;ts.pWaitSemaphoreValues=&one;ts.pSignalSemaphoreValues=&two;si.commandBufferCount=0;si.waitSemaphoreCount=1;si.pWaitSemaphores=&sem;si.pWaitDstStageMask=&stage;OK(d.vkQueueSubmit(queue,1,&si,VK_NULL_HANDLE));wi.pValues=&two;OK(vkWaitSemaphores(device,&wi,10000000000ull));OK(d.vkGetSemaphoreCounterValue(device,sem,&completed));assert(completed==2);
 void* mapped;OK(vkMapMemory(device,mb,0,VK_WHOLE_SIZE,0,&mapped));VkMappedMemoryRange mr{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};mr.memory=mb;mr.size=VK_WHOLE_SIZE;OK(vkInvalidateMappedMemoryRanges(device,1,&mr));assert(static_cast<uint32_t*>(mapped)[0]==0x12345678);vkUnmapMemory(device,mb);
 auto generation=T609::GenerationOf(T609::Buffer,T609::ID(a));
 // Diagnostic-only invalid range/lifetime, never forwarded to Vulkan.
 T609::Use(cmd,T609::Buffer,T609::ID(a),255,2,generation);
 d.vkDestroyBuffer(device,a,nullptr);T609::Use(cmd,T609::Buffer,T609::ID(a),0,1,generation);
 d.vkDestroyBuffer(device,b,nullptr);d.vkDestroyPipeline(device,pipeline,nullptr);d.vkDestroyPipeline(device,pushPipeline,nullptr);d.vkDestroyShaderModule(device,shader,nullptr);d.vkFreeMemory(device,ma,nullptr);d.vkFreeMemory(device,mb,nullptr);
 // Inject failure at the downstream boundary, not in the driver. No GPU operation.
 auto downstream=T609::real_vkQueueSubmit;
 T609::real_vkQueueSubmit=+[](VkQueue,uint32_t,const VkSubmitInfo*,VkFence)->VkResult{return VK_ERROR_DEVICE_LOST;};
 assert(d.vkQueueSubmit(queue,1,&si,VK_NULL_HANDLE)==VK_ERROR_DEVICE_LOST);
 T609::real_vkQueueSubmit=downstream;
 // FATAL_SETUP
 auto callsBeforeFatal=T609::forwarded.load();t33_fatal("T609_PC_injected_fatal",-4);assert(T609::forwarded.load()==callsBeforeFatal);
 std::ifstream input("FATAL_PATH");std::string fatal((std::istreambuf_iterator<char>(input)),{});
 for(auto required:{"T55_CPU snapshot=1","name=vkCmdDispatch","name=work_binding","name=pipeline_shaders","name=vkCmdCopyBuffer","name=buffer_barrier2","name=submit_wait","name=submit_result","kind=6 name=complete_observed","fault=8","fault=2","completed=2","words=fffffffffffffffc"})assert(fatal.find(required)!=std::string::npos);
 assert(T55::trace.frozen.load());auto total=T55::trace.total;T609::Command("after_fatal",cmd,{});assert(T55::trace.total==total);
 std::ofstream output("capture.log");output<<fatal;
 puts("PASS Vulkan real fill/copy/barrier2, descriptor dispatch + internal push descriptor dispatch, pipeline SPIR-V identity, timeline dependencies, completed ticks, injected CPU range/lifetime and integrated CPU fatal");
 vkDestroyDescriptorPool(device,dp,nullptr);vkDestroyPipelineLayout(device,pl,nullptr);vkDestroyPipelineLayout(device,pushPl,nullptr);vkDestroyDescriptorSetLayout(device,layout,nullptr);vkDestroyDescriptorSetLayout(device,pushLayout,nullptr);vkDestroyCommandPool(device,pool,nullptr);vkDestroySemaphore(device,sem,nullptr);vkDestroyDevice(device,nullptr);vkDestroyInstance(inst,nullptr);
}
