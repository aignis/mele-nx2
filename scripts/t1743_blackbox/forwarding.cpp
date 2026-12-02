#include "renderer_lab_impl.h"
#include <vulkan/vulkan.hpp>
#include "commands116.h"
#include "capture116.h"
#include "render116.h"
#include <cassert>
#include <string>
static std::string calls;
#define CB assert(c==VkCommandBuffer(0x1234))
extern "C" {
void vkCmdCopyBuffer(VkCommandBuffer c,VkBuffer s,VkBuffer d,uint32_t n,const VkBufferCopy* r){CB;assert(s==VkBuffer(1)&&d==VkBuffer(2)&&n==1&&r->srcOffset==7&&r->dstOffset==8&&r->size==9);calls+='a';}
void vkCmdFillBuffer(VkCommandBuffer c,VkBuffer d,VkDeviceSize o,VkDeviceSize z,uint32_t v){CB;assert(d==VkBuffer(2)&&o==7&&z==9&&v==42);calls+='b';}
void vkCmdUpdateBuffer(VkCommandBuffer c,VkBuffer d,VkDeviceSize o,VkDeviceSize z,const void* p){CB;assert(d==VkBuffer(2)&&o==0&&z==4&&*static_cast<const int*>(p)==17);calls+='c';}
void vkCmdCopyImage(VkCommandBuffer c,VkImage s,VkImageLayout sl,VkImage d,VkImageLayout dl,uint32_t n,const VkImageCopy* p){CB;assert(s==VkImage(3)&&d==VkImage(4)&&sl==VK_IMAGE_LAYOUT_GENERAL&&dl==sl&&n==1&&p->extent.width==11);calls+='d';}
void vkCmdCopyBufferToImage(VkCommandBuffer c,VkBuffer s,VkImage d,VkImageLayout l,uint32_t n,const VkBufferImageCopy* p){CB;assert(s==VkBuffer(1)&&d==VkImage(4)&&l==VK_IMAGE_LAYOUT_GENERAL&&n==1&&p->bufferOffset==32);calls+='e';}
void vkCmdCopyImageToBuffer(VkCommandBuffer c,VkImage s,VkImageLayout l,VkBuffer d,uint32_t n,const VkBufferImageCopy* p){CB;assert(s==VkImage(3)&&d==VkBuffer(2)&&l==VK_IMAGE_LAYOUT_GENERAL&&n==1&&p->bufferOffset==32);calls+='f';}
void vkCmdBlitImage(VkCommandBuffer c,VkImage s,VkImageLayout sl,VkImage d,VkImageLayout dl,uint32_t n,const VkImageBlit* p,VkFilter f){CB;assert(s==VkImage(3)&&d==VkImage(4)&&sl==VK_IMAGE_LAYOUT_GENERAL&&dl==sl&&n==1&&p->srcOffsets[1].x==13&&f==VK_FILTER_NEAREST);calls+='g';}
void vkCmdClearColorImage(VkCommandBuffer c,VkImage d,VkImageLayout l,const VkClearColorValue* v,uint32_t n,const VkImageSubresourceRange* r){CB;assert(d==VkImage(4)&&l==VK_IMAGE_LAYOUT_GENERAL&&v->uint32[0]==19&&n==1&&r->levelCount==1);calls+='h';}
void vkCmdClearDepthStencilImage(VkCommandBuffer c,VkImage d,VkImageLayout l,const VkClearDepthStencilValue* v,uint32_t n,const VkImageSubresourceRange* r){CB;assert(d==VkImage(4)&&l==VK_IMAGE_LAYOUT_GENERAL&&v->stencil==21&&n==1&&r->levelCount==1);calls+='i';}
void vkCmdPipelineBarrier2(VkCommandBuffer c,const VkDependencyInfo* p){CB;assert(p->bufferMemoryBarrierCount==1&&p->pBufferMemoryBarriers[0].offset==23&&p->imageMemoryBarrierCount==1);calls+='j';}
}
void check_frame(bool quiet){
 RendererLabV1Snapshot snap{};assert(renderer_lab_v1_snapshot(&snap,sizeof(snap))==0);auto old=snap.active_options;assert(renderer_lab_v1_request(quiet?RENDERER_LAB_V1_BLACKBOX_CAPTURE_DISABLED:0)==0);assert(!RendererLabBlackbox::Recording()==bool(old));RendererLabBlackbox::ApplyAtIdleBoundary();assert(!RendererLabBlackbox::Recording()==quiet);auto before=Blackbox116::commands.next.load();calls.clear();
 using namespace vk;Blackbox116::Command cmd{CommandBuffer(VkCommandBuffer(0x1234))};Buffer a{VkBuffer(1)},b{VkBuffer(2)};Image x{VkImage(3)},y{VkImage(4)};auto l=ImageLayout::eGeneral;
 cmd.copyBuffer(a,b,BufferCopy{7,8,9});cmd.fillBuffer(b,7,9,42);int data=17;cmd.updateBuffer(b,0,4,&data);
 ImageCopy ic{};ic.extent.width=11;cmd.copyImage(x,l,y,l,ic);BufferImageCopy bc{};bc.bufferOffset=32;cmd.copyBufferToImage(a,y,l,bc);cmd.copyImageToBuffer(x,l,b,bc);
 ImageBlit bl{};bl.srcOffsets[1].x=13;cmd.blitImage(x,l,y,l,bl,Filter::eNearest);
 ImageSubresourceRange sr{};sr.levelCount=1;ClearColorValue cv{};cv.uint32[0]=19;cmd.clearColorImage(y,l,cv,sr);cmd.clearDepthStencilImage(y,l,ClearDepthStencilValue{.depth=1,.stencil=21},sr);
 BufferMemoryBarrier2 bm{};bm.buffer=a;bm.offset=23;ImageMemoryBarrier2 im{};im.image=x;DependencyInfo di{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&bm,.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&im};cmd.pipelineBarrier2(di);

 auto dispatch_before=Blackbox116::dispatches.next.load(), events_before=Blackbox116::events.next.load(), observations_before=Blackbox116::observations.next.load();
 Blackbox116::Create(1,1,4096);Blackbox116::Address(1,0x12345000);
 const auto resource=Blackbox116::Lookup(1,1);assert(resource.generation&&resource.address==0x12345000&&resource.size==4096);
 Blackbox116::Life(2,1,1,0,4096,22,20);Blackbox116::Observed(20,1);
 std::array<vk::WriteDescriptorSet,0> writes{};struct Push {uint32_t x;}push{31};
 Blackbox116::Capture(22,20,vk::Pipeline(VkPipeline(8)),99,writes,push,false,1,2,3);
 assert(Blackbox116::dispatches.next.load()-dispatch_before==unsigned(!quiet));
 assert((Blackbox116::events.next.load()==events_before)==quiet);
 assert(Blackbox116::observations.next.load()-observations_before==unsigned(!quiet));
 assert(!VA1354::lost); // suppression must not poison functional BDA eligibility.
 assert(calls=="abcdefghij");assert((Blackbox116::commands.next==before)==quiet);
 VA1354::enabled=true;VA1354::allocator_bda=true;VA1354::Add(41,4096,0xfe000000,0,0,4096,0x20000,true,true,"T351");VA1354::Guest(41,0x400000,true);assert(Guard1357::import_seen);assert(VA1354::Eligible(0x20000,true));VA1354::Retire(41);assert(!VA1354::rows[0].live);
 std::puts(calls.c_str());
}

int main(){static_assert(sizeof(RendererLabV1Snapshot)==104);RendererLabV1Capabilities caps{};assert(renderer_lab_v1_capabilities(&caps,sizeof caps)==0&&caps.eligible_options==2&&caps.known_options==3);assert(renderer_lab_v1_request(1)==-2);assert(renderer_lab_v1_request(4)==-1);assert(RendererLabBlackbox::Recording());check_frame(false);check_frame(true);check_frame(false);check_frame(true);check_frame(false);}
