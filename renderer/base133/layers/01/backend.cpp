#include "lift_overlap.h"
extern "C" void lift_async_present_handoff(void);
extern "C" void lift_async_present_complete_flip(void) __attribute__((weak));
extern "C" uint64_t t8_take_draw_count(void) __attribute__((weak));
#include "t2736_hooks.h"
#include "t2004_owned_submit.h"
#include "t3059_present.h"
#include "blackbox116.h"
#include "candidate115.h"
#include "t1285_snapshot.h"
#include "t8_diag_switches.h"
#if defined(T8_OCCLUSION_QUERY)
#include "../10/t8_occlusion_query.h"
#endif
#ifndef T8B_SUBMIT_TEST
#include "t633_resolution_measure.h"
#include "t8_hud_measurements.h"
extern "C" unsigned lift_resolution_hud_status(void) __attribute__((weak));
namespace {
std::mutex hud_measurement_mutex;
T8HudMeasurements hud_measurement_cache;
uint64_t hud_sample_ns{}, hud_publish_ns{};
void PublishHudPass() {
 const auto& c=T633::collector;
 std::lock_guard lock(hud_measurement_mutex);
 if(c.count && c.samples[0].views) {
  const auto& p=c.samples[0]; const auto& v=p.viewport[0];
  hud_measurement_cache.scene_width=uint32_t(v.effective_w);
  hud_measurement_cache.scene_height=uint32_t(v.effective_h);
  hud_measurement_cache.scene_origin=3; // bounded first pass, never inferred scene
  hud_measurement_cache.draw_ordinal=p.ordinal; hud_sample_ns=p.ns;
  hud_measurement_cache.valid|=T8HudScene;
 }
}
}
extern "C" int t8_hud_measurements_snapshot(T8HudMeasurements* out) {
 if(!out || out->size!=sizeof(*out) || out->version!=1)return 0;
 std::lock_guard lock(hud_measurement_mutex); *out=hud_measurement_cache;
 const auto now=T8::Profile::Now();
 out->sample_age_ms=hud_sample_ns?(now-hud_sample_ns)/1000000:0;
 if(!hud_sample_ns || now-hud_sample_ns>15000000000ull)out->valid&=~T8HudScene;
 if(!hud_publish_ns || now-hud_publish_ns>3000000000ull)out->valid&=~31u;
 out->config_status=lift_resolution_hud_status?lift_resolution_hud_status():0;
 out->requested_height=lift_overlay_resolution_mode && lift_overlay_resolution_mode()?720:0;
 if(out->requested_height)out->valid|=T8HudRequested;
 return 1;
}

#endif
// SPDX-License-Identifier: GPL-3.0-or-later
// Bounded owned PM4 batches; CP FIFO tickets and GPU resource timelines are separate.
#ifdef T8B_SUBMIT_TEST
#include "backend_fixture.h"
#else
#ifdef __SWITCH__
#define u128 nx_u128
#include <switch.h>
#undef u128
#endif
#include <bit>
#include <thread>
#include <chrono>
#include "t521_vkpc_save.h"
#include <cerrno>
#include <cstdlib>
#include <cstdio>
#include <filesystem>
#include <memory>
#include <mutex>
#include <optional>
#include <semaphore>
#include <vector>
#include <deque>
#include <unistd.h>
#include "lift_videocore_abi.h"
#include "t8_guest_memory.h"
#include "common/elf_info.h"
#include "common/logging/log.h"
#include "common/path_util.h"
#include "t8_cache_io.h"
#include "core/memory.h"
#include "core/libraries/gnmdriver/gnmdriver_init.h"
#include "core/libraries/videoout/driver.h"
#include "sdl_window.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/cache_storage.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_swapchain.h"
#include "commands116.h"
#include <vk_mem_alloc.h>
#include "t8_fps_hud.h"
#include "t961_progress.h"
#include "t488_present_slots.h"
// Strong entry point allows archive verification of the T488 present policy.
extern "C" __attribute__((noinline)) bool t488_present_requires_finish(unsigned images, bool eop_finish) {
 return T488::RequiresFinish(images, eop_finish);
}
#include "t8_invalidation_queue.h"
#include "t8_frame_profile.h"
#define T8_CP_PROF_DEFINE_STATE
#include "t8_cp_scope_prof.h"
#include "t487_gpu_passes.h"
#include "t400_metrics.h"
#include <fcntl.h>
#include <unistd.h>
#ifndef T8_CP_PROF_DEFAULT
#define T8_CP_PROF_DEFAULT 0
#endif
extern "C" {
int lift_session_path(char* out, size_t capacity, const char* name) __attribute__((weak));
const char* lift_session_build(void) __attribute__((weak));
const char* lift_session_run(void) __attribute__((weak));
int lift_session_append_profile(const char* data, unsigned long size, int final) __attribute__((weak));
uint64_t lift_capture_reserved_id(void) __attribute__((weak));
unsigned lift_capture_phase(void) __attribute__((weak));
}
#if defined(__GNUC__) || defined(__clang__)
#pragma weak lift_capture_ppm_prepare
#pragma weak lift_capture_ppm_peek
#pragma weak lift_capture_ppm_commit_request
#pragma weak lift_capture_ppm_store
#endif
extern "C" void t8_cp_prof_finalize_and_emit(void);
#include "t8_shutdown_guard.h"
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
void native_readback(const Vulkan::Instance&,Vulkan::Scheduler&,vk::Image,vk::Format,u32,u32,u64,u64,const char*);
#endif
extern "C" void lift_2c0_bind(const char*,int);
#include "t2004_owned_submit.h"
#include "t3059_present.h"
namespace {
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
// Existing diagnostic symbol; no renderer changes required in T376.
extern "C" uint64_t t33_cached_vma(void) __attribute__((weak));
struct HudStaging {
 const Vulkan::Instance& instance;
 VkBuffer buffer{};
 VmaAllocation allocation{};
 uint8_t* mapped=nullptr;
 T8::FpsHud::State state{};
 bool enabled=false;
 uint64_t sample_ns=0, idle_ticks=0, wait_ns=0, frame_ns=0;
 int sampled_core=-1;
 bool idle_valid=false;
 void sample(uint64_t now){
  if(sample_ns && now-sample_ns<T8::FpsHud::kUpdatePeriodNs)return;
  LiftVcProfile profile{};
  T8::Profile::snapshots.Read(profile);
  // GPUw is host time inside scheduler finish/wait, not GPU utilization.
  const uint64_t waits=profile.W_finish_ns;
  if(sample_ns){
   auto elapsed=now-sample_ns;
   state.gpu_percent=T8::FpsHud::Percent(waits>=wait_ns?waits-wait_ns:0,elapsed);
   auto frames=profile.F_ns>=frame_ns?profile.F_ns-frame_ns:0;
   auto blocked=waits>=wait_ns?waits-wait_ns:0;
   state.cpu_percent=T8::FpsHud::Percent(frames>blocked?frames-blocked:0,elapsed);
  }
#ifdef __SWITCH__
  // Idle ticks cover the caller's current core; discard migrated intervals.
  uint64_t idle=0;
  int core=svcGetCurrentProcessorNumber();
  bool valid=R_SUCCEEDED(svcGetInfo(&idle,InfoType_IdleTickCount,INVALID_HANDLE,TickCountInfo_Total));
  if(valid && idle_valid && core==sampled_core && sample_ns && idle>=idle_ticks){
   auto elapsed=now-sample_ns;
   auto idle_ns=armTicksToNs(idle-idle_ticks);
   state.cpu_percent=T8::FpsHud::Percent(elapsed>idle_ns?elapsed-idle_ns:0,elapsed);
  }
  sampled_core=core;idle_ticks=idle;idle_valid=valid;
#endif
  if(t33_cached_vma){state.vma_mib=t33_cached_vma()/(1024*1024);state.vma_valid=true;}
  sample_ns=now;wait_ns=waits;frame_ns=profile.F_ns;
 }

