// SPDX-License-Identifier: GPL-2.0-or-later
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#define VULKAN_HPP_NO_EXCEPTIONS
#include <vulkan/vulkan.hpp>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
#include "render116.h"
#include <cassert>
using namespace Blackbox116;
static unsigned calls{};
static VKAPI_ATTR void VKAPI_CALL Copy(VkCommandBuffer,VkBuffer,VkBuffer,uint32_t n,const VkBufferCopy* r){++calls;assert(n==1&&r[0].srcOffset==UINT64_MAX-3&&r[0].size==8);}
static VKAPI_ATTR void VKAPI_CALL Fill(VkCommandBuffer,VkBuffer,VkDeviceSize o,VkDeviceSize n,uint32_t v){++calls;assert(o==60&&n==8&&v==17);}
static VKAPI_ATTR void VKAPI_CALL Barrier(VkCommandBuffer,const VkDependencyInfo* p){++calls;assert(p->imageMemoryBarrierCount==1);}
int main(int argc,char** argv){
 VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdCopyBuffer=Copy;VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdFillBuffer=Fill;VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdPipelineBarrier2=Barrier;
 vk::Buffer b{(VkBuffer)0x1000};vk::Image image{(VkImage)0x2000};Create(1,Id(b),64);Create(3,Id(image));
 assert(Bounds(0,64,Lookup(1,Id(b)))==0);assert(Bounds(64,1,Lookup(1,Id(b)))==2);assert(Bounds(UINT64_MAX-3,8,Lookup(1,Id(b)))==4);
 assert(Bounds(0,1,Resource{})==1);
 Command cmd(vk::CommandBuffer{(VkCommandBuffer)0x3000});
 vk::BufferCopy copy{UINT64_MAX-3,0,8};cmd.copyBuffer(b,b,copy);cmd.fillBuffer(b,60,8,17);
 vk::ImageMemoryBarrier2 barrier;barrier.oldLayout=vk::ImageLayout::eUndefined;barrier.newLayout=vk::ImageLayout::eTransferDstOptimal;barrier.image=image;barrier.subresourceRange=vk::ImageSubresourceRange(vk::ImageAspectFlagBits::eColor,2,3,4,5);
 vk::DependencyInfo dep;dep.imageMemoryBarrierCount=1;dep.pImageMemoryBarriers=&barrier;cmd.pipelineBarrier2(dep);assert(calls==3);
 CommandRow row;commands.Read(0,row);assert(row.flags&4);commands.Read(1,row);assert(row.flags&2);commands.Read(2,row);assert(row.opcode==10&&row.dst.handle==Id(image));
 vk::ImageMemoryBarrier2 captured;std::memcpy(&captured,row.parameters.data(),sizeof(captured));assert(captured.subresourceRange.baseMipLevel==2&&captured.subresourceRange.layerCount==5);
 auto start=ClockNs();Observed(123,1);Observation o;assert(observations.Read(0,o));assert(o.tick==123&&o.cpu_ns>=start&&o.cpu_ns<=ClockNs());
 vk::ImageView view{(VkImageView)0x4000};Create(2,Id(view),64,0,Id(image));
 vk::RenderingAttachmentInfo attachment;attachment.imageView=view;attachment.loadOp=vk::AttachmentLoadOp::eClear;attachment.clearValue.color.float32[0]=0.75f;
 vk::RenderingInfo rendering;rendering.colorAttachmentCount=1;rendering.pColorAttachments=&attachment;rendering.layerCount=1;
 Rendering(rendering);commands.Read(3,row);assert(row.opcode==13&&row.src.handle==Id(view));
 assert(Journal115::io_errors==0&&Journal115::records==0);
 if(argc==2){Start(argv[1]);Dump("test/DeviceLost/submit");}
 std::puts("PASS unchanged forwarded copy/fill/barrier; overflow and bounds log only; effective image subresources; monotonic completion observation; no I/O");
}
