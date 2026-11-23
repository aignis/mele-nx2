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
#include <atomic>
#include <cerrno>
#include <cstdarg>
#include <cstdlib>
#include <cstdio>
#include <fcntl.h>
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
#include <vk_mem_alloc.h>
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
void native_readback(const Vulkan::Instance&,Vulkan::Scheduler&,vk::Image,vk::Format,u32,u32,u64,u64,const char*);
#endif
extern "C" void t8b_stage_trace(const char* fmt, ...){
#ifdef __SWITCH__
 static std::mutex stage_mutex;
 static int stage_fd = -1;
 static bool stage_open_tried = false;
 static uint64_t stage_line = 0;
 std::scoped_lock lock(stage_mutex);
 if(!stage_open_tried){
  stage_open_tried = true;
  stage_fd = ::open("sdmc:/me1/t8b-stage.log", O_WRONLY | O_CREAT | O_TRUNC, 0644);
 }
 if(stage_fd < 0)return;
 char msg[320];
 va_list ap;
 va_start(ap, fmt);
 int n = std::vsnprintf(msg, sizeof(msg), fmt, ap);
 va_end(ap);
 if(n < 0)return;
 char line[384];
 int len = std::snprintf(line, sizeof(line), "[%llu] %s\n", (unsigned long long)(++stage_line), msg);
 if(len <= 0)return;
 size_t total = static_cast<size_t>(len < int(sizeof(line)) ? len : int(sizeof(line) - 1));
 size_t off = 0;
 while(off < total){
  ssize_t w = ::write(stage_fd, line + off, total - off);
  if(w <= 0)break;
  off += static_cast<size_t>(w);
 }
 (void)::fsync(stage_fd);
#else
 (void)fmt;
#endif
}
namespace {
std::atomic<uint64_t> g_submit_seq{0};
std::atomic<uint64_t> g_present_seq{0};
void require(bool ok,const char* text){if(!ok)throw std::runtime_error(text);}
struct Registration {u64 address;Libraries::VideoOut::BufferAttributeGroup group;};
// Reinterpret VideoOut bytes on GPU by raw-copying into an image of the declared format.
// vkCmdCopyImage preserves bits for size-compatible color formats; blit then uses that format.
struct PresentImage {
 const Vulkan::Instance& instance; VkImage image{};VmaAllocation allocation{};
 vk::Format format;u32 width,height;
 PresentImage(const Vulkan::Instance& i,vk::Format f,u32 w,u32 h):instance(i),format(f),width(w),height(h){
  VkImageCreateInfo ci{.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.format=VkFormat(f),.extent={w,h,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,.tiling=VK_IMAGE_TILING_OPTIMAL,.usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED};
  VmaAllocationCreateInfo ai{.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE};
  require(vmaCreateImage(instance.GetAllocator(),&ci,&ai,&image,&allocation,nullptr)==VK_SUCCESS,"VideoOut image allocation failed");
 }
 ~PresentImage(){if(image)vmaDestroyImage(instance.GetAllocator(),image,allocation);}
};
static vk::Format videoout_format(Libraries::VideoOut::PixelFormat f){
 switch(f){
 case Libraries::VideoOut::PixelFormat::A8R8G8B8Srgb:return vk::Format::eB8G8R8A8Srgb;
 case Libraries::VideoOut::PixelFormat::A8B8G8R8Srgb:return vk::Format::eR8G8B8A8Srgb;
 case Libraries::VideoOut::PixelFormat::A2R10G10B10:
 case Libraries::VideoOut::PixelFormat::A2R10G10B10Srgb:return vk::Format::eA2R10G10B10UnormPack32;
 default:throw std::invalid_argument("unsupported VideoOut format (HDR/PQ needs a color transform)");
 }
}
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
 std::unique_ptr<PresentImage> output;
 bool faulted=false;
 void drain(const char* tag="drain",uint64_t seq=0){
  t8b_stage_trace("BEGIN drain tag=%s seq=%llu",tag,(unsigned long long)seq);
  if(gpu){
   t8b_stage_trace("BEGIN SubmitDone tag=%s seq=%llu",tag,(unsigned long long)seq);
   gpu->SubmitDone();
   t8b_stage_trace("END SubmitDone tag=%s seq=%llu",tag,(unsigned long long)seq);
   t8b_stage_trace("BEGIN WaitGpuIdle tag=%s seq=%llu",tag,(unsigned long long)seq);
   gpu->WaitGpuIdle();
   t8b_stage_trace("END WaitGpuIdle tag=%s seq=%llu",tag,(unsigned long long)seq);
  }
  if(rasterizer){
   t8b_stage_trace("BEGIN Rasterizer::Finish tag=%s seq=%llu",tag,(unsigned long long)seq);
   rasterizer->Finish();
   t8b_stage_trace("END Rasterizer::Finish tag=%s seq=%llu",tag,(unsigned long long)seq);
  }
  if(instance){
   std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};
   t8b_stage_trace("BEGIN device.waitIdle tag=%s seq=%llu",tag,(unsigned long long)seq);
   try {
    const auto result=instance->GetDevice().waitIdle();
    t8b_stage_trace("END device.waitIdle tag=%s seq=%llu rc=%d",tag,(unsigned long long)seq,int(result));
    if(result!=vk::Result::eSuccess){faulted=true;throw std::runtime_error("GPU device drain failed");}
   } catch(...){faulted=true;throw;}
  }
  t8b_stage_trace("END drain tag=%s seq=%llu",tag,(unsigned long long)seq);
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
  std::fprintf(stderr,"T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE\n");
#endif
 }
 ~Context(){gpu.reset();output.reset();swapchain.reset();rasterizer.reset();scheduler.reset();instance.reset();}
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
// GPU conversion is format-driven, never a CPU R/B swap or per-capture fixup.
static PresentImage& prepare_output(Context& c,VideoCore::Image& image,vk::Format format){
 require(image.info.num_bits==32 && image.info.num_samples==1,"VideoOut transfer requires a 32-bit single-sample image");
 auto w=image.info.size.width,h=image.info.size.height;
 if(!c.output || c.output->width!=w || c.output->height!=h || c.output->format!=format)c.output=std::make_unique<PresentImage>(*c.instance,format,w,h);
 auto& output=*c.output;auto& scheduler=*c.scheduler;scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
 image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
 const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
 vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=vk::Image(output.image),.subresourceRange=range};
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 vk::ImageCopy copy{.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.dstSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.extent={w,h,1}};
 cmd.copyImage(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,vk::Image(output.image),vk::ImageLayout::eTransferDstOptimal,copy);
 barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstAccessMask=vk::AccessFlagBits2::eTransferRead;barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::eTransferSrcOptimal;
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});return output;
}
static void output_buffer(Context& c,u32 index,const char* diagnostic,bool display,uint64_t seq=0){
 t8b_stage_trace("BEGIN output_buffer seq=%llu index=%u display=%d",(unsigned long long)seq,index,display?1:0);
 require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");
 const auto& r=*c.buffers[index];VideoCore::TextureCache::ImageDesc desc(r.group,r.address);auto& cache=c.rasterizer->GetTextureCache();auto id=cache.FindImage(desc);cache.UpdateImage(id);auto& image=cache.GetImage(id);
 t8b_stage_trace("BEGIN prepare_output seq=%llu index=%u",(unsigned long long)seq,index);
 auto& out=prepare_output(c,image,videoout_format(r.group.attrib.pixel_format));auto& scheduler=*c.scheduler;
 t8b_stage_trace("END prepare_output seq=%llu index=%u w=%u h=%u",(unsigned long long)seq,index,out.width,out.height);
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
 native_readback(*c.instance,scheduler,vk::Image(out.image),out.format,out.width,out.height,r.address,image.info.guest_size,diagnostic);
#endif
 if(!display){t8b_stage_trace("END output_buffer seq=%llu index=%u display=0",(unsigned long long)seq,index);return;}
 auto& swapchain=*c.swapchain;
 t8b_stage_trace("BEGIN AcquireNextImage seq=%llu",(unsigned long long)seq);
 const bool acquired=swapchain.AcquireNextImage();
 t8b_stage_trace("END AcquireNextImage seq=%llu ok=%d",(unsigned long long)seq,acquired?1:0);
 require(acquired,"swapchain acquisition failed");scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
 const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
 vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swapchain.Image(),.subresourceRange=range};
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 vk::ImageBlit blit{};blit.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1};blit.dstSubresource=blit.srcSubresource;blit.srcOffsets[1]=vk::Offset3D{int(out.width),int(out.height),1};blit.dstOffsets[1]=vk::Offset3D{int(swapchain.GetWidth()),int(swapchain.GetHeight()),1};
 cmd.blitImage(vk::Image(out.image),vk::ImageLayout::eTransferSrcOptimal,swapchain.Image(),vk::ImageLayout::eTransferDstOptimal,blit,vk::Filter::eNearest);
 barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstStageMask=vk::PipelineStageFlagBits2::eNone;barrier.dstAccessMask={};barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::ePresentSrcKHR;
 cmd.pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 Vulkan::SubmitInfo submit{};submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);submit.AddSignal(swapchain.GetPresentReadySemaphore(),0);
 t8b_stage_trace("BEGIN PresentFlush seq=%llu",(unsigned long long)seq);
 scheduler.Flush(submit);
 t8b_stage_trace("END PresentFlush seq=%llu",(unsigned long long)seq);
 t8b_stage_trace("BEGIN PresentFinish seq=%llu",(unsigned long long)seq);
 scheduler.Finish();
 t8b_stage_trace("END PresentFinish seq=%llu",(unsigned long long)seq);
 {std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};
  t8b_stage_trace("BEGIN Present seq=%llu",(unsigned long long)seq);
  const bool presented=swapchain.Present();
  t8b_stage_trace("END Present seq=%llu ok=%d",(unsigned long long)seq,presented?1:0);
  require(presented,"swapchain presentation failed");}
 t8b_stage_trace("END output_buffer seq=%llu index=%u display=1",(unsigned long long)seq,index);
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
  t8b_stage_trace("BEGIN SubmitGfx tag=init seq=0");
  next->gpu->SubmitGfx(Libraries::GnmDriver::InitSequence350,{});
  t8b_stage_trace("END SubmitGfx tag=init seq=0");
  next->drain("init",0);
  context=std::move(next);std::fprintf(stderr,"T8B_INIT arena_backing=%zu synchronous=1 InitSequence350=complete\n",guest_size);return 0;
 }catch(const std::exception& error){clear_arena();log_error("init",error.what());return -EIO;}
}
extern "C" int lift_vc_register_buffers(uint32_t start,uint32_t count,const uint64_t* addresses,const LiftVcBufferAttr* attr){
 if(!count || !addresses || !attr || start>=Libraries::VideoOut::MaxDisplayBuffers || count>Libraries::VideoOut::MaxDisplayBuffers-start || !attr->width || !attr->height || attr->pitch<attr->width)return -EINVAL;
 return invoke("register_buffers",[&]{auto& c=active();std::vector<Registration> pending;pending.reserve(count);
  for(u32 i=0;i<count;++i){Registration r{};r.address=addresses[i];r.group.is_occupied=true;
   r.group.attrib.pixel_format=Libraries::VideoOut::PixelFormat(attr->pixel_format);r.group.attrib.tiling_mode=Libraries::VideoOut::TilingMode(attr->tiling_mode);
   r.group.attrib.width=attr->width;r.group.attrib.height=attr->height;r.group.attrib.pitch_in_pixel=attr->pitch;
   (void)videoout_format(r.group.attrib.pixel_format);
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
  const uint64_t sseq = g_submit_seq.fetch_add(1) + 1;
  for(u32 i=0;i<nd;++i){
   t8b_stage_trace("BEGIN SubmitGfx seq=%llu idx=%u/%u dcb=%zu ccb=%zu",(unsigned long long)sseq,i,nd,dcb[i].size(),nc?ccb[i].size():size_t(0));
   c.gpu->SubmitGfx(dcb[i],nc?std::span<const u32>(ccb[i]):std::span<const u32>{});
   t8b_stage_trace("END SubmitGfx seq=%llu idx=%u/%u",(unsigned long long)sseq,i,nd);
   c.drain("submit",sseq);
  }
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
  if(const char* probe=std::getenv("T8B_SUBMIT_PROBE"))output_buffer(c,u32(std::stoul(probe)),"submit",false);
#endif
 });
}
#ifndef T8B_SUBMIT_TEST
extern "C" int lift_vc_present(uint32_t index,uint64_t flip_arg){
 return invoke("present",[&]{
  const uint64_t pseq = g_present_seq.fetch_add(1) + 1;
  t8b_stage_trace("BEGIN lift_vc_present seq=%llu index=%u flip_arg=%llu",(unsigned long long)pseq,index,(unsigned long long)flip_arg);
  auto& c=active();require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");
  c.drain("present",pseq);
  output_buffer(c,index,"present",true,pseq);
  t8b_stage_trace("END lift_vc_present seq=%llu index=%u",(unsigned long long)pseq,index);
  std::fprintf(stderr,"T8B_PRESENT index=%u flip_arg=%llu\n",index,(unsigned long long)flip_arg);
 });
}
extern "C" void lift_vc_invalidate_memory(uint64_t address,size_t size){
 if(!size)return;
 std::scoped_lock lock(api_mutex);
 if(!context)return; // Before init/after shutdown there are no GPU cache entries.
 try {require(range(address,size),"invalidation outside arena backing");context->rasterizer->InvalidateMemory(address,size);}
 catch(const std::exception& error){context->faulted=true;log_error("invalidate_memory",error.what());}
}
extern "C" void lift_vc_shutdown(){
 std::scoped_lock lock(api_mutex);
 if(context){try{context->drain("shutdown",0);require(context->instance->GetDevice().waitIdle()==vk::Result::eSuccess,"shutdown device idle failed");}
 catch(const std::exception& error){log_error("shutdown",error.what());}context.reset();}
 clear_arena();Common::Log::Flush();std::fflush(nullptr);
 #ifdef __SWITCH__
 if(FILE* log=std::fopen("sdmc:/me1/t8-upstream.log","a")){if(::fsync(fileno(log))!=0)std::fprintf(stderr,"T8B_ERROR shutdown log fsync failed\n");std::fclose(log);}
 #endif
}

#endif // !T8B_SUBMIT_TEST