 explicit HudStaging(const Vulkan::Instance& i,bool startup=false):instance(i),enabled(startup || T8::FpsHud::IsEnabledByEnv()){
  if(!enabled)return;
  VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=T8::FpsHud::kStagingBytes,.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
  VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_SEQUENTIAL_WRITE_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO};
  VmaAllocationInfo info{};
  if(vmaCreateBuffer(instance.GetAllocator(),&bi,&ai,&buffer,&allocation,&info)==VK_SUCCESS && info.pMappedData){
   mapped=static_cast<uint8_t*>(info.pMappedData);
  }else{
   enabled=false;
  }
 }
 ~HudStaging(){if(buffer)vmaDestroyBuffer(instance.GetAllocator(),buffer,allocation);}
 void record(vk::CommandBuffer cmd,vk::Image swap_img,vk::Extent2D extent,vk::Format fmt,const char* startup_text=nullptr){
  if(!enabled || !mapped || !buffer)return;
  if(startup_text){
   bool bgra=false;require(T8::FpsHud::FormatSupportsCopy(VkFormat(fmt),bgra),"startup surface format unsupported");
   state.cached_rect=T8::FpsHud::ComputeRect(VkExtent2D{extent.width,extent.height},48,6);
   require(state.cached_rect.valid,"startup banner does not fit surface");
   T8::FpsHud::RasterizeBanner(mapped,state.cached_rect,startup_text,bgra);
   state.rasterized=true;
  }else{
   const auto now=T8::FpsHud::State::NowNs();sample(now);
   if(!state.UpdateAndRasterize(now,VkExtent2D{extent.width,extent.height},VkFormat(fmt),mapped))return;
  }
  if(state.rasterized)vmaFlushAllocation(instance.GetAllocator(),allocation,0,static_cast<VkDeviceSize>(state.cached_rect.w)*state.cached_rect.h*4u);
  const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
  vk::ImageMemoryBarrier2 waw{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eTransferDstOptimal,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swap_img,.subresourceRange=range};
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&waw});
  vk::BufferImageCopy region{};
  region.bufferOffset=0;
  region.bufferRowLength=state.cached_rect.w;
  region.bufferImageHeight=state.cached_rect.h;
  region.imageSubresource=vk::ImageSubresourceLayers{vk::ImageAspectFlagBits::eColor,0,0,1};
  region.imageOffset=vk::Offset3D{int32_t(state.cached_rect.x),int32_t(state.cached_rect.y),0};
  region.imageExtent=vk::Extent3D{state.cached_rect.w,state.cached_rect.h,1};
  Blackbox116::Command(cmd).copyBufferToImage(vk::Buffer(buffer),swap_img,vk::ImageLayout::eTransferDstOptimal,region);
 }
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
struct PpmStagingSlot {
 VmaAllocator allocator{};
 VkBuffer buffer{};
 VmaAllocation allocation{};
 void* mapped{};
 size_t capacity{};
 uint32_t width{};
 uint32_t height{};
 unsigned fmt_kind{};
 LiftCapturePpmRequest req{};
 bool pending{};
 bool ensure(const Vulkan::Instance& inst,size_t bytes){
  if(buffer && capacity>=bytes && mapped)return true;
  reset();
  if(!bytes)return false;
  auto alloc=inst.GetAllocator();
  VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
  VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};
  VmaAllocationInfo info{};
  if(vmaCreateBuffer(alloc,&bi,&ai,&buffer,&allocation,&info)!=VK_SUCCESS || !info.pMappedData){
   if(buffer)vmaDestroyBuffer(alloc,buffer,allocation);
   buffer={};allocation={};return false;
  }
  allocator=alloc;mapped=info.pMappedData;capacity=bytes;return true;
 }
 void harvest(){
  if(!pending)return;
  pending=false;
  const size_t bytes=size_t(width)*height*4;
  if(!lift_capture_ppm_store || !buffer || !mapped || !bytes)return;
  if(vmaInvalidateAllocation(allocator,allocation,0,bytes)==VK_SUCCESS)
   lift_capture_ppm_store(&req,mapped,width,height,fmt_kind);
 }
 void reset(){
  pending=false;
  if(buffer && allocator)vmaDestroyBuffer(allocator,buffer,allocation);
  allocator={};buffer={};allocation={};mapped={};capacity=0;width=0;height=0;fmt_kind=0;req={};
 }
};
std::atomic<uint64_t> wait_gpu_idle_ns{}, finish_ns{}, wait_idle_ns{};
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
 std::array<std::unique_ptr<PresentImage>,2> output_slots;
 std::array<std::unique_ptr<HudStaging>,2> hud_slots;
 std::array<PpmStagingSlot,2> ppm_staging;
 T488::PresentSlots presents;
 std::unique_ptr<HudStaging> startup_hud;
 std::exception_ptr startup_error;
 uint64_t startup_ns{};
 bool startup_final=false;
 bool faulted=false;
 bool cache_boundary=false;
 std::jthread cache_writer;
 T2004::Queue<AmdGpu::Liverpool> pending;
 void wait_pending(){pending.Wait(*gpu);}
 void wait_pending(T3059::Frame& frame){frame.stage=2;pending.Wait(*gpu,[&](auto& g,uint64_t ticket){lift_joint_wait(ticket);return frame.WaitTicket(ticket,[&]{return g.WaitSubmitTicket(ticket);});});}
 void drain(){
  wait_pending();
  if(gpu){gpu->SubmitDone();
#ifdef T8_DRAIN_TEST
   std::optional<std::jthread> concurrent_done;
   if(std::getenv("T8_CONCURRENT_SUBMIT_DONE")) concurrent_done.emplace([p=gpu.get()]{std::this_thread::sleep_for(std::chrono::milliseconds(5));p->SubmitDone();});
#endif
   {T8::Profile::Scope timer{wait_gpu_idle_ns}; gpu->WaitGpuIdle();}
#ifdef T8_DRAIN_TEST
   if(concurrent_done) concurrent_done->join();
   if(gpu->DrainEarlyForTest()){std::fprintf(stderr,"T8_DRAIN_EARLY_RETURN\n");throw std::runtime_error("CP tail still active after WaitGpuIdle");}
#endif
  }if(rasterizer){
   auto callbacks_done=std::make_shared<std::binary_semaphore>(0);
   gpu->SendCommand<true>([&]{
    scheduler->DeferPriorityOperation([callbacks_done]{callbacks_done->release();});
    rasterizer->Flush();
   });
   callbacks_done->acquire();
   gpu->WaitGpuIdle();
   T8::Profile::Scope timer{finish_ns};rasterizer->Finish();
   presents.Drained();
  }
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
  std::fprintf(stderr,"T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE\n");
#endif
 }
 ~Context(){if(cache_writer.joinable()){cache_writer.request_stop();cache_writer.join();}gpu.reset();startup_hud.reset();for(auto& h:hud_slots)h.reset();for(auto& p:ppm_staging)p.reset();for(auto& o:output_slots)o.reset();swapchain.reset();rasterizer.reset();scheduler.reset();instance.reset();}
};
// Constructor-thread only: no guest work has been released, no public ABI reentry.
static void startup_progress(void* opaque,const T791::Progress& progress,const char* phase) noexcept {
 auto& c=*static_cast<Context*>(opaque);
 if(c.startup_error)return;
 try {
  const bool final=T961::Final(T961::Classify(progress,phase));
  const auto now=T8::FpsHud::State::NowNs();
  if(!final && c.startup_ns && now-c.startup_ns<100000000ull)return;
  char text[384];T961::Text(text,sizeof text,progress,phase);
  const auto text_len=std::strlen(text);std::snprintf(text+text_len,sizeof(text)-text_len,"\n%s",T3059::status);
  auto& swapchain=*c.swapchain;auto& scheduler=*c.scheduler;
  require(swapchain.AcquireNextImage(),"startup swapchain acquisition failed");
  scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
  const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
  vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swapchain.Image(),.subresourceRange=range};
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
  Blackbox116::Command(cmd).clearColorImage(swapchain.Image(),vk::ImageLayout::eTransferDstOptimal,vk::ClearColorValue(std::array<float,4>{0.02f,0.025f,0.04f,1.f}),range);
  c.startup_hud->record(cmd,swapchain.Image(),swapchain.GetExtent(),swapchain.GetSurfaceFormat().format,text);
  barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstStageMask=vk::PipelineStageFlagBits2::eNone;barrier.dstAccessMask={};barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::ePresentSrcKHR;
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
  Vulkan::SubmitInfo submit{};submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);submit.AddSignal(swapchain.GetPresentReadySemaphore(),0);
  scheduler.Flush(submit);scheduler.Finish(); // startup staging reuse is synchronous
  {std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};require(swapchain.Present(),"startup presentation failed");}
  c.startup_ns=now;c.startup_final=final;
 }catch(...){c.startup_error=std::current_exception();}
}
T8::InvalidationQueue invalidations;
std::atomic<uint64_t> api_fail{},api_wait{};
uint64_t last_flip_ns=0;
struct ApiLock {
 std::unique_lock<std::mutex> lock;
 explicit ApiLock(std::mutex& mutex):lock(mutex,std::defer_lock){
  lift_overlap_dependency(OV_API_BEGIN);
  if(lock.try_lock()){lift_overlap_event(OV_API_END,0);return;}
  const auto t=T8::Profile::Now();api_fail.fetch_add(1,std::memory_order_relaxed);
  lock.lock();lift_overlap_event(OV_API_END,0);api_wait.fetch_add(T8::Profile::Now()-t,std::memory_order_relaxed);
 }
};
std::mutex api_mutex;
std::unique_ptr<Context> context;
void log_error(const char* op,const char* error){std::fprintf(stderr,"T8B_ERROR %s: %s\n",op,error);Common::Log::Flush();std::fflush(stderr);}
// Only this worker serializes vkpc.bin during execution. Snapshot at an API
// boundary with CP idle; filesystem work never owns api_mutex or runs on CP/GPU.
void start_cache_writer(Context& owner){
#if defined(__SWITCH__) || defined(ME1_PC_PIPELINE_CACHE_OVERLAY)
 owner.cache_writer=std::jthread([ptr=&owner](std::stop_token stop){
#ifdef __SWITCH__
  lift_2c0_bind("vkpc-save",0);
#endif
  T521::Cadence cadence(T8::Profile::Now());
  while(!stop.stop_requested()){
   std::this_thread::sleep_for(std::chrono::milliseconds(100));
   auto generation=T521::pipelines.load(std::memory_order_relaxed);
   auto now=T8::Profile::Now();
   std::vector<unsigned char> blob;std::filesystem::path dst;
   const auto begin=now;
   try{
    vk::PipelineCache handle{};vk::Device device{};size_t size=0;
    {
     std::unique_lock lock(api_mutex,std::try_to_lock);
     if(!lock || stop.stop_requested() || context.get()!=ptr || ptr->faulted || !ptr->cache_boundary || !ptr->pending.empty()){T521::Skip(T521::Reason::Busy);continue;}
     const auto dir=Storage::DataBase::Instance().Directory();
     if(dir.empty()){T521::Skip(T521::Reason::EmptyDirectory);continue;}dst=dir/"vkpc.bin";
     if(!cadence.Due(now,generation)){T521::Skip(generation<=cadence.saved_generation?T521::Reason::NoNewPipelines:T521::Reason::Interval);continue;}
     cadence.Attempt(now); // failures/oversized blobs also respect the interval
     handle=ptr->rasterizer->GetPipelineCache().Handle();if(!handle){T521::Skip(T521::Reason::NoHandle);continue;}
     device=ptr->instance->GetDevice();
     if(device.getPipelineCacheData(handle,&size,nullptr)!=vk::Result::eSuccess || size<32 || size>T8::Cache::MaxBlob){T521::Skip(T521::Reason::BlobError);continue;}
    }
    blob.resize(size); // allocation/zero-fill outside api_mutex
    {
     std::unique_lock lock(api_mutex,std::try_to_lock);
     if(!lock || stop.stop_requested() || context.get()!=ptr || ptr->faulted || !ptr->cache_boundary || !ptr->pending.empty()){T521::Skip(T521::Reason::Busy);continue;}
     ptr->cache_boundary=false;
     const auto rc=device.getPipelineCacheData(handle,&size,blob.data());
     if(rc!=vk::Result::eSuccess || size<32 || size>blob.size()){T521::Skip(T521::Reason::BlobError);continue;}
     generation=T521::pipelines.load(std::memory_order_relaxed);
    }
    blob.resize(size);
    auto cancelled=[](void* token){return static_cast<std::stop_token*>(token)->stop_requested();};
    if(T8::Cache::Write(dst,blob.data(),blob.size(),cancelled,&stop)){
     cadence.Saved(generation);T521::bytes.store(blob.size(),std::memory_order_relaxed);
     const auto elapsed=T8::Profile::Now()-begin;
     T521::save_ns.fetch_add(elapsed,std::memory_order_relaxed);
     T521::saves.fetch_add(1,std::memory_order_relaxed);
     T3985::Causes::Instance().vkpc_save.Add(elapsed);
    }else T521::Skip(T521::Reason::WriteError);
   }catch(const std::exception& error){T521::Skip(T521::Reason::WriteError);log_error("vkpc_periodic",error.what());}
  }
 });
#else
 (void)owner;
#endif
}
bool range(u64 addr,u64 size){
#ifdef __SWITCH__
 return addr>=Core::MemoryManager::ManagedMinimum && addr<=T8::guest_size && size<=T8::guest_size-addr;
#else
 return Core::Memory::Instance()->IsValidMapping(addr,size);
#endif
}
Context& active(){require(context && !context->faulted,"backend absent or faulted");return *context;}
template<class F> int invoke(const char* operation,F&& function){
 char message[256]{};
 {ApiLock lock(api_mutex);
  try {function();return 0;}catch(const std::exception& error){std::snprintf(message,sizeof(message),"%s",error.what());}
 }
 T2736::Emit(RV_ERROR,nullptr,nullptr,nullptr,0,nullptr,0,0,0,8,message,std::strlen(message));T2736::Fail(8);
 T8::Profile::snapshots.Error(operation,message);return -EIO;
}
void clear_arena(){
#ifdef __SWITCH__
 T8::mapped.clear();T8::captured.clear();T8::guest_base=nullptr;T8::guest_size=0;
#endif
 Core::Memory::Instance()->SetRasterizer(nullptr);
}
// GPU conversion is format-driven, never a CPU R/B swap or per-capture fixup.
static PresentImage& prepare_output(Context& c,VideoCore::Image& image,vk::Format format,size_t slot){
 require(image.info.num_bits==32 && image.info.num_samples==1,"VideoOut transfer requires a 32-bit single-sample image");
 auto w=image.info.size.width,h=image.info.size.height;
 auto& output_slot=c.output_slots[slot];
 if(!output_slot || output_slot->width!=w || output_slot->height!=h || output_slot->format!=format)output_slot=std::make_unique<PresentImage>(*c.instance,format,w,h);
 auto& output=*output_slot;auto& scheduler=*c.scheduler;scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
 image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
 const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
 vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=vk::Image(output.image),.subresourceRange=range};
 Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
 vk::ImageCopy copy{.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.dstSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.extent={w,h,1}};
 Blackbox116::Command(cmd).copyImage(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,vk::Image(output.image),vk::ImageLayout::eTransferDstOptimal,copy);
 barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstAccessMask=vk::AccessFlagBits2::eTransferRead;barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::eTransferSrcOptimal;
 Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});return output;
}
// Inherited SendCommand<true> may allocate a command queue node. Do not claim
// this channel is allocation-free: exceptions fault the context and teardown drains.
static void run_on_gpu(Context& c,auto&& fn){
 std::exception_ptr ep;
 c.gpu->SendCommand<true>([&]{try{fn();}catch(...){ep=std::current_exception();}});
 if(ep)std::rethrow_exception(ep);
}
static void apply_invalidations(Context& c,bool close=false){
#if T8_INVAL_QUEUE_LARGE
 // apply_invalidations always runs under api_mutex; avoid 64 KiB stack allocation on guest threads.
 static T8::InvalidationQueue::Batch batch;
 invalidations.TakeInto(batch,close);
#else
 auto batch=invalidations.Take(close);
#endif
 if(batch.failed){c.faulted=true;throw std::runtime_error("invalidation outside arena backing");}
 if(!batch.count)return;
 try { run_on_gpu(c,[&]{
  for(size_t i=0;i<batch.count;i++){
   const auto& r=batch.ranges[i];
   if(!range(r.begin,r.end-r.begin)){c.faulted=true;throw std::runtime_error("queued invalidation outside arena backing");}
   c.rasterizer->InvalidateMemory(r.begin,r.end-r.begin);
  }

 }); } catch(...) { c.faulted=true; throw; }
}
extern "C" void lift_capture_observe_phase(unsigned,uint64_t);
static void output_buffer(Context& c,u32 index,const char* diagnostic,bool display,bool* image_presented=nullptr,uint64_t* host_sequence=nullptr){
 static bool menu_witness=false;if(!menu_witness){menu_witness=true;lift_capture_observe_phase(0,T8::FpsHud::State::NowNs());}
 require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");
 const auto& r=*c.buffers[index];
 const size_t slot=c.presents.Slot();
 // Wait on the submission that last used this slot before changing any resource.
 c.presents.Acquire([&](u64 tick){run_on_gpu(c,[&]{c.scheduler->Wait(tick);});});
 c.ppm_staging[slot].harvest();
 PresentImage* out_ptr=nullptr;
 run_on_gpu(c,[&]{
  VideoCore::TextureCache::ImageDesc desc(r.group,r.address);auto& cache=c.rasterizer->GetTextureCache();auto id=cache.FindImage(desc);cache.UpdateImage(id);auto& image=cache.GetImage(id);
  auto& out=prepare_output(c,image,videoout_format(r.group.attrib.pixel_format),slot);auto& scheduler=*c.scheduler;
  out_ptr=&out;
#ifdef T8B_NATIVE_DIAGNOSTICS
  std::fprintf(stderr,"T8_DRAIN_IMAGE op=%s image_id=%u uid=%llu guest=%llx src_fmt=%u out_fmt=%u image=%llx cmdbuf=%llx\n",diagnostic,id.index,(unsigned long long)image.image_uid,(unsigned long long)r.address,unsigned(image.info.pixel_format),unsigned(out.format),(unsigned long long)std::bit_cast<uint64_t>(VkImage(image.GetImage())),(unsigned long long)std::bit_cast<uint64_t>(VkCommandBuffer(scheduler.CommandBuffer())));
#endif
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
  native_readback(*c.instance,scheduler,vk::Image(out.image),out.format,out.width,out.height,r.address,image.info.guest_size,diagnostic);
#endif
 });
 if(!display)return;
 auto& out=*out_ptr;
 auto& swapchain=*c.swapchain;require(swapchain.AcquireNextImage(),"swapchain acquisition failed");
 LiftCapturePpmRequest ppm_req{};
 bool record_ppm=false;
 if(lift_capture_ppm_peek && out.width && out.height && out.width<=8192 && out.height<=8192){
  const uint64_t now_ns=T8::FpsHud::State::NowNs();
  const uint64_t mark_ns=lift_capture_reserved_id?lift_capture_reserved_id():0;
  const unsigned phase=lift_capture_phase?lift_capture_phase():0;
  unsigned fmt_kind=LIFT_PPM_FMT_RGBA8;
  bool fmt_ok=true;
  if(out.format==vk::Format::eB8G8R8A8Srgb)fmt_kind=LIFT_PPM_FMT_BGRA8;
  else if(out.format==vk::Format::eR8G8B8A8Srgb)fmt_kind=LIFT_PPM_FMT_RGBA8;
  else if(out.format==vk::Format::eA2R10G10B10UnormPack32)fmt_kind=LIFT_PPM_FMT_A2R10G10B10;
  else fmt_ok=false;
  const size_t bytes=size_t(out.width)*out.height*4;
  if(fmt_ok && lift_capture_ppm_peek(now_ns,mark_ns,phase,&ppm_req)){
   auto& ps=c.ppm_staging[slot];
   if(ps.ensure(*c.instance,bytes)){ps.width=out.width;ps.height=out.height;ps.fmt_kind=fmt_kind;record_ppm=true;}
  }
 }
 run_on_gpu(c,[&]{
  auto& scheduler=*c.scheduler;scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
  const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
  vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swapchain.Image(),.subresourceRange=range};
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
  const auto dst=swapchain.GetExtent();
  vk::ImageBlit blit{};blit.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1};blit.dstSubresource=blit.srcSubresource;blit.srcOffsets[1]=vk::Offset3D{int(out.width),int(out.height),1};blit.dstOffsets[1]=vk::Offset3D{int(dst.width),int(dst.height),1};
  Blackbox116::Command(cmd).blitImage(vk::Image(out.image),vk::ImageLayout::eTransferSrcOptimal,swapchain.Image(),vk::ImageLayout::eTransferDstOptimal,blit,vk::Filter::eLinear);
  if(record_ppm){
   auto& ps=c.ppm_staging[slot];
   const size_t bytes=size_t(ps.width)*ps.height*4;
   vk::BufferImageCopy copy{.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageExtent={ps.width,ps.height,1}};
   Blackbox116::Command(cmd).copyImageToBuffer(vk::Image(out.image),vk::ImageLayout::eTransferSrcOptimal,vk::Buffer(ps.buffer),copy);
   vk::BufferMemoryBarrier2 host_barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=vk::Buffer(ps.buffer),.offset=0,.size=bytes};
   Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&host_barrier});
  }
  auto& hud=c.hud_slots[slot];
  if(!hud)hud=std::make_unique<HudStaging>(*c.instance);
  hud->record(cmd,swapchain.Image(),dst,swapchain.GetSurfaceFormat().format);
  barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstStageMask=vk::PipelineStageFlagBits2::eNone;barrier.dstAccessMask={};barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::ePresentSrcKHR;
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
  Vulkan::SubmitInfo submit{};submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);submit.AddSignal(swapchain.GetPresentReadySemaphore(),0);const u64 submit_tick=scheduler.CurrentTick();scheduler.Flush(submit);c.presents.Submitted(submit_tick);
  if(record_ppm){
   c.ppm_staging[slot].req=ppm_req;
   c.ppm_staging[slot].pending=true;
   if(lift_capture_ppm_commit_request)lift_capture_ppm_commit_request(&ppm_req);
  }
  if(t488_present_requires_finish(swapchain.GetImageCount(),T8::Diag::Get(T8_DIAG_EOP)==T8_EOP_FINISH)){ T8::Profile::FinishScope site{T8::Profile::FinishSite::Present}; scheduler.Finish(); c.presents.Drained(); }
 });
 {std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};require(swapchain.Present(),"swapchain presentation failed");if(image_presented)*image_presented=true;if(host_sequence)++*host_sequence;}
 if(c.hud_slots[slot])c.hud_slots[slot]->state.Presented(T8::FpsHud::State::NowNs());
 c.presents.Presented();
 c.startup_hud.reset(); // last startup image remains displayed until this first guest frame
}
} // namespace
extern "C" int lift_vc_init(void* native_window,uint32_t width,uint32_t height,void* guest_base,size_t guest_size){
 ApiLock lock(api_mutex);
 if(context)return -EBUSY;
 t8_diag_reset();
 if(!native_window || !width || !height || guest_size<=0x400000 || guest_size>0x100000000ULL || (reinterpret_cast<uintptr_t>(guest_base)&0xffff) || (guest_size&0xffff))return -EINVAL;
#ifdef __SWITCH__
 if(!guest_base)return -EINVAL;
#endif
 try {
  T521::pipelines=0;T521::saves=0;T521::save_ns=0;T521::bytes=0;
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
  T1285::Freeze("sdmc:/switch/me1-imported-snapshot.cfg");
  char present_path[1024];T3059::Start(lift_session_path(present_path,sizeof(present_path),"present-waits.jsonl")?present_path:nullptr);
  char path116[1024];
  if(lift_session_path(path116,sizeof(path116),"candidate116-blackbox.bin")) Blackbox116::Start(path116);
  char path1354[1024];if(lift_session_path(path1354,sizeof(path1354),"candidate1354-va.log")) VA1354::Start(path1354);
  VA1354::FreezeGuard("sdmc:/switch/me1-sparse-guard.cfg");
  Candidate115::Freeze("sdmc:/switch/me1-115-a.cfg", "sdmc:/switch/me1-115-b.cfg");
  Candidate115::Evidence("115 copy frozen enabled=%u default=OFF robustness2=exact104\n",unsigned(T1285::enabled));
  {
    bool cp_prof_on = (T8_CP_PROF_DEFAULT != 0);
    if (!cp_prof_on) {
      if (std::FILE* f = std::fopen("sdmc:/switch/me1-cp-prof.cfg", "r")) {
        char c = 0;
        const size_t n = std::fread(&c, 1, 1, f);
        std::fclose(f);
        if (n == 1 && (c == '1' || c == 'y' || c == 'Y')) { cp_prof_on = true; }
      }
    }
    T8::CpProf::SetEnabled(cp_prof_on);
  }
  next->gpu=std::make_unique<AmdGpu::Liverpool>();next->gpu->ReserveCopyBufferSpace();next->gpu->SetVoPort(&next->port);
  next->instance=std::make_unique<Vulkan::Instance>(next->window,0,false,false);
  {
   const auto physical=next->instance->GetPhysicalDevice();
   const auto props=physical.getProperties();
   const auto families=physical.getQueueFamilyProperties();
   const auto family=next->instance->GetGraphicsQueueFamilyIndex();
   const auto bits=families.at(family).timestampValidBits;
   std::fprintf(stderr,"T171_GPU_TIMING vendor=%u device=%u driver=%u queue=%u valid_bits=%u period_ns=%.9g supported=%u\n",
    props.vendorID,props.deviceID,props.driverVersion,family,bits,props.limits.timestampPeriod,
    bits && props.limits.timestampPeriod>0);
  }
  next->scheduler=std::make_unique<Vulkan::Scheduler>(*next->instance);
  // Swapchain requires only Instance + Window, not Rasterizer/PipelineCache.
  next->swapchain=std::make_unique<Vulkan::Swapchain>(*next->instance,next->window);
#ifdef __SWITCH__
  next->startup_hud=std::make_unique<HudStaging>(*next->instance,true);
  require(next->startup_hud->mapped,"startup staging allocation failed");
  {
   T791::Observe observe(startup_progress,next.get());
   next->rasterizer=std::make_unique<Vulkan::Rasterizer>(*next->instance,*next->scheduler,next->gpu.get());
  VA1354::Dump("startup/resources");
  }
  if(next->startup_error)std::rethrow_exception(next->startup_error);
  require(next->startup_final,"cache preparation did not present a final result");
#else
  next->rasterizer=std::make_unique<Vulkan::Rasterizer>(*next->instance,*next->scheduler,next->gpu.get());
  VA1354::Dump("startup/resources");
#endif
#ifdef __SWITCH__
  next->rasterizer->MapMemory(Core::MemoryManager::ManagedMinimum,guest_size-Core::MemoryManager::ManagedMinimum);
#endif
  next->gpu->SubmitGfx(Libraries::GnmDriver::InitSequence350,{});next->drain();
  context=std::move(next);
  T2736::Arm();
  try{start_cache_writer(*context);}catch(const std::exception& error){log_error("vkpc_worker",error.what());}
#ifdef __SWITCH__
  invalidations.Open(Core::MemoryManager::ManagedMinimum,guest_size);
#else
  invalidations.Open(0,UINT64_MAX);
#endif
  T8::Profile::snapshots.Reset();
  if(lift_capture_ppm_prepare)lift_capture_ppm_prepare();
  last_flip_ns=0;std::fprintf(stderr,"T8B_INIT arena_backing=%zu bounded_async=1 InitSequence350=complete\n",guest_size);return 0;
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
extern "C" int lift_vc_submit_gfx_capture(const LiftVcSpan* dcbs,uint32_t nd,const LiftVcSpan* ccbs,uint32_t nc,
                                             LiftVcCapture capture,LiftVcRelease release,void* opaque){
 return invoke("submit_gfx",[&]{
  auto& c=active();
#ifndef T8B_SUBMIT_TEST
  apply_invalidations(c);
#endif
  c.cache_boundary=false;
  c.pending.Enqueue(*c.gpu,c.faulted,dcbs,nd,ccbs,nc,capture,release,opaque,range);
#ifdef T413_REPLAY_TEST
  if(std::getenv("T413_REPLAY_DRAIN")){c.wait_pending();c.rasterizer->Finish();}
#endif
 });
}
extern "C" int lift_vc_submit_gfx(const LiftVcSpan* dcbs,uint32_t nd,const LiftVcSpan* ccbs,uint32_t nc){
 return lift_vc_submit_gfx_capture(dcbs,nd,ccbs,nc,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr);
}
/* T4098: lock-free watermark read from the guest thread (vo_flip admission). It
 * only touches the queue's atomic counter, never `context` or api_mutex, so it is
 * safe while the renderer is busy. */
extern "C" uint64_t lift_vc_presentation_generation(void){
 return T2004::Queue<AmdGpu::Liverpool>::Generation();
}
#ifndef T8B_SUBMIT_TEST
static std::mutex presentation_mutex;
static uint64_t presentation_sequence=0,presentation_host_sequence=0;
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
static std::atomic<uint32_t> g_vc_present_phase{0};
static std::atomic<uint64_t> g_vc_present_ticket{0};
extern "C" void lift_vc_present_trace_state(uint32_t* phase,uint64_t* ticket,uint64_t* cp_gen){
 if(phase)*phase=g_vc_present_phase.load(std::memory_order_relaxed);
 if(ticket)*ticket=g_vc_present_ticket.load(std::memory_order_relaxed);
 if(cp_gen)*cp_gen=T2004::Queue<AmdGpu::Liverpool>::Generation();
}
#endif
extern "C" int lift_vc_present(uint32_t index,uint64_t flip_arg){
 return lift_vc_present_at(index,flip_arg,UINT64_MAX);
}
extern "C" int lift_vc_present_at(uint32_t index,uint64_t flip_arg,uint64_t wait_generation){
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
 g_vc_present_ticket.store(0,std::memory_order_relaxed);
 g_vc_present_phase.store(1,std::memory_order_relaxed);
#endif
 std::lock_guard serial(presentation_mutex);
 const uint64_t sequence=++presentation_sequence;
 bool image_presented=false;
 auto measurement=T3059::Begin(T8::Profile::Now);measurement.stage=1;
 LiftVcProfile delta{};
 lift_joint_present_begin(measurement.generation,measurement.frame);
 int present_result=0;
 {
  char message[256]{};
  try {
   std::vector<uint64_t> tickets;
   AmdGpu::Liverpool* gpu=nullptr;
   std::optional<ApiLock> lock(std::in_place,api_mutex);
   lift_async_present_handoff();
   {
    auto& c=active();
    if(lift_r0v3_poll_capture)lift_r0v3_poll_capture();
    apply_invalidations(c);
    require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");
    c.pending.Retire(*c.gpu);
    /* T4098: wait only the FIFO prefix published at or before this flip's
     * admission. UINT64_MAX preserves the previous "all pending" behaviour. */
    tickets=c.pending.PendingTicketsThrough(wait_generation);
    for(uint64_t ticket:tickets){
     if(!ticket)throw std::runtime_error("CP ticket did not complete; retain command owners");
    }
    gpu=c.gpu.get();
   }
   measurement.stage=2;
   if(!tickets.empty()){
    lock.reset();
    for(uint64_t ticket:tickets){
     lift_joint_wait(ticket);
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
     g_vc_present_ticket.store(ticket,std::memory_order_relaxed);
     g_vc_present_phase.store(2,std::memory_order_relaxed);
#endif
     if(!measurement.WaitTicket(ticket,[&]{return gpu->WaitSubmitTicket(ticket);})){
      throw std::runtime_error("CP ticket did not complete; retain command owners");
     }
    }
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
    g_vc_present_phase.store(3,std::memory_order_relaxed);
    g_vc_present_ticket.store(0,std::memory_order_relaxed);
#endif
    lock.emplace(api_mutex);
   }
   auto& c=active();
   c.pending.Retire(*c.gpu);
   /* T4098: every batch published before this flip carries gen<=wait_generation and
    * was waited above; later submits carry a higher generation, so this cheap check
    * closes the old api_mutex window (600-609) without rescanning at wake-up. Skip
    * it on the UINT64_MAX sentinel: there it keeps today's semantics by design. */
   require(wait_generation==UINT64_MAX || !c.pending.HasTicketsThrough(wait_generation),
           "CP batch published before this flip did not complete");
   apply_invalidations(c);
   require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");
   if(lift_async_present_complete_flip)lift_async_present_complete_flip();
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
   g_vc_present_phase.store(4,std::memory_order_relaxed);
#endif
   measurement.WaitGpu([&]{c.gpu->WaitGpuIdle();});
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
   g_vc_present_phase.store(5,std::memory_order_relaxed);
#endif
   c.pending.Retire(*c.gpu);
   measurement.stage=4;
   output_buffer(c,index,"present",true,&image_presented,&presentation_host_sequence);
  T3077::Frame();
  T2736::Emit(RV_FRAME);
  VideoCore::DirtyScanner::Counters dc{};
  run_on_gpu(c,[&]{
#ifdef T8_DRAW_PIPE
   c.rasterizer->DrainDrawPipe(Vulkan::DrawPipe::ReasonSubmissionEnd);
#endif
   auto& scanner=c.rasterizer->GetDirtyScanner();dc=scanner.TakeFlipCounters();scanner.AdvanceFrame();
   static uint64_t t8_occl_frames = 0;
   if (++t8_occl_frames >= 60) {
    const uint64_t draws = t8_take_draw_count ? t8_take_draw_count() : 0;
    const double draws_f = static_cast<double>(draws) / static_cast<double>(t8_occl_frames);
    char oline[512];
    int on = 0;
#ifdef T8_OCCLUSION_QUERY
    const auto os = T8::OcclusionQuery::TakeStats();
    on = std::snprintf(
        oline, sizeof(oline),
        "OCCL_STATS frames=%llu draws=%llu draws/f=%.1f occl_issued=%llu occl_real=%llu occl_synth=%llu occl_zero=%llu occl_end_prevalid=%llu occl_timeout=%llu\n",
        static_cast<unsigned long long>(t8_occl_frames),
        static_cast<unsigned long long>(draws), draws_f,
        static_cast<unsigned long long>(os.issued),
        static_cast<unsigned long long>(os.real),
        static_cast<unsigned long long>(os.synth),
        static_cast<unsigned long long>(os.zero),
        static_cast<unsigned long long>(os.end_prevalid),
        static_cast<unsigned long long>(os.timeout));
#elif defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    const auto os = c.rasterizer->TakeOcclusionStats();
    const double ms_avg = os.published
                              ? (static_cast<double>(os.ns_end_to_publish_sum) /
                                 static_cast<double>(os.published) / 1e6)
                              : 0.0;
    const double ms_max = static_cast<double>(os.ns_end_to_publish_max) / 1e6;
    on = std::snprintf(
        oline, sizeof(oline),
        "OCCL_STATS frames=%llu draws=%llu draws/f=%.1f occl_issued=%llu occl_published=%llu occl_lost=%llu reissued_unpublished=%llu lat_f0=%llu lat_f1=%llu lat_f2=%llu lat_f3p=%llu ms_end_to_publish_avg=%.3f ms_end_to_publish_max=%.3f pool_ready=%d host_query_reset=%d has_reset_fn=%d\n",
        static_cast<unsigned long long>(t8_occl_frames),
        static_cast<unsigned long long>(draws), draws_f,
        static_cast<unsigned long long>(os.issued),
        static_cast<unsigned long long>(os.published),
        static_cast<unsigned long long>(os.lost),
        static_cast<unsigned long long>(os.reissued_unpublished),
        static_cast<unsigned long long>(os.lat_f0),
        static_cast<unsigned long long>(os.lat_f1),
        static_cast<unsigned long long>(os.lat_f2),
        static_cast<unsigned long long>(os.lat_f3p),
        ms_avg, ms_max,
        os.pool_ready ? 1 : 0,
        os.host_query_reset ? 1 : 0,
        os.has_reset_fn ? 1 : 0);
#else
    on = std::snprintf(
        oline, sizeof(oline),
        "DRAW_STATS frames=%llu draws=%llu draws/f=%.1f\n",
        static_cast<unsigned long long>(t8_occl_frames),
        static_cast<unsigned long long>(draws), draws_f);
#endif
    t8_occl_frames = 0;
    if (on > 0 && static_cast<size_t>(on) < sizeof(oline) && lift_session_append_profile) {
     (void)lift_session_append_profile(oline, static_cast<unsigned long>(on), 1);
    }
   }
   PublishHudPass();
   T633::Flush();
#ifdef __SWITCH__
   T487::FrameBoundary(*c.scheduler,*c.instance);
#endif
  });
  const auto now=T8::Profile::Now();
  const auto f=last_flip_ns?now-last_flip_ns:0;last_flip_ns=now;
  uint64_t cp_frame_ns=0;
#ifdef __SWITCH__
  // Kernel CPU ticks count actual CP execution, excluding time blocked on GPU.
  static uint32_t previous_handle=0; static uint64_t previous_ticks=0;
  uint32_t cp_handle=lift_2c0_role_handle(LIFT_2C0_CP); u64 cp_ticks=0;
  if(cp_handle && R_SUCCEEDED(svcGetInfo(&cp_ticks,InfoType_ThreadTickCount,cp_handle,TickCountInfo_Total))) {
   if(cp_handle==previous_handle && cp_ticks>=previous_ticks) cp_frame_ns=armTicksToNs(cp_ticks-previous_ticks);
   previous_handle=cp_handle; previous_ticks=cp_ticks;
  } else {previous_handle=0; previous_ticks=0;}
#else
  cp_frame_ns=T8::Profile::cp.exchange(0);
#endif
  {
   std::lock_guard lock(hud_measurement_mutex);
   auto& h=hud_measurement_cache; h.frames=1; h.valid&=~31u;
#ifdef __SWITCH__
   if(cp_handle && previous_handle==cp_handle && cp_frame_ns) {h.cp_cpu_ns=cp_frame_ns;h.valid|=T8HudCpCpu;}
#endif
#ifdef __SWITCH__
   static uint32_t old_guest_handle=0;static uint64_t old_guest_ticks=0;
   const auto gh=lift_2c0_role_handle(LIFT_2C0_GUEST);u64 gt=0;
   if(gh && R_SUCCEEDED(svcGetInfo(&gt,InfoType_ThreadTickCount,gh,TickCountInfo_Total))) {
    if(gh==old_guest_handle && gt>=old_guest_ticks) {h.guest_cpu_ns=armTicksToNs(gt-old_guest_ticks);h.valid|=T8HudGuestCpu;}
    old_guest_handle=gh;old_guest_ticks=gt;
   } else {old_guest_handle=0;old_guest_ticks=0;}
#endif
   // Existing asynchronous timestamp totals describe completed submissions, not frames.
   static uint64_t old_gpu=0,old_submits=0;
   const auto gn=T8::Profile::gpu_ns.load(), gs=T8::Profile::gpu_ts_submits.load();
   h.gpu_submits=gs-old_submits;h.gpu_elapsed_ns=gn-old_gpu;
   if(h.gpu_submits)h.valid|=T8HudGpuElapsed;
   old_gpu=gn;old_submits=gs;hud_publish_ns=now;
  }
  delta=LiftVcProfile{1,f,cp_frame_ns,
   T8::Profile::scan.exchange(0),T8::Profile::upload.exchange(0),wait_gpu_idle_ns.exchange(0)+finish_ns.exchange(0)+wait_idle_ns.exchange(0),
   T8::Profile::finish.exchange(0),api_fail.exchange(0),api_wait.exchange(0),
   dc.bytes_hashed,dc.invalidations,dc.gen_skips,dc.t8_scan_unmapped,dc.t8_never_gpu_modified,dc.t8_upload_unscanned};
   c.cache_boundary=true;measurement.stage=5;
  }catch(const std::exception& error){
   std::snprintf(message,sizeof(message),"%s",error.what());
   present_result=-EIO;
  }
  if(present_result){
   T2736::Emit(RV_ERROR,nullptr,nullptr,nullptr,0,nullptr,0,0,0,8,message,std::strlen(message));T2736::Fail(8);
   T8::Profile::snapshots.Error("present",message);
  }
 }
 auto identity=T3059::End(measurement,present_result);
 T8::Profile::snapshots.PublishOutcome(delta,identity.generation,identity.id,identity.state,1,sequence,false,image_presented,presentation_host_sequence);
 lift_joint_present_end(identity.generation,identity.id,identity.state);
#if defined(LIFT_PRESENT_TRACE) && LIFT_PRESENT_TRACE
 g_vc_present_phase.store(0,std::memory_order_relaxed);
#endif
 return present_result;
}
extern "C" int lift_vc_presentation_snapshot(LiftVcPresentationSnapshot* out){
 if(!out || out->size!=sizeof(*out) || out->version!=1)return 0;
 return T8::Profile::snapshots.ReadPresentation(*out);
}
extern "C" void lift_vc_note_fast_invalidation(void){ ++T400::fast; }
extern "C" void lift_vc_invalidate_memory(uint64_t address,size_t size){
 // External guest/HLE producer only: renderer CP callbacks do not call this ABI.
 // Full queue is backpressure. NEVER acquire api_mutex while holding queue.mutex.
 const auto result=invalidations.Push(address,size);
 if(result.state!=T8::InvalidationQueue::State::Full)return;
#if T8_INVAL_DIAG
 const auto ov_t0=T8::Profile::Now();
#endif
 (void)invoke("invalidate_overflow",[&]{
  if(!invalidations.Current(result.session))return; // old session already torn down
  auto& c=active();
  apply_invalidations(c);
  // Incoming range was validated under the same session's queue lock, but not queued.
  // Apply it directly so other producers cannot refill our freed slot first.
  try {run_on_gpu(c,[&]{
   require(range(address,size),"overflow invalidation outside arena backing");
   c.rasterizer->InvalidateMemory(address,size);
 
  });}catch(...){c.faulted=true;throw;}
 });
#if T8_INVAL_DIAG
 invalidations.RecordOverflowNs(T8::Profile::Now()-ov_t0);
#endif
}
extern "C" void lift_vkpc_format(char* out,size_t cap){
 std::snprintf(out,cap,"vkpc_saves=%llu vkpc_save_ms=%.3f vkpc_bytes=%llu vkpc_first_skip=%s vkpc_skip=%s vkpc_profile=%s vkpc_errno=%d vkpc_skip_empty=%llu vkpc_skip_clean=%llu vkpc_skip_interval=%llu vkpc_write_errors=%llu",
 (unsigned long long)T521::saves.load(std::memory_order_relaxed),
 T521::save_ns.load(std::memory_order_relaxed)/1e6,
 (unsigned long long)T521::bytes.load(std::memory_order_relaxed),
 T521::ReasonName(T521::first_skip.load()),T521::ReasonName(T521::last_skip.load()),
 T8::Cache::ProfileStatusName(),T8::Cache::profile_errno.load(),
 (unsigned long long)T521::skip_counts[unsigned(T521::Reason::EmptyDirectory)].load(),
 (unsigned long long)T521::skip_counts[unsigned(T521::Reason::NoNewPipelines)].load(),
 (unsigned long long)T521::skip_counts[unsigned(T521::Reason::Interval)].load(),
 (unsigned long long)T521::skip_counts[unsigned(T521::Reason::WriteError)].load());
}
extern "C" int lift_vc_profile_error_snapshot(LiftVcProfileError* out){
 return out && T8::Profile::snapshots.ReadError(*out);
}
extern "C" int lift_capture_present_trace_adopt(){std::lock_guard g(T3059::mutex);T3059::capture_tracked=true;return lift_capture_io_adopt(T3059::file);}
#ifdef T8_DRAW_PIPE
struct DrawPipeBaseline {
 bool valid = false;
 uint64_t frames = 0;
 u64 packets = 0;
 u64 drains = 0;
 u64 drain_cycles = 0;
 u64 busy_cycles = 0;
 std::array<u64, Vulkan::DrawPipe::NumReasons> cycles_by_reason{};
};
static DrawPipeBaseline g_draw_pipe_baseline{};
#endif


extern "C" void lift_vc_present_mark(){
 T3059::Mark();
 T8::CpProf::Reset();
#ifdef T8_DRAW_PIPE
 ApiLock lock(api_mutex);
 if(context && context->rasterizer){
  if(const auto* dp = context->rasterizer->GetDrawPipe()){
   LiftVcProfile prof{};
   g_draw_pipe_baseline.frames = T8::Profile::snapshots.Read(prof) ? prof.frames : 0;
   g_draw_pipe_baseline.packets = dp->packets;
   g_draw_pipe_baseline.drains = dp->drains;
   g_draw_pipe_baseline.drain_cycles = dp->drain_cycles;
   g_draw_pipe_baseline.busy_cycles = dp->busy_cycles.load(std::memory_order_relaxed);
   g_draw_pipe_baseline.cycles_by_reason = dp->cycles_by_reason;
   g_draw_pipe_baseline.valid = true;
  }
 }
#endif
}
extern "C" void lift_vc_present_close(){T3059::Close();}
extern "C" int lift_vc_present_boundary(uint64_t* id){return id && T3059::Boundary(id);}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot* out){return out && T8::Profile::snapshots.ReadPresent(*out);}
extern "C" int lift_vc_profile_snapshot(LiftVcProfile* out){
 return out && T8::Profile::snapshots.Read(*out);
}

extern "C" void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink sink,void* ctx){T8::Profile::snapshots.SetFatalSink(sink,ctx);}
extern "C" int lift_vc_shutdown_snapshot(LiftVcShutdownStatus* out){return out&&T8::Profile::snapshots.ReadShutdown(*out);}
#ifdef T8_DRAW_PIPE
static double draw_pipe_ticks_to_ms(u64 ticks) noexcept {
#ifdef __SWITCH__
 return static_cast<double>(armTicksToNs(ticks)) / 1e6;
#else
 return static_cast<double>(ticks) / 1e6;
#endif
}

