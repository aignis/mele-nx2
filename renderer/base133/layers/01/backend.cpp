#include "lift_flip_probe.h"
#include "t2004_owned_submit.h"
#include "t2538_indirect_owner.h"
#include "t2567_submit_measure.h"
#include "t2600_flip_measure.h"
#include "t2595_flip_completion.h"
#include "blackbox116.h"
#include "candidate115.h"
#include "t1285_snapshot.h"
#include "t8_diag_switches.h"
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
#include <functional>
#include <condition_variable>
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
#include "t487_gpu_passes.h"
#include "t400_metrics.h"
#include "t8_shutdown_guard.h"
#if !defined(__SWITCH__) && defined(T8B_NATIVE_DIAGNOSTICS)
void native_readback(const Vulkan::Instance&,Vulkan::Scheduler&,vk::Image,vk::Format,u32,u32,u64,u64,const char*);
#endif
extern "C" void lift_2c0_bind(const char*,int);
#include "t2004_owned_submit.h"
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
std::atomic<uint64_t> wait_gpu_idle_ns{}, finish_ns{}, wait_idle_ns{};
bool range(u64,u64);


// One FIFO for API operations, distinct from Liverpool's priority command queue.
// API admission never holds execution_mutex while CP processes an older frame.
class ApiFifo {
 struct Completion {bool done=false;std::exception_ptr error;};
 struct Job {std::function<void()> run;size_t bytes;
             std::shared_ptr<Completion> completion;};
 std::mutex mutex;
 std::condition_variable changed;
 std::deque<Job> jobs;
 size_t count=0,bytes=0;
 bool closing=false;
 std::exception_ptr failure;
 std::jthread worker;
 void process(){
#ifdef __SWITCH__
  lift_2c0_bind("vc-api",0);
#endif
  for(;;){
   Job job;
   {std::unique_lock lock(mutex);changed.wait(lock,[this]{return closing || !jobs.empty();});
    if(jobs.empty())return;
    job=std::move(jobs.front());jobs.pop_front();}
   std::exception_ptr error;
   {std::unique_lock execution(execution_mutex);
    {std::lock_guard lock(mutex);error=failure;}
    if(!error)try{job.run();}catch(...){error=std::current_exception();}
   }
   // Destroy unsubmitted captures before exposing the freed admission budget.
   job.run={};
   {std::lock_guard lock(mutex);
    if(error && !failure)failure=error;
    --count;bytes-=job.bytes;lift_flip_probe_pair(LIFT_FLIP_FIFO_STATE,(uintptr_t)this,count,bytes);
    if(job.completion){job.completion->error=error;job.completion->done=true;}
    changed.notify_all();}
  }
 }
 void put(std::function<void()> fn,size_t n,std::shared_ptr<Completion> completion){
  std::unique_lock lock(mutex);
  lift_flip_probe_pair(LIFT_FLIP_FIFO_STATE,(uintptr_t)this,count,bytes);
  {T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)this,LIFT_FLIP_API_ADMISSION};
  changed.wait(lock,[&]{return closing || failure || (count<4 && n<=T2004::MaxQueuedBytes-bytes);});}
  if(failure)std::rethrow_exception(failure);
  require(!closing,"renderer FIFO closed");
  // The job owns all asynchronous captures before it becomes visible to worker.
  jobs.push_back(Job{std::move(fn),n,std::move(completion)});
  ++count;bytes+=n;lift_flip_probe_pair(LIFT_FLIP_FIFO_STATE,(uintptr_t)this,count,bytes);changed.notify_all();
 }
