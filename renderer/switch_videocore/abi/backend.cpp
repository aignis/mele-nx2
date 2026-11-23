// SPDX-License-Identifier: GPL-3.0-or-later
// Initial synchronous backend: callers retain FIFO ownership; no hidden frame queue.
#ifdef T8B_SUBMIT_TEST
#include "backend_fixture.h"
#else
#ifdef __SWITCH__
#define u128 nx_u128
#include <switch.h>
#undef u128
#endif
#include <cerrno>
#include <cstdio>
#include <filesystem>
#include <memory>
#include <mutex>
#include <optional>
#include <vector>
#include <unistd.h>
#include "lift_videocore_abi.h"
#include "t8_guest_memory.h"
#include "common/elf_info.h"
#include "common/logging/log.h"
#include "core/memory.h"
#include "core/libraries/gnmdriver/gnmdriver_init.h"
#include "core/libraries/videoout/driver.h"
#include "sdl_window.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_swapchain.h"
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
void native_readback(VideoCore::Image&);
#endif
namespace {
void require(bool ok,const char* text){if(!ok)throw std::runtime_error(text);}
struct Registration {u64 address;Libraries::VideoOut::BufferAttributeGroup group;};
struct Context {
#ifdef __SWITCH__
 Frontend::WindowSDL window;
#else
 Frontend::WindowSDL& window;
 explicit Context(Frontend::WindowSDL& w):window(w){}
#endif
 Libraries::VideoOut::VideoOutPort port{};
 std::unique_ptr<Vulkan::Instance> instance;
 std::unique_ptr<Vulkan::Scheduler> scheduler;
 std::unique_ptr<AmdGpu::Liverpool> gpu;
 std::unique_ptr<Vulkan::Rasterizer> rasterizer;
 std::unique_ptr<Vulkan::Swapchain> swapchain;
 std::array<std::optional<Registration>,Libraries::VideoOut::MaxDisplayBuffers> buffers;
 bool faulted=false;
 void drain(){if(gpu){gpu->SubmitDone();gpu->WaitGpuIdle();}if(rasterizer)rasterizer->Finish();}
 ~Context(){gpu.reset();swapchain.reset();rasterizer.reset();scheduler.reset();instance.reset();}
};
std::mutex api_mutex;
std::unique_ptr<Context> context;
void log_error(const char* op,const char* error){std::fprintf(stderr,"T8B_ERROR %s: %s\n",op,error);Common::Log::Flush();std::fflush(stderr);}
bool range(u64 addr,u64 size){
#ifdef __SWITCH__
 return addr>=Core::MemoryManager::ManagedMinimum && addr<=T8::guest_size && size<=T8::guest_size-addr;
#else
 return Core::Memory::Instance()->IsValidMapping(addr,size);
#endif
}
Context& active(){require(context && !context->faulted,"backend absent or faulted");return *context;}
template<class F> int invoke(const char* operation,F&& function){
 std::scoped_lock lock(api_mutex);
 try {function();return 0;}catch(const std::exception& error){log_error(operation,error.what());return -EIO;}
}
void clear_arena(){
#ifdef __SWITCH__
 T8::mapped.clear();T8::captured.clear();T8::guest_base=nullptr;T8::guest_size=0;
#endif
 Core::Memory::Instance()->SetRasterizer(nullptr);
}
// VI transfer/presentation path is shared verbatim with the accepted standalone.
static void present(VideoCore::Image& image,Vulkan::Scheduler& scheduler,Vulkan::Swapchain& swapchain){
 require(swapchain.AcquireNextImage(),"swapchain acquisition failed");scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
 image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
 const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
 vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swapchain.Image(),.subresourceRange=range};
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 vk::ImageBlit blit{};blit.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1};blit.dstSubresource=blit.srcSubresource;
 blit.srcOffsets[1]=vk::Offset3D{int(image.info.size.width),int(image.info.size.height),1};blit.dstOffsets[1]=vk::Offset3D{int(swapchain.GetWidth()),int(swapchain.GetHeight()),1};
 cmd.blitImage(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,swapchain.Image(),vk::ImageLayout::eTransferDstOptimal,blit,vk::Filter::eNearest);
 barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstStageMask=vk::PipelineStageFlagBits2::eNone;barrier.dstAccessMask={};barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::ePresentSrcKHR;
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 Vulkan::SubmitInfo submit{};submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);submit.AddSignal(swapchain.GetPresentReadySemaphore(),0);scheduler.Flush(submit);scheduler.Finish();{std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};require(swapchain.Present(),"swapchain presentation failed");}
}
} // namespace
extern "C" int lift_vc_init(void* native_window,uint32_t width,uint32_t height,void* guest_base,size_t guest_size){
 std::scoped_lock lock(api_mutex);
 if(context)return -EBUSY;
 if(!native_window || !width || !height || guest_size<=0x400000 || guest_size>0x100000000ULL || (reinterpret_cast<uintptr_t>(guest_base)&0xffff) || (guest_size&0xffff))return -EINVAL;
#ifdef __SWITCH__
 if(!guest_base)return -EINVAL;
#endif
 try {
#ifdef __SWITCH__
  std::filesystem::create_directories("sdmc:/me1/t8-cache");Common::Log::Setup("t8b");
  T8::guest_base=static_cast<u8*>(guest_base);T8::guest_size=guest_size;
  // Initial ABI exposes contiguous arena BACKING, not a live guest mapping table.
  T8::mapped={{Core::MemoryManager::ManagedMinimum,guest_size}};T8::captured.clear();
#else
  // PC replay uses T5's real identity-mapped MemoryManager, already created by caller.
  require(!guest_base,"native replay requires identity guest addresses");
#endif
#ifdef __SWITCH__
  Common::PSFAttributes attributes{};attributes.raw=545259552;
  Common::ElfInfo::Instance().InitializeForReplay(0x08008011,0x08008000,attributes,"CUSA19500","Mass Effect","01.00");
  auto next=std::make_unique<Context>();next->window.width=width;next->window.height=height;next->window.nwindow=static_cast<NWindow*>(native_window);
#else
  auto next=std::make_unique<Context>(*static_cast<Frontend::WindowSDL*>(native_window));
#endif
  next->gpu=std::make_unique<AmdGpu::Liverpool>();next->gpu->ReserveCopyBufferSpace();next->gpu->SetVoPort(&next->port);
  next->instance=std::make_unique<Vulkan::Instance>(next->window,0,false,false);
  next->scheduler=std::make_unique<Vulkan::Scheduler>(*next->instance);
  next->rasterizer=std::make_unique<Vulkan::Rasterizer>(*next->instance,*next->scheduler,next->gpu.get());
  next->swapchain=std::make_unique<Vulkan::Swapchain>(*next->instance,next->window);
#ifdef __SWITCH__
  next->rasterizer->MapMemory(Core::MemoryManager::ManagedMinimum,guest_size-Core::MemoryManager::ManagedMinimum);
#endif
  next->gpu->SubmitGfx(Libraries::GnmDriver::InitSequence350,{});next->drain();
  context=std::move(next);std::fprintf(stderr,"T8B_INIT arena_backing=%zu synchronous=1 InitSequence350=complete\n",guest_size);return 0;
 }catch(const std::exception& error){clear_arena();log_error("init",error.what());return -EIO;}
}
extern "C" int lift_vc_register_buffers(uint32_t start,uint32_t count,const uint64_t* addresses,const LiftVcBufferAttr* attr){
 if(!count || !addresses || !attr || start>=Libraries::VideoOut::MaxDisplayBuffers || count>Libraries::VideoOut::MaxDisplayBuffers-start || !attr->width || !attr->height || attr->pitch<attr->width)return -EINVAL;
 return invoke("register_buffers",[&]{auto& c=active();std::vector<Registration> pending;pending.reserve(count);
  for(u32 i=0;i<count;++i){Registration r{};r.address=addresses[i];r.group.is_occupied=true;
   r.group.attrib.pixel_format=Libraries::VideoOut::PixelFormat(attr->pixel_format);r.group.attrib.tiling_mode=Libraries::VideoOut::TilingMode(attr->tiling_mode);
   r.group.attrib.width=attr->width;r.group.attrib.height=attr->height;r.group.attrib.pitch_in_pixel=attr->pitch;
   VideoCore::TextureCache::ImageDesc desc(r.group,r.address);require(range(r.address,desc.info.guest_size),"registered image outside arena backing");pending.push_back(r);}
  for(u32 i=0;i<count;++i)c.buffers[start+i]=pending[i];
 });
}
#endif // T8B_SUBMIT_TEST: the real entry point below is shared with the host fixture.
extern "C" int lift_vc_submit_gfx(const LiftVcSpan* dcbs,uint32_t nd,const LiftVcSpan* ccbs,uint32_t nc){
 // Arrays retain original indices, including empty CCB descriptors. Never zip compacted lists.
 return invoke("submit_gfx",[&]{
  if((nd && !dcbs) || (nc && !ccbs) || (nc && nc!=nd))throw std::invalid_argument("DCB array required; optional CCB array must retain every DCB index");
  auto& c=active();std::vector<std::vector<u32>> dcb(nd),ccb(nc);
  auto copy=[&](const LiftVcSpan& span,std::vector<u32>& dst,u32 index,bool constant){
   auto fail=[&](const char* message){throw std::invalid_argument(std::string(constant?"CCB[":"DCB[")+std::to_string(index)+"] "+message);};
   // f952 gnmdriver.cpp rejects every zero-length DCB, but permits zero-length CCBs.
   if(!span.dwords){if(constant)return;fail("Submitting a null DCB");}
   if(span.dwords>0xfffff)fail("size exceeds upstream 0x3ffffc-byte limit");
   if(!span.words || (reinterpret_cast<uintptr_t>(span.words)&3) || !range(span.guest_addr,u64(span.dwords)*4))fail("invalid PM4 span");
   dst.assign(span.words,span.words+span.dwords);
  };
  // Validate and own EVERY index before the first SubmitGfx: errors cannot partially submit.
  for(u32 i=0;i<nd;++i){copy(dcbs[i],dcb[i],i,false);if(nc)copy(ccbs[i],ccb[i],i,true);}
  for(u32 i=0;i<nd;++i){c.gpu->SubmitGfx(dcb[i],nc?std::span<const u32>(ccb[i]):std::span<const u32>{});c.drain();}
 });
}
#ifndef T8B_SUBMIT_TEST
extern "C" int lift_vc_present(uint32_t index,uint64_t flip_arg){
 return invoke("present",[&]{auto& c=active();require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");c.drain();
  const auto& r=*c.buffers[index];VideoCore::TextureCache::ImageDesc desc(r.group,r.address);
  auto& cache=c.rasterizer->GetTextureCache();auto id=cache.FindImage(desc);cache.UpdateImage(id);
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
  // Optional diagnostic readback is defined by the native T5 replay adapter, not video_core.
  native_readback(cache.GetImage(id));
#endif
  present(cache.GetImage(id),*c.scheduler,*c.swapchain);
  std::fprintf(stderr,"T8B_PRESENT index=%u flip_arg=%llu\n",index,(unsigned long long)flip_arg);
 });
}
extern "C" void lift_vc_invalidate_memory(uint64_t address,size_t size){
 if(!size)return;
 std::scoped_lock lock(api_mutex);
 if(!context)return; // Before init/after shutdown there are no GPU cache entries.
 try {require(range(address,size),"invalidation outside arena backing");context->drain();context->rasterizer->InvalidateMemory(address,size);}
 catch(const std::exception& error){context->faulted=true;log_error("invalidate_memory",error.what());}
}
extern "C" void lift_vc_shutdown(){
 std::scoped_lock lock(api_mutex);
 if(context){try{context->drain();require(context->instance->GetDevice().waitIdle()==vk::Result::eSuccess,"shutdown device idle failed");}
 catch(const std::exception& error){log_error("shutdown",error.what());}context.reset();}
 clear_arena();Common::Log::Flush();std::fflush(nullptr);
 #ifdef __SWITCH__
 if(FILE* log=std::fopen("sdmc:/me1/t8-upstream.log","a")){if(::fsync(fileno(log))!=0)std::fprintf(stderr,"T8B_ERROR shutdown log fsync failed\n");std::fclose(log);}
 #endif
}

#endif // !T8B_SUBMIT_TEST