static const char* draw_pipe_reason_name(u32 r, char* buf, size_t cap) {
 switch (r) {
  case Vulkan::DrawPipe::ReasonConstRam: return "ConstRam";
  case Vulkan::DrawPipe::ReasonCommands: return "Commands";
  case Vulkan::DrawPipe::ReasonCompute: return "Compute";
  case Vulkan::DrawPipe::ReasonSubmissionEnd: return "SubEnd";
  case Vulkan::DrawPipe::ReasonDraw: return "Draw";
  case Vulkan::DrawPipe::ReasonRasterizer: return "Rasterizer";
  default: std::snprintf(buf, cap, "PM4_%02x", r); return buf;
 }
}

static u64 draw_pipe_delta(u64 cur, u64 base) noexcept {
 return cur > base ? cur - base : 0;
}

static void emit_draw_pipe_summary(const Vulkan::DrawPipe& pipe, uint64_t frames) {
 const uint64_t denom = frames ? frames : 1;
 const bool has_base = g_draw_pipe_baseline.valid;
 const u64 packets = has_base ? draw_pipe_delta(pipe.packets, g_draw_pipe_baseline.packets) : pipe.packets;
 const u64 drains = has_base ? draw_pipe_delta(pipe.drains, g_draw_pipe_baseline.drains) : pipe.drains;
 const u64 drain_cycles = has_base ? draw_pipe_delta(pipe.drain_cycles, g_draw_pipe_baseline.drain_cycles) : pipe.drain_cycles;
 const u64 busy_raw = pipe.busy_cycles.load(std::memory_order_relaxed);
 const u64 busy_cycles = has_base ? draw_pipe_delta(busy_raw, g_draw_pipe_baseline.busy_cycles) : busy_raw;
 const double drain_ms_f = draw_pipe_ticks_to_ms(drain_cycles) / static_cast<double>(denom);
 const double busy_ms_f = draw_pipe_ticks_to_ms(busy_cycles) / static_cast<double>(denom);
 std::array<std::pair<u64, u32>, 3> top{};
 for (u32 i = 0; i < Vulkan::DrawPipe::NumReasons; ++i) {
  const u64 c = has_base ? draw_pipe_delta(pipe.cycles_by_reason[i], g_draw_pipe_baseline.cycles_by_reason[i]) : pipe.cycles_by_reason[i];
  if (!c) continue;
  for (size_t k = 0; k < top.size(); ++k) {
   if (c > top[k].first) {
    for (size_t j = top.size() - 1; j > k; --j) top[j] = top[j - 1];
    top[k] = {c, i};
    break;
   }
  }
 }
 char b0[16], b1[16], b2[16];
 const char* n0 = top[0].first ? draw_pipe_reason_name(top[0].second, b0, sizeof(b0)) : "none";
 const char* n1 = top[1].first ? draw_pipe_reason_name(top[1].second, b1, sizeof(b1)) : "none";
 const char* n2 = top[2].first ? draw_pipe_reason_name(top[2].second, b2, sizeof(b2)) : "none";
 char line[512];
 const char* build = lift_session_build ? lift_session_build() : "unknown";
 const char* run = lift_session_run ? lift_session_run() : "unknown";
 int n = std::snprintf(
     line, sizeof(line),
     "build=%s run=%s DRAW_PIPE frames=%llu packets=%llu drains=%llu drain_ms_f=%.3f busy_ms_f=%.3f top=%s:%.3f,%s:%.3f,%s:%.3f\n",
     build ? build : "unknown", run ? run : "unknown",
     static_cast<unsigned long long>(frames),
     static_cast<unsigned long long>(packets),
     static_cast<unsigned long long>(drains),
     drain_ms_f, busy_ms_f,
     n0, draw_pipe_ticks_to_ms(top[0].first) / static_cast<double>(denom),
     n1, draw_pipe_ticks_to_ms(top[1].first) / static_cast<double>(denom),
     n2, draw_pipe_ticks_to_ms(top[2].first) / static_cast<double>(denom));
 if (n > 0 && static_cast<size_t>(n) < sizeof(line)) {
  std::fprintf(stderr, "%s", line);
  if (lift_session_append_profile) {
   (void)lift_session_append_profile(line, static_cast<unsigned long>(n), 1);
  }
 }
}