public:
 std::mutex execution_mutex;
 ApiFifo():worker([this]{process();}){}
 ~ApiFifo(){Close();}
 void Check(){std::lock_guard lock(mutex);if(failure)std::rethrow_exception(failure);require(!closing,"renderer FIFO closed");}
 void Post(std::function<void()> fn,size_t n=0){put(std::move(fn),n,{});}
 void Run(std::function<void()> fn){
  auto completion=std::make_shared<Completion>();put(std::move(fn),0,completion);
  std::unique_lock lock(mutex);
  {T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)this,LIFT_FLIP_API_COMPLETION};
  changed.wait(lock,[&]{return completion->done;});}
  if(completion->error)std::rethrow_exception(completion->error);
 }
 void Close(){
  {std::lock_guard lock(mutex);closing=true;changed.notify_all();}
  if(worker.joinable())worker.join();
 }
};
// Capture callbacks can refer to bridge stack/staging storage. Invoke them on
// the caller, then transfer only descriptors and a shared owner to the FIFO.
struct CapturedSubmit {
 std::vector<LiftVcSpan> d,c;
 std::shared_ptr<void> owner;
 size_t bytes=0;
 bool live_indirect=false;
 static CapturedSubmit Capture(const LiftVcSpan* ds,uint32_t nd,const LiftVcSpan* cs,uint32_t nc,
                               LiftVcCapture capture,LiftVcRelease release,void* opaque){
  require(nd<=T2004::MaxSpans && (!nd || ds) && (!nc || (cs && nc==nd)) && capture && release,"invalid submit arrays/capture");
  CapturedSubmit out;
  if(nd)out.d.assign(ds,ds+nd);if(nc)out.c.assign(cs,cs+nc);
  auto validate=[&](const LiftVcSpan& span,bool constant){
   if(!span.dwords){require(constant,"Submitting a null DCB");return;}
   const size_t n=size_t(span.dwords)*4;
   require(span.dwords<=0xfffff && span.words &&
           (capture!=T2004::CaptureCopy || !(reinterpret_cast<uintptr_t>(span.words)&3)) &&
           range(span.guest_addr,n) && n<=T2004::MaxBatchBytes-out.bytes,"invalid PM4 span");
   out.bytes+=n;
  };
  for(const auto& span:out.d)validate(span,false);
  for(const auto& span:out.c)validate(span,true);
  if(!nd)return out;
  void* owner=nullptr;
  const int result=capture(opaque,out.d.data(),nd,out.c.data(),nc,&owner);
  out.owner=std::shared_ptr<void>(owner,release);
  require(!result && owner,"PM4 capture failed");
  auto same=[](const LiftVcSpan& a,const LiftVcSpan& b){
   return a.dwords==b.dwords && a.guest_addr==b.guest_addr &&
          (!a.dwords || (a.words && !(reinterpret_cast<uintptr_t>(a.words)&3)));
  };
  for(size_t i=0;i<nd;++i)require(same(out.d[i],ds[i]),"capture changed DCB metadata");
  for(size_t i=0;i<nc;++i)require(same(out.c[i],cs[i]),"capture changed CCB metadata");
  auto commands=std::make_shared<T2538::Commands>();
  commands->root_owner=out.owner;commands->bytes=out.bytes;
  commands->live=T2538::producer_seen.load(std::memory_order_acquire);
  auto read=[](uint64_t address,size_t count)->std::span<const uint32_t>{
   require(range(address,count*4),"indirect commands outside guest arena");
#ifdef __SWITCH__
   return {reinterpret_cast<const uint32_t*>(T8::GuestToHost(address,count*4)),count};
#else
   return {reinterpret_cast<const uint32_t*>(address),count};
#endif
  };
  for(auto& d:out.d)commands->Audit({d.words,d.dwords});
  for(auto& c:out.c)commands->Audit({c.words,c.dwords});
  // CE may produce a DE indirect; classify its nested stream first.
  for(auto& c:out.c)commands->Scan({c.words,c.dwords},read);
  for(auto& d:out.d)commands->Scan({d.words,d.dwords},read);
  if(commands->live)T2538::producer_seen.store(true,std::memory_order_release);
  out.live_indirect=commands->has_indirect && commands->live;
  commands->Install();out.bytes=commands->bytes;out.owner=std::move(commands);
  return out;
 }
 static int Share(void* opaque,LiftVcSpan*,uint32_t,LiftVcSpan*,uint32_t,void** out){
  *out=new std::shared_ptr<void>(*static_cast<std::shared_ptr<void>*>(opaque));return 0;
 }
 static void Release(void* p){delete static_cast<std::shared_ptr<void>*>(p);}
};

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
 T488::PresentSlots presents;
 std::unique_ptr<HudStaging> startup_hud;
 std::exception_ptr startup_error;
 uint64_t startup_ns{};
 bool startup_final=false;
 bool faulted=false;
 bool cache_boundary=false;
 std::jthread cache_writer;
 T2004::Queue<AmdGpu::Liverpool> pending;
 std::unique_ptr<ApiFifo> work;
 void wait_pending(){pending.Wait(*gpu);}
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
 ~Context(){if(work)work->Close();if(cache_writer.joinable()){cache_writer.request_stop();cache_writer.join();}gpu.reset();startup_hud.reset();for(auto& h:hud_slots)h.reset();for(auto& o:output_slots)o.reset();swapchain.reset();rasterizer.reset();scheduler.reset();instance.reset();}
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
  if(lock.try_lock())return;
  const auto t=T8::Profile::Now();api_fail.fetch_add(1,std::memory_order_relaxed);
  {T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)&mutex,LIFT_FLIP_API_MUTEX};
  lock.lock();}api_wait.fetch_add(T8::Profile::Now()-t,std::memory_order_relaxed);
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
     std::unique_lock execution(ptr->work->execution_mutex,std::try_to_lock);
     if(!lock || !execution || stop.stop_requested() || context.get()!=ptr || ptr->faulted || !ptr->cache_boundary || !ptr->pending.empty()){T521::Skip(T521::Reason::Busy);continue;}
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
     std::unique_lock execution(ptr->work->execution_mutex,std::try_to_lock);
     if(!lock || !execution || stop.stop_requested() || context.get()!=ptr || ptr->faulted || !ptr->cache_boundary || !ptr->pending.empty()){T521::Skip(T521::Reason::Busy);continue;}
     ptr->cache_boundary=false;
     const auto rc=device.getPipelineCacheData(handle,&size,blob.data());
     if(rc!=vk::Result::eSuccess || size<32 || size>blob.size()){T521::Skip(T521::Reason::BlobError);continue;}
     generation=T521::pipelines.load(std::memory_order_relaxed);
    }
    blob.resize(size);
    auto cancelled=[](void* token){return static_cast<std::stop_token*>(token)->stop_requested();};
    if(T8::Cache::Write(dst,blob.data(),blob.size(),cancelled,&stop)){
     cadence.Saved(generation);T521::bytes.store(blob.size(),std::memory_order_relaxed);
     T521::save_ns.fetch_add(T8::Profile::Now()-begin,std::memory_order_relaxed);
     T521::saves.fetch_add(1,std::memory_order_relaxed);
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
  try {require(context && context->work,"backend absent");context->work->Run(std::forward<F>(function));return 0;}catch(const std::exception& error){std::snprintf(message,sizeof(message),"%s",error.what());}
 }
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
 auto batch=invalidations.Take(close);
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
static void output_buffer(Context& c,u32 index,const char* diagnostic,bool display){
 require(index<c.buffers.size() && c.buffers[index].has_value(),"unregistered present index");
 const auto& r=*c.buffers[index];
 const size_t slot=c.presents.Slot();
 // Wait on the submission that last used this slot before changing any resource.
 {T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)&c.presents,LIFT_FLIP_PRESENT_SLOT};
 c.presents.Acquire([&](u64 tick){run_on_gpu(c,[&]{c.scheduler->Wait(tick);});});}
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
 auto& swapchain=*c.swapchain;
 {T2624::Scope probe{LIFT_FLIP_ACQUIRE_BEGIN,LIFT_FLIP_ACQUIRE_END,(uintptr_t)&swapchain};
 require(swapchain.AcquireNextImage(),"swapchain acquisition failed");}
 run_on_gpu(c,[&]{
  auto& scheduler=*c.scheduler;scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();
  const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
  vk::ImageMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eNone,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferWrite,.oldLayout=vk::ImageLayout::eUndefined,.newLayout=vk::ImageLayout::eTransferDstOptimal,.image=swapchain.Image(),.subresourceRange=range};
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
  const auto dst=swapchain.GetExtent();
  vk::ImageBlit blit{};blit.srcSubresource={vk::ImageAspectFlagBits::eColor,0,0,1};blit.dstSubresource=blit.srcSubresource;blit.srcOffsets[1]=vk::Offset3D{int(out.width),int(out.height),1};blit.dstOffsets[1]=vk::Offset3D{int(dst.width),int(dst.height),1};
  Blackbox116::Command(cmd).blitImage(vk::Image(out.image),vk::ImageLayout::eTransferSrcOptimal,swapchain.Image(),vk::ImageLayout::eTransferDstOptimal,blit,vk::Filter::eLinear);
  auto& hud=c.hud_slots[slot];
  if(!hud)hud=std::make_unique<HudStaging>(*c.instance);
  hud->record(cmd,swapchain.Image(),dst,swapchain.GetSurfaceFormat().format);
  barrier.srcStageMask=vk::PipelineStageFlagBits2::eTransfer;barrier.srcAccessMask=vk::AccessFlagBits2::eTransferWrite;barrier.dstStageMask=vk::PipelineStageFlagBits2::eNone;barrier.dstAccessMask={};barrier.oldLayout=vk::ImageLayout::eTransferDstOptimal;barrier.newLayout=vk::ImageLayout::ePresentSrcKHR;
  Blackbox116::Command(cmd).pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=1,.pImageMemoryBarriers=&barrier});
  Vulkan::SubmitInfo submit{};submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);submit.AddSignal(swapchain.GetPresentReadySemaphore(),0);const u64 submit_tick=scheduler.CurrentTick();scheduler.Flush(submit);c.presents.Submitted(submit_tick);
  if(t488_present_requires_finish(swapchain.GetImageCount(),T8::Diag::Get(T8_DIAG_EOP)==T8_EOP_FINISH)){ T8::Profile::FinishScope site{T8::Profile::FinishSite::Present}; scheduler.Finish(); c.presents.Drained(); }
 });
 {T2624::Scope probe{LIFT_FLIP_PRESENT_BEGIN,LIFT_FLIP_PRESENT_END,(uintptr_t)&swapchain};
 std::scoped_lock lock{Vulkan::Scheduler::submit_mutex};require(swapchain.Present(),"swapchain presentation failed");}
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
  T2538::producer_seen.store(false,std::memory_order_release);
  auto next=std::make_unique<Context>();next->window.width=width;next->window.height=height;next->window.nwindow=static_cast<NWindow*>(native_window);