static std::atomic<bool> g_draw_pipe_summary_emitted{false};
static void emit_draw_pipe_summary_once_locked() {
 if (context && context->rasterizer) {
  if (const auto* dp = context->rasterizer->GetDrawPipe()) {
   if (!g_draw_pipe_summary_emitted.exchange(true, std::memory_order_acq_rel)) {
    LiftVcProfile prof{};
    uint64_t frames = T3059::total_frames;
    if (!frames && T8::Profile::snapshots.Read(prof)) {
     frames = g_draw_pipe_baseline.valid ? draw_pipe_delta(prof.frames, g_draw_pipe_baseline.frames) : prof.frames;
    }
    emit_draw_pipe_summary(*dp, frames);
   }
  }
 }
}
#endif

#if T8_INVAL_DIAG
static std::atomic<bool> g_inval_summary_emitted{false};
static void emit_inval_queue_summary_once() {
 if (g_inval_summary_emitted.exchange(true, std::memory_order_acq_rel)) {
  return;
 }
 const auto s = invalidations.DiagSnapshot();
 const char* build = lift_session_build ? lift_session_build() : "unknown";
 const char* run = lift_session_run ? lift_session_run() : "unknown";
 char line[512];
 const double overflow_ms = static_cast<double>(s.overflow_ns) / 1e6;
 int n = std::snprintf(
     line, sizeof(line),
     "build=%s run=%s INVAL_QUEUE cap=%zu large=%d calls=%llu merged=%llu full=%llu overflow_ns=%llu overflow_ms=%.3f takes=%llu take_ranges=%llu max_depth=%llu\n",
     build ? build : "unknown", run ? run : "unknown",
     T8::InvalidationQueue::kCapacity, T8_INVAL_QUEUE_LARGE ? 1 : 0,
     static_cast<unsigned long long>(s.calls),
     static_cast<unsigned long long>(s.merged),
     static_cast<unsigned long long>(s.full),
     static_cast<unsigned long long>(s.overflow_ns),
     overflow_ms,
     static_cast<unsigned long long>(s.takes),
     static_cast<unsigned long long>(s.take_ranges),
     static_cast<unsigned long long>(s.max_depth));
 if (n > 0 && static_cast<size_t>(n) < sizeof(line)) {
  std::fprintf(stderr, "%s", line);
  if (lift_session_append_profile) {
   (void)lift_session_append_profile(line, static_cast<unsigned long>(n), 1);
  }
 }
}
#endif

extern "C" void lift_vc_emit_draw_pipe_summary(void) {
#if T8_INVAL_DIAG
 emit_inval_queue_summary_once();
#endif
#ifdef T8_DRAW_PIPE
 if (g_draw_pipe_summary_emitted.load(std::memory_order_acquire)) {
  return;
 }
 ApiLock lock(api_mutex);
 emit_draw_pipe_summary_once_locked();
#endif
}

extern "C" void lift_vc_shutdown(){
 std::lock_guard serial(presentation_mutex);
 t8_cp_prof_finalize_and_emit();
 T3059::Stop();
 LiftVcShutdownStatus shutdown{};
 {ApiLock lock(api_mutex);
 if(context){
  if(context->cache_writer.joinable()){context->cache_writer.request_stop();context->cache_writer.join();}
  shutdown=T8::PrepareShutdown([&]{apply_invalidations(*context,true);},[&]{
   context->drain();
   T8::Profile::Scope timer{wait_idle_ns};
   require(context->instance->GetDevice().waitIdle()==vk::Result::eSuccess,"shutdown device idle failed");
  });
  if(!shutdown.drain_completed){
   // No idle guarantee: never run destructors over possibly live CP/GPU resources.
   shutdown.resources_abandoned=1;(void)context.release();
  }
  T8::Profile::snapshots.SetShutdown(shutdown);
  if(shutdown.drain_completed) try{
#ifdef T8_DRAIN_TEST
   if(std::getenv("T8_SHUTDOWN_WAIT_TEST")){context->gpu->CancelAndWaitForTest();std::fprintf(stderr,"T8_DRAIN_STOP_WAIT_OK\n");}
#endif
   if(context->rasterizer){
#ifdef T8_DRAW_PIPE
    emit_draw_pipe_summary_once_locked();
#endif
    auto& pcache=context->rasterizer->GetPipelineCache();
    pcache.Sync();
#if defined(__SWITCH__) || defined(ME1_PC_PIPELINE_CACHE_OVERLAY)
    const auto vk_handle=pcache.Handle();
    if(vk_handle){
     auto [rc,blob]=context->instance->GetDevice().getPipelineCacheData(vk_handle);
     if(rc==vk::Result::eSuccess && blob.size()>=32){
      auto cache_dir=Storage::DataBase::Instance().Directory();
      std::error_code ec;
      std::filesystem::create_directories(cache_dir,ec);
      const auto dst=cache_dir/"vkpc.bin";
      if(cache_dir.empty() || !T8::Cache::Write(dst,blob.data(),blob.size()))
       log_error("cache_write","vkpc replacement failed; previous cache retained");
     }
    }
#endif
   }
  }
  catch(const std::exception& error){log_error("shutdown",error.what());}
  if(shutdown.drain_completed) {for(auto& ps:context->ppm_staging)ps.harvest();context.reset();T8::Cache::Report();}
 }
#if T8_INVAL_DIAG
 emit_inval_queue_summary_once();
#endif
 if(!shutdown.resources_abandoned) clear_arena();
 } // release API before persistence/fatal exit
 T2736::Stop();
 if(shutdown.resources_abandoned){
  try{T8::Profile::snapshots.PersistFatal(shutdown);}catch(...){/* persistence failure cannot cancel fatal exit */}
  std::abort(); // process exit, no C++ teardown; OS reclaims abandoned resources
 }
 Common::Log::Flush();std::fflush(nullptr);
#ifdef __SWITCH__
 if(FILE* log=std::fopen("sdmc:/me1/t8-upstream.log","a")){if(::fsync(fileno(log))!=0)std::fprintf(stderr,"T8B_ERROR shutdown log fsync failed\n");std::fclose(log);}
#endif
}