#else
  T2538::producer_seen.store(false,std::memory_order_release);
  auto next=std::make_unique<Context>(*static_cast<Frontend::WindowSDL*>(native_window));
#endif
  T1285::Freeze("sdmc:/switch/me1-imported-snapshot.cfg");
  char path116[1024];
  if(lift_session_path(path116,sizeof(path116),"candidate116-blackbox.bin")) Blackbox116::Start(path116);
  char path1354[1024];if(lift_session_path(path1354,sizeof(path1354),"candidate1354-va.log")) VA1354::Start(path1354);
  VA1354::FreezeGuard("sdmc:/switch/me1-sparse-guard.cfg");
  Candidate115::Freeze("sdmc:/switch/me1-115-a.cfg", "sdmc:/switch/me1-115-b.cfg");
  Candidate115::Evidence("115 copy frozen enabled=%u default=OFF robustness2=exact104\n",unsigned(T1285::enabled));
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
  next->work=std::make_unique<ApiFifo>();
  context=std::move(next);
  try{start_cache_writer(*context);}catch(const std::exception& error){log_error("vkpc_worker",error.what());}
#ifdef __SWITCH__
  invalidations.Open(Core::MemoryManager::ManagedMinimum,guest_size);
#else
  invalidations.Open(0,UINT64_MAX);