extern "C" int lift_vc_is_cp_thread(void);
extern "C" int lift_vc_drain_cp(void){
 if(lift_vc_is_cp_thread())return -EDEADLK;
 return invoke("drain_cp",[&]{
  if(!context)return;
  auto& c=active();
  c.wait_pending();
  if(c.gpu)c.gpu->WaitGpuIdle();
 });
}

#endif // !T8B_SUBMIT_TEST

// Independent cumulative counters: no change to the shared LiftVcProfile ABI.
extern "C" void lift_vc_gpu_hash_metrics(uint64_t* values) {
 values[0]=T8::Profile::gpu_ns.load(std::memory_order_relaxed);
 values[1]=T8::Profile::gpu_ts_submits.load(std::memory_order_relaxed);
 values[2]=T8::Profile::unmap_bumps.load(std::memory_order_relaxed);
 values[3]=T8::Profile::pages_never.load(std::memory_order_relaxed);
 values[4]=T8::Profile::pages_known_rehash.load(std::memory_order_relaxed);
}

// Strong Level 2 facade; shared implementation is also exercised by host tests.
#include "t8_overlay_bridge.inc"

extern "C" void t8_phase0_counters(uint64_t* dst, size_t count) {
 if (!dst || count<11) return;
 dst[0]=T8::Profile::submits.load(std::memory_order_relaxed);
 dst[1]=T8::Profile::fin_eop.load(std::memory_order_relaxed);
 dst[2]=T8::Profile::fin_relmem.load(std::memory_order_relaxed);
 dst[3]=T8::Profile::fin_buf.load(std::memory_order_relaxed);
 dst[4]=T8::Profile::fin_img.load(std::memory_order_relaxed);
 dst[5]=T8::Profile::fin_present.load(std::memory_order_relaxed);
 dst[6]=T8::Profile::fin_other.load(std::memory_order_relaxed);
 dst[7]=T8::Profile::img_upload_bytes.load(std::memory_order_relaxed);
 dst[8]=T8::Profile::rt_reuploads.load(std::memory_order_relaxed);
 dst[9]=T8::Profile::t450_gpu_dirty_marks.load(std::memory_order_relaxed);
 dst[10]=T8::Profile::stencil_refreshes.load(std::memory_order_relaxed);
 if (count>=13) {
  dst[11]=T8::Profile::stencil_clear_fast.load(std::memory_order_relaxed);
  dst[12]=T8::Profile::stencil_copy_fallback.load(std::memory_order_relaxed);
 }
}

extern "C" void t497_cp_counters(uint64_t* dst, size_t count) {
 if (!dst || count < 6) return;
 std::atomic<uint64_t>* const counters[] = {&T8::Profile::cp_pm4_ns, &T8::Profile::cp_t351_flush_ns,
  &T8::Profile::cp_upload_ns, &T8::Profile::cp_detile_ns, &T8::Profile::cp_stencil_ns, &T8::Profile::cp_submit_ns};
 for (size_t i=0; i<6; ++i) dst[i]=counters[i]->load(std::memory_order_relaxed);
}

extern "C" int lift_vc_is_cp_thread(void){return context && context->gpu && context->gpu->IsCpThread();}

extern "C" void t8_cp_prof_finalize_and_emit(void) {
  if (T8::CpProf::g_state.finalized.exchange(1, std::memory_order_acq_rel) != 0) {
    return;
  }
  const T8::CpProf::Snapshot snap = T8::CpProf::CaptureSnapshot(true);
  if (!snap.enabled) {
    return;
  }
  const char* build = lift_session_build ? lift_session_build() : "unknown";
  const char* run = lift_session_run ? lift_session_run() : "unknown";
  char json[8192];
  const size_t jlen = T8::CpProf::FormatJson(snap, build, run, json, sizeof(json));
  char path[512];
  if (jlen > 0 && lift_session_path && lift_session_path(path, sizeof(path), "r0-cp-top20.json")) {
    const int fd = ::open(path, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (fd >= 0) {
      size_t off = 0;
      while (off < jlen) {
        const ssize_t w = ::write(fd, json + off, jlen - off);
        if (w <= 0) { break; }
        off += static_cast<size_t>(w);
      }
      ::fsync(fd);
      ::close(fd);
    }
  }
  if (lift_session_append_profile) {
    char line[512];
    const double self_us = static_cast<double>(snap.total_self_ns) / 1000.0;
    const double us_draw = snap.draws ? (self_us / static_cast<double>(snap.draws)) : 0.0;
    int n = std::snprintf(
        line, sizeof(line),
        "build=%s run=%s CP_TOP20 enabled=1 draws=%llu dispatches=%llu submits=%llu self_us=%.1f us_draw=%.2f ovf=%llu unm=%llu\n",
        build ? build : "unknown", run ? run : "unknown",
        static_cast<unsigned long long>(snap.draws),
        static_cast<unsigned long long>(snap.dispatches),
        static_cast<unsigned long long>(snap.submits),
        self_us, us_draw,
        static_cast<unsigned long long>(snap.overflow),
        static_cast<unsigned long long>(snap.unmatched));
    if (n > 0 && static_cast<size_t>(n) < sizeof(line)) {
      (void)lift_session_append_profile(line, static_cast<unsigned long>(n), 1);
    }
    uint32_t emitted = 0;
    for (uint16_t i = 0; i < T8::CpProf::kNumScopes && emitted < 20; ++i) {
      const uint16_t id = snap.order[i];
      if (snap.calls[id] == 0) { continue; }
      const double su = static_cast<double>(snap.self_ns[id]) / 1000.0;
      const double tu = static_cast<double>(snap.total_ns[id]) / 1000.0;
      const double ud = snap.draws ? (su / static_cast<double>(snap.draws)) : 0.0;
      n = std::snprintf(
          line, sizeof(line),
          "CP_TOP20_ROW rank=%u name=%s self_us=%.1f total_us=%.1f calls=%llu us_draw=%.3f\n",
          emitted + 1, T8::CpProf::kScopeNames[id], su, tu,
          static_cast<unsigned long long>(snap.calls[id]), ud);
      if (n > 0 && static_cast<size_t>(n) < sizeof(line)) {
        (void)lift_session_append_profile(line, static_cast<unsigned long>(n), 1);
      }
      ++emitted;
    }
  }
}