#endif
  T8::Profile::snapshots.Reset();
  T2567::api={};T2567::cp={};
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
 ApiLock lock(api_mutex);
 try{
  require(context && context->work,"backend absent");
  context->work->Check();
  auto batch=CapturedSubmit::Capture(dcbs,nd,ccbs,nc,capture,release,opaque);
  const auto bytes=batch.bytes;const bool live_indirect=batch.live_indirect;auto* c=context.get();
  [[maybe_unused]] const auto trace_context=lift_flip_probe_submission_context();
  c->work->Post([c,batch=std::move(batch) LIFT_FLIP_CAPTURE(trace_context)]() mutable {
   LIFT_FLIP_BIND(trace_bind,trace_context);
   T2624::Scope submit_work{LIFT_FLIP_SUBMIT_WORK_BEGIN,LIFT_FLIP_SUBMIT_WORK_END,(uintptr_t)c,batch.bytes};
   try{
    require(!c->faulted,"backend faulted");
#ifndef T8B_SUBMIT_TEST
    apply_invalidations(*c);
#endif
    c->cache_boundary=false;
    lift_flip_probe_pair(LIFT_FLIP_PENDING_STATE,(uintptr_t)c->gpu.get(),c->pending.LastTicket(),c->pending.Size());
    c->pending.Enqueue(*c->gpu,c->faulted,batch.d.data(),batch.d.size(),batch.c.data(),batch.c.size(),
                       CapturedSubmit::Share,CapturedSubmit::Release,&batch.owner,range);
#ifdef T413_REPLAY_TEST
    if(std::getenv("T413_REPLAY_DRAIN")){c->wait_pending();c->rasterizer->Finish();}
#endif
   }catch(const std::exception& error){
    c->faulted=true;T8::Profile::snapshots.Error("submit_gfx",error.what());throw;
   }
  },bytes);
  T2567::Submitted(live_indirect);
  if(live_indirect){T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)c->work.get(),LIFT_FLIP_API_COMPLETION};c->work->Run([c]{c->wait_pending();});}
  return 0;
 }catch(const std::exception& error){T8::Profile::snapshots.Error("submit_gfx",error.what());return -EIO;}

}
extern "C" int lift_vc_submit_gfx(const LiftVcSpan* dcbs,uint32_t nd,const LiftVcSpan* ccbs,uint32_t nc){
 return lift_vc_submit_gfx_capture(dcbs,nd,ccbs,nc,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr);
}
#ifndef T8B_SUBMIT_TEST
extern "C" int lift_vc_present_flip(uint32_t index,uint64_t flip_arg,const LiftVcFlip* flip,LiftVcFlipDone done){
 std::shared_ptr<T2595::FlipCompletion> completion;
 try{completion=std::make_shared<T2595::FlipCompletion>(flip,done);}
 catch(const std::bad_alloc&){if(done){const LiftVcFlip rejected=flip?*flip:LiftVcFlip{};done(&rejected,0,0,0);}return -ENOMEM;}
 ApiLock lock(api_mutex);
 try{
  require(context && context->work,"backend absent");context->work->Check();
  require((flip && flip->index==-1) || (index<context->buffers.size() && context->buffers[index].has_value()),"unregistered present index");
  require(!done || (flip && uint32_t(flip->index)==index && uint64_t(flip->arg)==flip_arg),"flip descriptor mismatch");
 auto* ptr=context.get();
 const auto submit_counts=T2567::Presented();const auto submit_ns=T8::Profile::Now();
 [[maybe_unused]] const auto trace_context=lift_flip_probe_current();
 ptr->work->Post([ptr,index,flip_arg,submit_counts,submit_ns,completion LIFT_FLIP_CAPTURE(trace_context)]{LIFT_FLIP_BIND(trace_bind,trace_context);T2624::Scope job_probe{LIFT_FLIP_JOB_BEGIN,LIFT_FLIP_JOB_END,(uintptr_t)ptr};try{auto& c=*ptr;require(!c.faulted,"backend faulted");apply_invalidations(c);
  const bool blank=completion->done && completion->flip.index==-1;
  require(blank || (index<c.buffers.size() && c.buffers[index].has_value()),"unregistered present index");
  // Read after preceding FIFO Enqueue calls assigned their tickets. This waits
  // only on vc-api; CP/priority GPU callbacks remain free to make progress.
  completion->ticket=c.pending.LastTicket();
  lift_flip_probe_pair(LIFT_FLIP_PENDING_STATE,(uintptr_t)c.gpu.get(),completion->ticket,c.pending.Size());
  const auto wait_begin=T8::Profile::Now();
  {T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)c.gpu.get(),LIFT_FLIP_CP_PENDING};c.wait_pending();}
  {T2624::Scope probe{LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,(uintptr_t)c.gpu.get(),LIFT_FLIP_CP_IDLE};c.gpu->WaitGpuIdle();}
  if(!blank)output_buffer(c,index,"present",true);
  completion->wait_ns=T8::Profile::Now()-wait_begin;
  VideoCore::DirtyScanner::Counters dc{};
  run_on_gpu(c,[&]{auto& scanner=c.rasterizer->GetDirtyScanner();dc=scanner.TakeFlipCounters();scanner.AdvanceFrame();
   if(completion->done)T2600::cp.Frame(completion->flip,completion->ticket,completion->wait_ns,
    [](const char* p,size_t n){return lift_t633_enqueue && lift_t633_enqueue(p,n);});
   PublishHudPass();
   T633::Flush();
   T2567::cp.Publish(submit_ns,submit_counts,[](const char* p,size_t n){return lift_t633_enqueue && lift_t633_enqueue(p,n);});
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
  T8::Profile::snapshots.Publish(LiftVcProfile{1,f,cp_frame_ns,
   T8::Profile::scan.exchange(0),T8::Profile::upload.exchange(0),wait_gpu_idle_ns.exchange(0)+finish_ns.exchange(0)+wait_idle_ns.exchange(0),
   T8::Profile::finish.exchange(0),api_fail.exchange(0),api_wait.exchange(0),
   dc.bytes_hashed,dc.invalidations,dc.gen_skips,dc.t8_scan_unmapped,dc.t8_never_gpu_modified,dc.t8_upload_unscanned});
   c.cache_boundary=true;
   completion->Complete(true);
 }catch(const std::exception& error){ptr->faulted=true;T8::Profile::snapshots.Error("present",error.what());throw;}
 });
 return 0;
 }catch(const std::exception& error){T8::Profile::snapshots.Error("present",error.what());return -EIO;}

}
extern "C" int lift_vc_present(uint32_t index,uint64_t flip_arg){
 return lift_vc_present_flip(index,flip_arg,nullptr,nullptr);
}
extern "C" void lift_vc_note_fast_invalidation(void){ ++T400::fast; }
extern "C" void lift_vc_invalidate_memory(uint64_t address,size_t size){
 // External guest/HLE producer only: renderer CP callbacks do not call this ABI.
 // Full queue is backpressure. NEVER acquire api_mutex while holding queue.mutex.
 const auto result=invalidations.Push(address,size);
 if(result.state!=T8::InvalidationQueue::State::Full)return;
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
extern "C" int lift_vc_profile_snapshot(LiftVcProfile* out){
 return out && T8::Profile::snapshots.Read(*out);
}

extern "C" void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink sink,void* ctx){T8::Profile::snapshots.SetFatalSink(sink,ctx);}
extern "C" int lift_vc_shutdown_snapshot(LiftVcShutdownStatus* out){return out&&T8::Profile::snapshots.ReadShutdown(*out);}
extern "C" void lift_vc_shutdown(){
 LiftVcShutdownStatus shutdown{};
 {ApiLock lock(api_mutex);
 if(context){
  if(context->cache_writer.joinable()){context->cache_writer.request_stop();context->cache_writer.join();}
  if(context->work)context->work->Close(); // Finish FIFO before CP drain or owner teardown.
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
  if(shutdown.drain_completed) {context.reset();T8::Cache::Report();}
 }
 if(!shutdown.resources_abandoned) clear_arena();
 } // release API before persistence/fatal exit
 if(shutdown.resources_abandoned){
  try{T8::Profile::snapshots.PersistFatal(shutdown);}catch(...){/* persistence failure cannot cancel fatal exit */}
  std::abort(); // process exit, no C++ teardown; OS reclaims abandoned resources
 }
 Common::Log::Flush();std::fflush(nullptr);
#ifdef __SWITCH__
 if(FILE* log=std::fopen("sdmc:/me1/t8-upstream.log","a")){if(::fsync(fileno(log))!=0)std::fprintf(stderr,"T8B_ERROR shutdown log fsync failed\n");std::fclose(log);}
#endif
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
}

extern "C" void t497_cp_counters(uint64_t* dst, size_t count) {
 if (!dst || count < 6) return;
 std::atomic<uint64_t>* const counters[] = {&T8::Profile::cp_pm4_ns, &T8::Profile::cp_t351_flush_ns,
  &T8::Profile::cp_upload_ns, &T8::Profile::cp_detile_ns, &T8::Profile::cp_stencil_ns, &T8::Profile::cp_submit_ns};
 for (size_t i=0; i<6; ++i) dst[i]=counters[i]->load(std::memory_order_relaxed);
}
