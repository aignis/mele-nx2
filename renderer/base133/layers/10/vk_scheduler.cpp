#include "terminal_gpu.h"
#include "blackbox116.h"
#include "journal115.h"
#include "t8_diag_switches.h"
#include "t63_submit_gate.h"
#include "t272_stage_diag.h"
#ifdef __SWITCH__
extern "C" void t33_submit(uint64_t,unsigned);
extern "C" void t33_fatal(const char*,int32_t);
#endif
#include "t8_frame_profile.h"
#include "t8_cp_scope_prof.h"
#include "t487_gpu_passes.h"
#include <unordered_map>
#ifdef T8_OCCLUSION_QUERY
#include "t8_occlusion_query.h"
#endif
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
#include <functional>
namespace Vulkan {
static std::function<void()> s_end_rendering_callback;
static std::function<void(u64)> s_submit_callback;
} // namespace Vulkan
#endif
#ifdef __SWITCH__
// SPDX-FileCopyrightText: Copyright 2025 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include "common/assert.h"
#include "common/debug.h"
#include "common/thread.h"

#include "video_core/renderer_vulkan/vk_instance.h"
#include "t514_device_fault.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "t577_progress.h"
#if ME1_HOST_IMPORT_BUFFERS
#include "t351_host_import.h"
#endif
#include "t249_oom_retry.h"
#include "t32_drain.h"

namespace T487 {
namespace {
constexpr unsigned MaxPasses=4096;
struct Capture {
 VkQueryPool pool{}; VkDevice device{}; Vulkan::Scheduler* owner{}; uint32_t bits{}; double period{};
 std::vector<Pass> passes; int render=-1, compute=-1, transfer=-1; unsigned dropped{};
};
Capture capture;
int Begin(Vulkan::Scheduler& s,bool compute,uint64_t hash,int lds) {
 auto& c=capture;
 if(c.passes.size()>=MaxPasses){++c.dropped;return -1;}
 auto index=static_cast<uint32_t>(c.passes.size());
 c.passes.push_back({index,compute,hash,0,lds,0,compute ? Category::Compute : Category::Draw});
 VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdWriteTimestamp(static_cast<VkCommandBuffer>(s.CommandBuffer()),VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,c.pool,index*2);
 return static_cast<int>(index);
}
void End(Vulkan::Scheduler& s,int index) {
 if(index<0)return;
 VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdWriteTimestamp(static_cast<VkCommandBuffer>(s.CommandBuffer()),VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,capture.pool,index*2+1);
}
}
void BeginRender(Vulkan::Scheduler& s){if(Active())capture.render=Begin(s,false,0,0);}
void EndRender(Vulkan::Scheduler& s){if(Active()){End(s,capture.render);capture.render=-1;}}
void Draw(uint64_t hash){
 if(!Active() || capture.render<0)return;
 auto& p=capture.passes[capture.render];
 if(!p.draws)p.hash=hash; else if(p.hash!=hash)p.hash=0;
 ++p.draws;
}
void BeginCompute(Vulkan::Scheduler& s,uint64_t hash,int lds){if(Active())capture.compute=Begin(s,true,hash,lds);}
void EndCompute(Vulkan::Scheduler& s){if(Active()){End(s,capture.compute);capture.compute=-1;}}
void BeginCategory(Vulkan::Scheduler& s,Category category){
 if(!Active() || capture.transfer>=0 || (category!=Category::UploadDetile && category!=Category::Stencil && category!=Category::StencilFlush && category!=Category::StencilDetile && category!=Category::StencilCopy))return;
 capture.transfer=Begin(s,false,0,0);
 if(capture.transfer>=0)capture.passes[capture.transfer].category=category;
}
void EndCategory(Vulkan::Scheduler& s){if(Active()){End(s,capture.transfer);capture.transfer=-1;}}
void Cancel(Vulkan::Scheduler& s) {
 if(!capture.owner) {state.store(0,std::memory_order_release);return;}
 if(capture.owner!=&s)return;
 s.Finish();
 VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyQueryPool(capture.device,capture.pool,nullptr);
 capture=Capture{};state.store(0,std::memory_order_release);
}
void FrameBoundary(Vulkan::Scheduler& s,const Vulkan::Instance& instance) {
 auto status=state.load(std::memory_order_acquire);
 if(status==3) {
  s.Finish(); // submits and waits for every recorded timestamp before reading/destroying
  std::vector<uint64_t> values(capture.passes.size()*2);
  VkResult rc=VK_SUCCESS;
  if(!values.empty()) rc=VULKAN_HPP_DEFAULT_DISPATCHER.vkGetQueryPoolResults(capture.device,capture.pool,0,values.size(),values.size()*sizeof(uint64_t),values.data(),sizeof(uint64_t),VK_QUERY_RESULT_64_BIT);
  if(rc==VK_SUCCESS) {
   const uint64_t mask=capture.bits>=64?~uint64_t{0}:(uint64_t{1}<<capture.bits)-1;
   for(size_t i=0;i<capture.passes.size();++i)capture.passes[i].gpu_us=double((values[2*i+1]-values[2*i])&mask)*capture.period/1000.;
  }
  std::string target; {std::lock_guard lock(request_mutex);target=path;}
  if(FILE* f=std::fopen(target.c_str(),"wx")) {
   if(rc==VK_SUCCESS) Write(f,capture.passes,capture.dropped);
   else std::fprintf(f,"timestamp_error=%d\n",int(rc));
   if(std::fclose(f)) std::fprintf(stderr,"T487 report close failed\n");
  } else std::fprintf(stderr,"T487 report open failed: %s\n",target.c_str());
  VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyQueryPool(capture.device,capture.pool,nullptr);
  capture=Capture{}; state.store(0,std::memory_order_release); return;
 }
 if(status!=2)return;
 auto& c=capture;
 c.owner=&s;
 auto physical=instance.GetPhysicalDevice();
 c.bits=physical.getQueueFamilyProperties().at(instance.GetGraphicsQueueFamilyIndex()).timestampValidBits;
 c.period=physical.getProperties().limits.timestampPeriod;
 c.device=static_cast<VkDevice>(instance.GetDevice());
 VkQueryPoolCreateInfo ci{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};ci.queryType=VK_QUERY_TYPE_TIMESTAMP;ci.queryCount=MaxPasses*2;
 if(!c.bits || c.period<=0 || VULKAN_HPP_DEFAULT_DISPATCHER.vkCreateQueryPool(c.device,&ci,nullptr,&c.pool)!=VK_SUCCESS) {
  std::string target;{std::lock_guard lock(request_mutex);target=path;}
  if(FILE* f=std::fopen(target.c_str(),"wx")){std::fprintf(f,"timestamp_unavailable\n");std::fclose(f);}
  c=Capture{};state.store(0,std::memory_order_release);return;
 }
 s.EndRendering();
 VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdResetQueryPool(static_cast<VkCommandBuffer>(s.CommandBuffer()),c.pool,0,MaxPasses*2);
 state.store(3,std::memory_order_release);
}
} // namespace T487

#include "render116.h"
namespace Vulkan {

std::mutex Scheduler::submit_mutex;
namespace {
struct TimestampRing {
    static constexpr unsigned Slots = 256;
    VkQueryPool pool{};
    VkDevice device{};
    uint32_t bits{};
    double period{};
    std::array<uint64_t, Slots> ticks{};
    int active = -1;
    T577::Window* progress{};
    uint64_t progress_queue{};
    uint64_t progress_last{},render_hash{};unsigned render_draws{};
};
std::mutex timestamp_mutex;
std::unordered_map<const Scheduler*, TimestampRing> timestamp_rings;
void InitTimestamps(const Scheduler* scheduler, const Instance& instance) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings[scheduler];
    auto physical = instance.GetPhysicalDevice();
    auto families = physical.getQueueFamilyProperties();
    ring.bits = families.at(instance.GetGraphicsQueueFamilyIndex()).timestampValidBits;
    ring.period = physical.getProperties().limits.timestampPeriod;
    ring.device = static_cast<VkDevice>(instance.GetDevice());
    ring.progress_queue=reinterpret_cast<uint64_t>(static_cast<VkQueue>(instance.GetGraphicsQueue()));
#ifndef __SWITCH__
    std::fprintf(stderr,"T469 timestamps valid_bits=%u period_ns=%g\n",ring.bits,ring.period);
#endif
    if (!ring.bits || ring.period <= 0) return;
    VkQueryPoolCreateInfo ci{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};
    ci.queryType = VK_QUERY_TYPE_TIMESTAMP;
    ci.queryCount = TimestampRing::Slots * 2;
    if (VULKAN_HPP_DEFAULT_DISPATCHER.vkCreateQueryPool(ring.device, &ci, nullptr, &ring.pool) != VK_SUCCESS)
        ring.pool = VK_NULL_HANDLE;
}
void CollectTimestamps(Scheduler* scheduler) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    if (!ring.pool) return;
    for (unsigned i = 0; i < ring.Slots; ++i) {
        if (!ring.ticks[i] || !scheduler->GetMasterSemaphore()->IsFree(ring.ticks[i])) continue;
        uint64_t values[2]{};
        // No WAIT or PARTIAL: unavailable queries retain their slot until a later poll.
        auto result = VULKAN_HPP_DEFAULT_DISPATCHER.vkGetQueryPoolResults(ring.device, ring.pool, i * 2, 2,
            sizeof(values), values, sizeof(uint64_t), VK_QUERY_RESULT_64_BIT);
        TerminalGPU::Error("gpu.timestamp_query",int(result));
        if (result != VK_SUCCESS) continue;
        const uint64_t mask = ring.bits >= 64 ? ~uint64_t{0} : (uint64_t{1} << ring.bits) - 1;
        T8::Profile::gpu_ns.fetch_add(static_cast<uint64_t>(((values[1] - values[0]) & mask) * ring.period), std::memory_order_relaxed);
        ++T8::Profile::gpu_ts_submits;
        ring.ticks[i] = 0;
    }
}
void BeginTimestamp(Scheduler* scheduler) {
    CollectTimestamps(scheduler);
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    ring.active = -1;
    if(ring.progress && !T577::fatal.load(std::memory_order_acquire)) {
        ring.progress->Poll(VULKAN_HPP_DEFAULT_DISPATCHER.vkGetEventStatus);
    }
    if (!ring.pool) return;
    for (unsigned i = 0; i < ring.Slots; ++i) {
        if (ring.ticks[i]) continue;
        ring.active = i;
        auto cmd = static_cast<VkCommandBuffer>(scheduler->CommandBuffer());
        VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdResetQueryPool(cmd, ring.pool, i * 2, 2);
        VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, ring.pool, i * 2);
        break;
    }
}
void EndTimestamp(Scheduler* scheduler, uint64_t tick) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    if (ring.active < 0) return;
    VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdWriteTimestamp(static_cast<VkCommandBuffer>(scheduler->CommandBuffer()),
        VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, ring.pool, ring.active * 2 + 1);
    ring.ticks[ring.active] = tick;
    ring.active = -1;
}
void ProgressMark(Scheduler* scheduler,uint64_t gfx,uint64_t cs) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring=timestamp_rings.at(scheduler);
    if constexpr(T577_ENABLE) {
        unsigned expected=1;
        if(!T577::fatal.load(std::memory_order_acquire) && T577::state.compare_exchange_strong(expected,2,std::memory_order_acq_rel)) {
            ring.progress=T577::Allocate();
            if(ring.progress) ring.progress->Init(ring.device,ring.progress_queue,VULKAN_HPP_DEFAULT_DISPATCHER.vkCreateEvent);
            else T577::state.store(4,std::memory_order_release);
        }
    }
    auto* w=ring.progress;
    if(w && !T577::fatal.load(std::memory_order_acquire))
        w->Mark(static_cast<VkCommandBuffer>(scheduler->CommandBuffer()),scheduler->CurrentTick(),gfx,cs,VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdSetEvent);
}
void DestroyTimestamps(Scheduler* scheduler) {
    // Query pool lifetime includes every submitted command referencing it.
    uint64_t last = 0;
    {
        std::lock_guard lock(timestamp_mutex);
        for (auto tick : timestamp_rings.at(scheduler).ticks) last = std::max(last, tick);
        last=std::max(last,timestamp_rings.at(scheduler).progress_last);
    }
    if (last) scheduler->GetMasterSemaphore()->Wait(last);
    CollectTimestamps(scheduler);
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    if (ring.pool) VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyQueryPool(ring.device, ring.pool, nullptr);
    if(ring.progress) ring.progress->Destroy(VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyEvent);
    timestamp_rings.erase(scheduler);
}
} // namespace

void T577Mark(Scheduler& s,uint64_t gfx,uint64_t cs){if constexpr(T577_ENABLE)ProgressMark(&s,gfx,cs);}
void T577Draw(Scheduler& s,uint64_t hash){
    if constexpr(T577_ENABLE) {std::lock_guard lock(timestamp_mutex);auto& r=timestamp_rings.at(&s);
    if(!r.render_draws)r.render_hash=hash;else if(r.render_hash!=hash)r.render_hash=0;++r.render_draws;}
}
void T577RenderEnd(Scheduler& s){
    if constexpr(T577_ENABLE) {uint64_t hash;unsigned count;
    {std::lock_guard lock(timestamp_mutex);auto& r=timestamp_rings.at(&s);hash=r.render_hash;count=r.render_draws;r.render_draws=0;r.render_hash=0;}
    if(count)ProgressMark(&s,hash,0);}
}

Scheduler::Scheduler(const Instance& instance)
    : instance{instance}, master_semaphore{instance}, command_pool{instance, &master_semaphore} {
#if TRACY_GPU_ENABLED
    profiler_scope = reinterpret_cast<tracy::VkCtxScope*>(std::malloc(sizeof(tracy::VkCtxScope)));
#endif
    InitTimestamps(this, instance);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::Init(this, instance);
#endif
    AllocateWorkerCommandBuffers();
    priority_pending_ops_thread =
        std::jthread(std::bind_front(&Scheduler::PriorityPendingOpsThread, this));
}

Scheduler::~Scheduler() {
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    s_end_rendering_callback = {};
    s_submit_callback = {};
#endif
    priority_pending_ops_thread.request_stop();
    priority_pending_ops_cv.notify_all();
    priority_pending_ops_thread.join();
    T487::Cancel(*this);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::Destroy(this);
#endif
    DestroyTimestamps(this);
#if TRACY_GPU_ENABLED
    std::free(profiler_scope);
#endif
}

void Scheduler::BeginRendering(const RenderState& new_state) {
    T8_CP_PROF_SCOPE(Scheduler_BeginRendering);
    if (is_rendering && render_state == new_state) {
        return;
    }
    EndRendering();
    is_rendering = true;
    render_state = new_state;
    ++render_pass_gen;

    std::array<vk::RenderingAttachmentInfo, 8> color_attachments;
    for (u32 i = 0; i < render_state.num_color_attachments; ++i) {
        const auto& cb = render_state.color_attachments[i];
        color_attachments[i] = vk::RenderingAttachmentInfo{
            .imageView = cb.image_view,
            .imageLayout = cb.image_layout,
            .loadOp = cb.is_clear ? vk::AttachmentLoadOp::eClear : vk::AttachmentLoadOp::eLoad,
            .storeOp = vk::AttachmentStoreOp::eStore,
            .clearValue = vk::ClearValue{.color = vk::ClearColorValue{.uint32 = cb.clear_value}},
        };
    }

    const auto& db = render_state.depth_stencil_attachment;
    const vk::RenderingAttachmentInfo depth_attachment = {
        .imageView = db.image_view,
        .imageLayout = db.image_layout,
        .loadOp = db.depth_clear ? vk::AttachmentLoadOp::eClear : vk::AttachmentLoadOp::eLoad,
        .storeOp = vk::AttachmentStoreOp::eStore,
        .clearValue =
            vk::ClearValue{.depthStencil = vk::ClearDepthStencilValue{.depth = std::bit_cast<float>(
                                                                          db.clear_value[0])}},
    };
    const vk::RenderingAttachmentInfo stencil_attachment = {
        .imageView = db.image_view,
        .imageLayout = db.image_layout,
        .loadOp = db.stencil_clear ? vk::AttachmentLoadOp::eClear : vk::AttachmentLoadOp::eLoad,
        .storeOp = vk::AttachmentStoreOp::eStore,
        .clearValue = vk::ClearValue{.depthStencil =
                                         vk::ClearDepthStencilValue{.stencil = db.clear_value[1]}},
    };

    const vk::RenderingInfo rendering_info = {
        .renderArea =
            {
                .offset = {0, 0},
                .extent = {render_state.width, render_state.height},
            },
        .layerCount = render_state.num_layers,
        .colorAttachmentCount = render_state.num_color_attachments,
        .pColorAttachments = color_attachments.data(),
        .pDepthAttachment = db.has_depth ? &depth_attachment : nullptr,
        .pStencilAttachment = db.has_stencil ? &stencil_attachment : nullptr,
    };

    if (T487::Active()) T487::BeginRender(*this);
    Blackbox116::Rendering(rendering_info);
    current_cmdbuf.beginRendering(rendering_info);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(*this);
#endif
}

void Scheduler::EndRendering() {
    T8_CP_PROF_SCOPE(Scheduler_EndRendering);
    if (!is_rendering) {
        return;
    }
    is_rendering = false;
    ++render_pass_gen;
    last_graphics_pipeline = VK_NULL_HANDLE;
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::EnsureClosed(*this);
#endif
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_end_rendering_callback) {
        s_end_rendering_callback();
    }
#endif
    current_cmdbuf.endRendering();
    T577RenderEnd(*this);
    if (T487::Active()) T487::EndRender(*this);
}

void Scheduler::Flush(SubmitInfo& info) {
    T8_CP_PROF_SCOPE(Scheduler_Flush);
    // When flushing, we only send data to the driver; no waiting is necessary.
    SubmitExecution(info);
}

void Scheduler::Flush() {
    SubmitInfo info{};
    Flush(info);
}

void Scheduler::Finish() {
    T8_CP_PROF_SCOPE(Scheduler_Finish);
    T8::Profile::CountFinish();
    T8::Profile::Scope frame_finish{T8::Profile::finish};
    T3985::CauseScope cause_finish{T3985::Causes::Instance().finish};
    // When finishing, we need to wait for the submission to have executed on the device.
    const u64 presubmit_tick = CurrentTick();
    SubmitInfo info{};
    SubmitExecution(info);
    Wait(presubmit_tick);
}

void Scheduler::Wait(u64 tick) {
    if (tick >= master_semaphore.CurrentTick()) {
        // Make sure we are not waiting for the current tick without signalling
        SubmitInfo info{};
        Flush(info);
    }
    master_semaphore.Wait(tick);
    CollectTimestamps(this);
}

void Scheduler::PopPendingOperations() {
    std::unique_lock lk(pending_ops_mutex);
    T249::OnPop();
    T249::CallbackScope callback_scope;
    { T272::Caller refresh_caller{"Scheduler::PopPendingOperations"}; master_semaphore.Refresh(); }
    while (!pending_ops.empty() && master_semaphore.IsFree(pending_ops.front().gpu_tick)) {
        pending_ops.front().callback();
        pending_ops.pop();
    }
}

void Scheduler::PopPendingOperationsCached() {
    T8_CP_PROF_SCOPE(Scheduler_PopPendingOperationsCached);
    std::unique_lock lk(pending_ops_mutex);
    T249::OnPop();
    T249::CallbackScope callback_scope;
    while (!pending_ops.empty() && master_semaphore.IsFree(pending_ops.front().gpu_tick)) {
        pending_ops.front().callback();
        pending_ops.pop();
    }
}

void Scheduler::AllocateWorkerCommandBuffers() {
    T8_CP_PROF_SCOPE(Scheduler_AllocateWorkerCommandBuffers);
    const vk::CommandBufferBeginInfo begin_info = {
        .flags = vk::CommandBufferUsageFlagBits::eOneTimeSubmit,
    };

    current_cmdbuf = command_pool.Commit();
    Check(current_cmdbuf.begin(begin_info));
    BeginTimestamp(this);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnNewCommandBuffer(*this);
#endif

    // Invalidate dynamic state so it gets applied to the new command buffer.
    dynamic_state.Invalidate();
    last_graphics_pipeline = VK_NULL_HANDLE;

#if TRACY_GPU_ENABLED
    auto* profiler_ctx = instance.GetProfilerContext();
    if (profiler_ctx) {
        static const auto scope_loc =
            GPU_SCOPE_LOCATION("Guest Frame", MarkersPalette::GpuMarkerColor);
        new (profiler_scope) tracy::VkCtxScope{profiler_ctx, &scope_loc, current_cmdbuf, true};
    }
#endif
}

void Scheduler::SubmitExecution(SubmitInfo& info) {
    T8_CP_PROF_SCOPE(Scheduler_SubmitExecution);
    T8::CpProf::RecordSubmit();
    ++T8::Profile::submits;
    std::scoped_lock lk{submit_mutex};
    T249::SubmitScope submit_scope;
    const u64 signal_value = master_semaphore.NextTick();

#if TRACY_GPU_ENABLED
    auto* profiler_ctx = instance.GetProfilerContext();
    if (profiler_ctx) {
        profiler_scope->~VkCtxScope();
        TracyVkCollect(profiler_ctx, current_cmdbuf);
    }
#endif

    EndRendering();
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::EnsureClosed(*this);
#endif
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_end_rendering_callback) {
        s_end_rendering_callback();
    }
#endif
    EndTimestamp(this, signal_value);
    T514::Checkpoint(current_cmdbuf);
    Check(current_cmdbuf.end());

    const vk::Semaphore timeline = master_semaphore.Handle();
    info.AddSignal(timeline, signal_value);

    static constexpr std::array<vk::PipelineStageFlags, 2> wait_stage_masks = {
        vk::PipelineStageFlagBits::eAllCommands,
        vk::PipelineStageFlagBits::eColorAttachmentOutput,
    };

    const vk::TimelineSemaphoreSubmitInfo timeline_si = {
        .waitSemaphoreValueCount = info.num_wait_semas,
        .pWaitSemaphoreValues = info.wait_ticks.data(),
        .signalSemaphoreValueCount = info.num_signal_semas,
        .pSignalSemaphoreValues = info.signal_ticks.data(),
    };

    const vk::SubmitInfo submit_info = {
        .pNext = &timeline_si,
        .waitSemaphoreCount = info.num_wait_semas,
        .pWaitSemaphores = info.wait_semas.data(),
        .pWaitDstStageMask = wait_stage_masks.data(),
        .commandBufferCount = 1U,
        .pCommandBuffers = &current_cmdbuf,
        .signalSemaphoreCount = info.num_signal_semas,
        .pSignalSemaphores = info.signal_semas.data(),
    };


    t33_submit(signal_value,T32::in_drain);
#if ME1_HOST_IMPORT_BUFFERS
    std::vector<T351::Range> flushed_ranges;
    ASSERT_MSG(T351::FlushPending(flushed_ranges),"host arena batch flush failed");
#endif
    vk::Result submit_result;
    { T8::Profile::CpScope timer{T8::Profile::cp_submit_ns}; T8_CP_PROF_SCOPE(Scheduler_VulkanQueueSubmit); submit_result = instance.GetGraphicsQueue().submit(submit_info, info.fence); }
#if ME1_HOST_IMPORT_BUFFERS
    TerminalGPU::Error("gpu.submit",int(submit_result));
    if (submit_result == vk::Result::eSuccess) T351::Submitted();
    else T351::SubmitFailed(flushed_ranges);
#endif
    if(T577_ENABLE && submit_result==vk::Result::eSuccess) {
        std::lock_guard lock(timestamp_mutex);
        if(auto* w=timestamp_rings.at(this).progress) {w->submitted=w->used;timestamp_rings.at(this).progress_last=signal_value;}
    }
    if (submit_result == vk::Result::eErrorDeviceLost) {Blackbox116::Dump("DeviceLost/submit", [&] { Journal115::Fatal(); T514::DeviceLost(instance.GetDevice(), instance.GetGraphicsQueue(), "submit"); });}
    if (submit_result == vk::Result::eErrorDeviceLost) t33_fatal("vkQueueSubmit",static_cast<int32_t>(submit_result));
    ASSERT_MSG(submit_result == vk::Result::eSuccess, "Submit failed {}",int(submit_result));

    // Finish semantics on the submitted tick, without recursively submitting an empty batch.
    // Candidate67: option slot 4 is an explicit GLOBAL submit wait, unrelated to file lifetime.
    // Keep the existing ABI/option index and T63 counters. Every submitted tick is eligible.
    static_assert(T537_BINK_FINISH_DEFAULT == 0, "Global submit wait must boot Off");
    T63::Submitted(signal_value,true);
    if (T8::Diag::Get(T8_DIAG_BINK_FINISH)) {
        T63::WaitScope gate_scope{signal_value};
        T8::Profile::CountFinish();
        T8::Profile::Scope timer{T8::Profile::finish};
        master_semaphore.Wait(signal_value);
        ++T63::returned;
    }
    { T272::Caller refresh_caller{"Scheduler::SubmitExecution"}; master_semaphore.Refresh(); }
    AllocateWorkerCommandBuffers();

    // The submission boundary refreshed the tick above.
    PopPendingOperationsCached();
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_submit_callback) {
        s_submit_callback(signal_value);
    }
#endif
}

void Scheduler::PriorityPendingOpsThread(std::stop_token stoken) {
    Common::SetCurrentThreadName("shadPS4:GpuSchedPriorityPendingOpsRunner");

    while (!stoken.stop_requested()) {
        PendingOp op;
        {
            std::unique_lock lk(priority_pending_ops_mutex);
            priority_pending_ops_cv.wait(lk, stoken,
                                         [this] { return !priority_pending_ops.empty(); });
            if (stoken.stop_requested()) {
                break;
            }

            op = std::move(priority_pending_ops.front());
            priority_pending_ops.pop();
        }

        // Bounded waits let shutdown cancel an unsubmitted/retained EOS tick.
        // Timeout is never completion, and an error must never publish a label.
        vk::Result wait_result=vk::Result::eTimeout;
        while(!stoken.stop_requested() && wait_result==vk::Result::eTimeout)
            wait_result=master_semaphore.Wait(op.gpu_tick,5'000'000);
        ASSERT_MSG(stoken.stop_requested() || wait_result==vk::Result::eSuccess,
                   "Priority completion wait failed {}",int(wait_result));
        if (stoken.stop_requested()) {
            break;
        }

        T249::CallbackScope callback_scope;
        op.callback();
    }
}

void DynamicState::Commit(const Instance& instance, const vk::CommandBuffer& cmdbuf) {
    if (dirty_state.viewports) {
        dirty_state.viewports = false;
        cmdbuf.setViewportWithCount(viewports);
    }
    if (dirty_state.scissors) {
        dirty_state.scissors = false;
        cmdbuf.setScissorWithCount(scissors);
    }
    if (dirty_state.depth_test_enabled) {
        dirty_state.depth_test_enabled = false;
        cmdbuf.setDepthTestEnable(depth_test_enabled);
    }
    if (dirty_state.depth_write_enabled) {
        dirty_state.depth_write_enabled = false;
        // Note that this must be set in a command buffer even if depth test is disabled.
        cmdbuf.setDepthWriteEnable(depth_write_enabled);
    }
    if (depth_test_enabled && dirty_state.depth_compare_op) {
        dirty_state.depth_compare_op = false;
        cmdbuf.setDepthCompareOp(depth_compare_op);
    }
    if (dirty_state.depth_bounds_test_enabled) {
        dirty_state.depth_bounds_test_enabled = false;
        if (instance.IsDepthBoundsSupported()) {
            cmdbuf.setDepthBoundsTestEnable(depth_bounds_test_enabled);
        }
    }
    if (depth_bounds_test_enabled && dirty_state.depth_bounds) {
        dirty_state.depth_bounds = false;
        if (instance.IsDepthBoundsSupported()) {
            cmdbuf.setDepthBounds(depth_bounds_min, depth_bounds_max);
        }
    }
    if (dirty_state.depth_bias_enabled) {
        dirty_state.depth_bias_enabled = false;
        cmdbuf.setDepthBiasEnable(depth_bias_enabled);
    }
    if (depth_bias_enabled && dirty_state.depth_bias) {
        dirty_state.depth_bias = false;
        cmdbuf.setDepthBias(depth_bias_constant, depth_bias_clamp, depth_bias_slope);
    }
    if (dirty_state.stencil_test_enabled) {
        dirty_state.stencil_test_enabled = false;
        cmdbuf.setStencilTestEnable(stencil_test_enabled);
    }
    if (stencil_test_enabled) {
        if (dirty_state.stencil_front_ops && dirty_state.stencil_back_ops &&
            stencil_front_ops == stencil_back_ops) {
            dirty_state.stencil_front_ops = false;
            dirty_state.stencil_back_ops = false;
            cmdbuf.setStencilOp(vk::StencilFaceFlagBits::eFrontAndBack, stencil_front_ops.fail_op,
                                stencil_front_ops.pass_op, stencil_front_ops.depth_fail_op,
                                stencil_front_ops.compare_op);
        } else {
            if (dirty_state.stencil_front_ops) {
                dirty_state.stencil_front_ops = false;
                cmdbuf.setStencilOp(vk::StencilFaceFlagBits::eFront, stencil_front_ops.fail_op,
                                    stencil_front_ops.pass_op, stencil_front_ops.depth_fail_op,
                                    stencil_front_ops.compare_op);
            }
            if (dirty_state.stencil_back_ops) {
                dirty_state.stencil_back_ops = false;
                cmdbuf.setStencilOp(vk::StencilFaceFlagBits::eBack, stencil_back_ops.fail_op,
                                    stencil_back_ops.pass_op, stencil_back_ops.depth_fail_op,
                                    stencil_back_ops.compare_op);
            }
        }
        if (dirty_state.stencil_front_reference && dirty_state.stencil_back_reference &&
            stencil_front_reference == stencil_back_reference) {
            dirty_state.stencil_front_reference = false;
            dirty_state.stencil_back_reference = false;
            cmdbuf.setStencilReference(vk::StencilFaceFlagBits::eFrontAndBack,
                                       stencil_front_reference);
        } else {
            if (dirty_state.stencil_front_reference) {
                dirty_state.stencil_front_reference = false;
                cmdbuf.setStencilReference(vk::StencilFaceFlagBits::eFront,
                                           stencil_front_reference);
            }
            if (dirty_state.stencil_back_reference) {
                dirty_state.stencil_back_reference = false;
                cmdbuf.setStencilReference(vk::StencilFaceFlagBits::eBack, stencil_back_reference);
            }
        }
        if (dirty_state.stencil_front_write_mask && dirty_state.stencil_back_write_mask &&
            stencil_front_write_mask == stencil_back_write_mask) {
            dirty_state.stencil_front_write_mask = false;
            dirty_state.stencil_back_write_mask = false;
            cmdbuf.setStencilWriteMask(vk::StencilFaceFlagBits::eFrontAndBack,
                                       stencil_front_write_mask);
        } else {
            if (dirty_state.stencil_front_write_mask) {
                dirty_state.stencil_front_write_mask = false;
                cmdbuf.setStencilWriteMask(vk::StencilFaceFlagBits::eFront,
                                           stencil_front_write_mask);
            }
            if (dirty_state.stencil_back_write_mask) {
                dirty_state.stencil_back_write_mask = false;
                cmdbuf.setStencilWriteMask(vk::StencilFaceFlagBits::eBack, stencil_back_write_mask);
            }
        }
        if (dirty_state.stencil_front_compare_mask && dirty_state.stencil_back_compare_mask &&
            stencil_front_compare_mask == stencil_back_compare_mask) {
            dirty_state.stencil_front_compare_mask = false;
            dirty_state.stencil_back_compare_mask = false;
            cmdbuf.setStencilCompareMask(vk::StencilFaceFlagBits::eFrontAndBack,
                                         stencil_front_compare_mask);
        } else {
            if (dirty_state.stencil_front_compare_mask) {
                dirty_state.stencil_front_compare_mask = false;
                cmdbuf.setStencilCompareMask(vk::StencilFaceFlagBits::eFront,
                                             stencil_front_compare_mask);
            }
            if (dirty_state.stencil_back_compare_mask) {
                dirty_state.stencil_back_compare_mask = false;
                cmdbuf.setStencilCompareMask(vk::StencilFaceFlagBits::eBack,
                                             stencil_back_compare_mask);
            }
        }
    }
    if (dirty_state.primitive_restart_enable) {
        dirty_state.primitive_restart_enable = false;
        cmdbuf.setPrimitiveRestartEnable(primitive_restart_enable);
    }
    if (dirty_state.rasterizer_discard_enable) {
        dirty_state.rasterizer_discard_enable = false;
        cmdbuf.setRasterizerDiscardEnable(rasterizer_discard_enable);
    }
    if (dirty_state.cull_mode) {
        dirty_state.cull_mode = false;
        cmdbuf.setCullMode(cull_mode);
    }
    if (dirty_state.front_face) {
        dirty_state.front_face = false;
        cmdbuf.setFrontFace(front_face);
    }
    if (dirty_state.blend_constants) {
        dirty_state.blend_constants = false;
        cmdbuf.setBlendConstants(blend_constants.data());
    }
    if (dirty_state.color_write_masks) {
        dirty_state.color_write_masks = false;
        if (instance.IsDynamicColorWriteMaskSupported()) {
            cmdbuf.setColorWriteMaskEXT(0, color_write_masks);
        }
    }
    if (dirty_state.line_width) {
        dirty_state.line_width = false;
        cmdbuf.setLineWidth(line_width);
    }
    if (dirty_state.feedback_loop_enabled && instance.IsAttachmentFeedbackLoopLayoutSupported()) {
        dirty_state.feedback_loop_enabled = false;
        cmdbuf.setAttachmentFeedbackLoopEnableEXT(feedback_loop_enabled
                                                      ? vk::ImageAspectFlagBits::eColor
                                                      : vk::ImageAspectFlagBits::eNone);
    }
}

#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
void Scheduler::SetEndRenderingCallback(std::function<void()> callback) {
    s_end_rendering_callback = std::move(callback);
}

void Scheduler::SetSubmitCallback(std::function<void(u64)> callback) {
    s_submit_callback = std::move(callback);
}
#endif

} // namespace Vulkan

#else
// GPU pass capture is currently Switch-only; host retains CPU subphase timing.
namespace T487 { void BeginCategory(Vulkan::Scheduler&, Category) {} void EndCategory(Vulkan::Scheduler&) {} }
// SPDX-FileCopyrightText: Copyright 2025 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include "common/assert.h"
#include "common/debug.h"
#include "common/thread.h"
#include "imgui/renderer/texture_manager.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "t514_device_fault.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#if ME1_HOST_IMPORT_BUFFERS
#include "t351_host_import.h"
#endif

#include "render116.h"
namespace Vulkan {

std::mutex Scheduler::submit_mutex;
namespace {
struct TimestampRing {
    static constexpr unsigned Slots = 256;
    VkQueryPool pool{};
    VkDevice device{};
    uint32_t bits{};
    double period{};
    std::array<uint64_t, Slots> ticks{};
    int active = -1;
};
std::mutex timestamp_mutex;
std::unordered_map<const Scheduler*, TimestampRing> timestamp_rings;
void InitTimestamps(const Scheduler* scheduler, const Instance& instance) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings[scheduler];
    auto physical = instance.GetPhysicalDevice();
    auto families = physical.getQueueFamilyProperties();
    ring.bits = families.at(instance.GetGraphicsQueueFamilyIndex()).timestampValidBits;
    ring.period = physical.getProperties().limits.timestampPeriod;
    ring.device = static_cast<VkDevice>(instance.GetDevice());
#ifndef __SWITCH__
    std::fprintf(stderr,"T469 timestamps valid_bits=%u period_ns=%g\n",ring.bits,ring.period);
#endif
    if (!ring.bits || ring.period <= 0) return;
    VkQueryPoolCreateInfo ci{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};
    ci.queryType = VK_QUERY_TYPE_TIMESTAMP;
    ci.queryCount = TimestampRing::Slots * 2;
    if (VULKAN_HPP_DEFAULT_DISPATCHER.vkCreateQueryPool(ring.device, &ci, nullptr, &ring.pool) != VK_SUCCESS)
        ring.pool = VK_NULL_HANDLE;
}
void CollectTimestamps(Scheduler* scheduler) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    if (!ring.pool) return;
    for (unsigned i = 0; i < ring.Slots; ++i) {
        if (!ring.ticks[i] || !scheduler->GetMasterSemaphore()->IsFree(ring.ticks[i])) continue;
        uint64_t values[2]{};
        // No WAIT or PARTIAL: unavailable queries retain their slot until a later poll.
        auto result = VULKAN_HPP_DEFAULT_DISPATCHER.vkGetQueryPoolResults(ring.device, ring.pool, i * 2, 2,
            sizeof(values), values, sizeof(uint64_t), VK_QUERY_RESULT_64_BIT);
        if (result != VK_SUCCESS) continue;
        const uint64_t mask = ring.bits >= 64 ? ~uint64_t{0} : (uint64_t{1} << ring.bits) - 1;
        T8::Profile::gpu_ns.fetch_add(static_cast<uint64_t>(((values[1] - values[0]) & mask) * ring.period), std::memory_order_relaxed);
        ++T8::Profile::gpu_ts_submits;
        ring.ticks[i] = 0;
    }
}
void BeginTimestamp(Scheduler* scheduler) {
    CollectTimestamps(scheduler);
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    ring.active = -1;
    if (!ring.pool) return;
    for (unsigned i = 0; i < ring.Slots; ++i) {
        if (ring.ticks[i]) continue;
        ring.active = i;
        auto cmd = static_cast<VkCommandBuffer>(scheduler->CommandBuffer());
        VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdResetQueryPool(cmd, ring.pool, i * 2, 2);
        VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, ring.pool, i * 2);
        break;
    }
}
void EndTimestamp(Scheduler* scheduler, uint64_t tick) {
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    if (ring.active < 0) return;
    VULKAN_HPP_DEFAULT_DISPATCHER.vkCmdWriteTimestamp(static_cast<VkCommandBuffer>(scheduler->CommandBuffer()),
        VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, ring.pool, ring.active * 2 + 1);
    ring.ticks[ring.active] = tick;
    ring.active = -1;
}
void DestroyTimestamps(Scheduler* scheduler) {
    // Query pool lifetime includes every submitted command referencing it.
    uint64_t last = 0;
    {
        std::lock_guard lock(timestamp_mutex);
        for (auto tick : timestamp_rings.at(scheduler).ticks) last = std::max(last, tick);
    }
    if (last) scheduler->GetMasterSemaphore()->Wait(last);
    CollectTimestamps(scheduler);
    std::lock_guard lock(timestamp_mutex);
    auto& ring = timestamp_rings.at(scheduler);
    if (ring.pool) VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyQueryPool(ring.device, ring.pool, nullptr);
    timestamp_rings.erase(scheduler);
}
} // namespace

Scheduler::Scheduler(const Instance& instance)
    : instance{instance}, master_semaphore{instance}, command_pool{instance, &master_semaphore} {
#if TRACY_GPU_ENABLED
    profiler_scope = reinterpret_cast<tracy::VkCtxScope*>(std::malloc(sizeof(tracy::VkCtxScope)));
#endif
    InitTimestamps(this, instance);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::Init(this, instance);
#endif
    AllocateWorkerCommandBuffers();
    priority_pending_ops_thread =
        std::jthread(std::bind_front(&Scheduler::PriorityPendingOpsThread, this));
}

Scheduler::~Scheduler() {
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    s_end_rendering_callback = {};
    s_submit_callback = {};
#endif
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::Destroy(this);
#endif
    DestroyTimestamps(this);
#if TRACY_GPU_ENABLED
    std::free(profiler_scope);
#endif
}

void Scheduler::BeginRendering(const RenderState& new_state) {
    T8_CP_PROF_SCOPE(Scheduler_BeginRendering);
    if (is_rendering && render_state == new_state) {
        return;
    }
    EndRendering();
    is_rendering = true;
    render_state = new_state;
    ++render_pass_gen;

    std::array<vk::RenderingAttachmentInfo, 8> color_attachments;
    for (u32 i = 0; i < render_state.num_color_attachments; ++i) {
        const auto& cb = render_state.color_attachments[i];
        color_attachments[i] = vk::RenderingAttachmentInfo{
            .imageView = cb.image_view,
            .imageLayout = cb.image_layout,
            .loadOp = cb.is_clear ? vk::AttachmentLoadOp::eClear : vk::AttachmentLoadOp::eLoad,
            .storeOp = vk::AttachmentStoreOp::eStore,
            .clearValue = vk::ClearValue{.color = vk::ClearColorValue{.uint32 = cb.clear_value}},
        };
    }

    const auto& db = render_state.depth_stencil_attachment;
    const vk::RenderingAttachmentInfo depth_attachment = {
        .imageView = db.image_view,
        .imageLayout = db.image_layout,
        .loadOp = db.depth_clear ? vk::AttachmentLoadOp::eClear : vk::AttachmentLoadOp::eLoad,
        .storeOp = vk::AttachmentStoreOp::eStore,
        .clearValue =
            vk::ClearValue{.depthStencil = vk::ClearDepthStencilValue{.depth = std::bit_cast<float>(
                                                                          db.clear_value[0])}},
    };
    const vk::RenderingAttachmentInfo stencil_attachment = {
        .imageView = db.image_view,
        .imageLayout = db.image_layout,
        .loadOp = db.stencil_clear ? vk::AttachmentLoadOp::eClear : vk::AttachmentLoadOp::eLoad,
        .storeOp = vk::AttachmentStoreOp::eStore,
        .clearValue = vk::ClearValue{.depthStencil =
                                         vk::ClearDepthStencilValue{.stencil = db.clear_value[1]}},
    };

    const vk::RenderingInfo rendering_info = {
        .renderArea =
            {
                .offset = {0, 0},
                .extent = {render_state.width, render_state.height},
            },
        .layerCount = render_state.num_layers,
        .colorAttachmentCount = render_state.num_color_attachments,
        .pColorAttachments = color_attachments.data(),
        .pDepthAttachment = db.has_depth ? &depth_attachment : nullptr,
        .pStencilAttachment = db.has_stencil ? &stencil_attachment : nullptr,
    };

    Blackbox116::Rendering(rendering_info);
    current_cmdbuf.beginRendering(rendering_info);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(*this);
#endif
}

void Scheduler::EndRendering() {
    T8_CP_PROF_SCOPE(Scheduler_EndRendering);
    if (!is_rendering) {
        return;
    }
    is_rendering = false;
    ++render_pass_gen;
    last_graphics_pipeline = VK_NULL_HANDLE;
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::EnsureClosed(*this);
#endif
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_end_rendering_callback) {
        s_end_rendering_callback();
    }
#endif
    current_cmdbuf.endRendering();
}

void Scheduler::Flush(SubmitInfo& info) {
    T8_CP_PROF_SCOPE(Scheduler_Flush);
    // When flushing, we only send data to the driver; no waiting is necessary.
    SubmitExecution(info);
}

void Scheduler::Flush() {
    SubmitInfo info{};
    Flush(info);
}

void Scheduler::Finish() {
    T8_CP_PROF_SCOPE(Scheduler_Finish);
    T8::Profile::CountFinish();
    T8::Profile::Scope frame_finish{T8::Profile::finish};
    T3985::CauseScope cause_finish{T3985::Causes::Instance().finish};
    // When finishing, we need to wait for the submission to have executed on the device.
    const u64 presubmit_tick = CurrentTick();
    SubmitInfo info{};
    SubmitExecution(info);
    Wait(presubmit_tick);
}

void Scheduler::Wait(u64 tick) {
    if (tick >= master_semaphore.CurrentTick()) {
        // Make sure we are not waiting for the current tick without signalling
        SubmitInfo info{};
        Flush(info);
    }
    master_semaphore.Wait(tick);
    CollectTimestamps(this);
}

void Scheduler::PopPendingOperations() {
    master_semaphore.Refresh();
    PopPendingOperationsCached();
}

void Scheduler::PopPendingOperationsCached() {
    T8_CP_PROF_SCOPE(Scheduler_PopPendingOperationsCached);
    std::unique_lock lk(pending_ops_mutex);
    while (!pending_ops.empty() && master_semaphore.IsFree(pending_ops.front().gpu_tick)) {
        pending_ops.front().callback();
        pending_ops.pop();
    }
}

void Scheduler::AllocateWorkerCommandBuffers() {
    T8_CP_PROF_SCOPE(Scheduler_AllocateWorkerCommandBuffers);
    const vk::CommandBufferBeginInfo begin_info = {
        .flags = vk::CommandBufferUsageFlagBits::eOneTimeSubmit,
    };

    current_cmdbuf = command_pool.Commit();
    Check(current_cmdbuf.begin(begin_info));
    BeginTimestamp(this);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnNewCommandBuffer(*this);
#endif

    // Invalidate dynamic state so it gets applied to the new command buffer.
    dynamic_state.Invalidate();
    last_graphics_pipeline = VK_NULL_HANDLE;

#if TRACY_GPU_ENABLED
    auto* profiler_ctx = instance.GetProfilerContext();
    if (profiler_ctx) {
        static const auto scope_loc =
            GPU_SCOPE_LOCATION("Guest Frame", MarkersPalette::GpuMarkerColor);
        new (profiler_scope) tracy::VkCtxScope{profiler_ctx, &scope_loc, current_cmdbuf, true};
    }
#endif
}

void Scheduler::SubmitExecution(SubmitInfo& info) {
    T8_CP_PROF_SCOPE(Scheduler_SubmitExecution);
    T8::CpProf::RecordSubmit();
    ++T8::Profile::submits;
    std::scoped_lock lk{submit_mutex};
    const u64 signal_value = master_semaphore.NextTick();

#if TRACY_GPU_ENABLED
    auto* profiler_ctx = instance.GetProfilerContext();
    if (profiler_ctx) {
        profiler_scope->~VkCtxScope();
        TracyVkCollect(profiler_ctx, current_cmdbuf);
    }
#endif

    EndRendering();
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::EnsureClosed(*this);
#endif
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_end_rendering_callback) {
        s_end_rendering_callback();
    }
#endif
    EndTimestamp(this, signal_value);
    T514::Checkpoint(current_cmdbuf);
    Check(current_cmdbuf.end());

    const vk::Semaphore timeline = master_semaphore.Handle();
    info.AddSignal(timeline, signal_value);

    static constexpr std::array<vk::PipelineStageFlags, 2> wait_stage_masks = {
        vk::PipelineStageFlagBits::eAllCommands,
        vk::PipelineStageFlagBits::eColorAttachmentOutput,
    };

    const vk::TimelineSemaphoreSubmitInfo timeline_si = {
        .waitSemaphoreValueCount = info.num_wait_semas,
        .pWaitSemaphoreValues = info.wait_ticks.data(),
        .signalSemaphoreValueCount = info.num_signal_semas,
        .pSignalSemaphoreValues = info.signal_ticks.data(),
    };

    const vk::SubmitInfo submit_info = {
        .pNext = &timeline_si,
        .waitSemaphoreCount = info.num_wait_semas,
        .pWaitSemaphores = info.wait_semas.data(),
        .pWaitDstStageMask = wait_stage_masks.data(),
        .commandBufferCount = 1U,
        .pCommandBuffers = &current_cmdbuf,
        .signalSemaphoreCount = info.num_signal_semas,
        .pSignalSemaphores = info.signal_semas.data(),
    };

    ImGui::Core::TextureManager::Submit();
#if ME1_HOST_IMPORT_BUFFERS
    std::vector<T351::Range> flushed_ranges;
    ASSERT_MSG(T351::FlushPending(flushed_ranges),"host arena batch flush failed");
#endif
    auto submit_result = instance.GetGraphicsQueue().submit(submit_info, info.fence);
#if ME1_HOST_IMPORT_BUFFERS
    if (submit_result == vk::Result::eSuccess) T351::Submitted();
    else T351::SubmitFailed(flushed_ranges);
#endif
#ifndef __SWITCH__
    if (submit_result == vk::Result::eErrorDeviceLost) {Blackbox116::Dump("DeviceLost/submit", [&] { Journal115::Fatal(); T514::DeviceLost(instance.GetDevice(), instance.GetGraphicsQueue(), "submit"); });}
#endif
    ASSERT_MSG(submit_result == vk::Result::eSuccess, "Submit failed {}",int(submit_result));

    master_semaphore.Refresh();
    AllocateWorkerCommandBuffers();

    // Apply pending operations
    PopPendingOperations();
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_submit_callback) {
        s_submit_callback(signal_value);
    }
#endif
}

void Scheduler::PriorityPendingOpsThread(std::stop_token stoken) {
    Common::SetCurrentThreadName("shadPS4:GpuSchedPriorityPendingOpsRunner");

    while (!stoken.stop_requested()) {
        PendingOp op;
        {
            std::unique_lock lk(priority_pending_ops_mutex);
            priority_pending_ops_cv.wait(lk, stoken,
                                         [this] { return !priority_pending_ops.empty(); });
            if (stoken.stop_requested()) {
                break;
            }

            op = std::move(priority_pending_ops.front());
            priority_pending_ops.pop();
        }

        // Bounded waits let shutdown cancel an unsubmitted/retained EOS tick.
        // Timeout is never completion, and an error must never publish a label.
        vk::Result wait_result=vk::Result::eTimeout;
        while(!stoken.stop_requested() && wait_result==vk::Result::eTimeout)
            wait_result=master_semaphore.Wait(op.gpu_tick,5'000'000);
        ASSERT_MSG(stoken.stop_requested() || wait_result==vk::Result::eSuccess,
                   "Priority completion wait failed {}",int(wait_result));
        if (stoken.stop_requested()) {
            break;
        }

        op.callback();
    }
}

void DynamicState::Commit(const Instance& instance, const vk::CommandBuffer& cmdbuf) {
    if (dirty_state.viewports) {
        dirty_state.viewports = false;
        cmdbuf.setViewportWithCount(viewports);
    }
    if (dirty_state.scissors) {
        dirty_state.scissors = false;
        cmdbuf.setScissorWithCount(scissors);
    }
    if (dirty_state.depth_test_enabled) {
        dirty_state.depth_test_enabled = false;
        cmdbuf.setDepthTestEnable(depth_test_enabled);
    }
    if (dirty_state.depth_write_enabled) {
        dirty_state.depth_write_enabled = false;
        // Note that this must be set in a command buffer even if depth test is disabled.
        cmdbuf.setDepthWriteEnable(depth_write_enabled);
    }
    if (depth_test_enabled && dirty_state.depth_compare_op) {
        dirty_state.depth_compare_op = false;
        cmdbuf.setDepthCompareOp(depth_compare_op);
    }
    if (dirty_state.depth_bounds_test_enabled) {
        dirty_state.depth_bounds_test_enabled = false;
        if (instance.IsDepthBoundsSupported()) {
            cmdbuf.setDepthBoundsTestEnable(depth_bounds_test_enabled);
        }
    }
    if (depth_bounds_test_enabled && dirty_state.depth_bounds) {
        dirty_state.depth_bounds = false;
        if (instance.IsDepthBoundsSupported()) {
            cmdbuf.setDepthBounds(depth_bounds_min, depth_bounds_max);
        }
    }
    if (dirty_state.depth_bias_enabled) {
        dirty_state.depth_bias_enabled = false;
        cmdbuf.setDepthBiasEnable(depth_bias_enabled);
    }
    if (depth_bias_enabled && dirty_state.depth_bias) {
        dirty_state.depth_bias = false;
        cmdbuf.setDepthBias(depth_bias_constant, depth_bias_clamp, depth_bias_slope);
    }
    if (dirty_state.stencil_test_enabled) {
        dirty_state.stencil_test_enabled = false;
        cmdbuf.setStencilTestEnable(stencil_test_enabled);
    }
    if (stencil_test_enabled) {
        if (dirty_state.stencil_front_ops && dirty_state.stencil_back_ops &&
            stencil_front_ops == stencil_back_ops) {
            dirty_state.stencil_front_ops = false;
            dirty_state.stencil_back_ops = false;
            cmdbuf.setStencilOp(vk::StencilFaceFlagBits::eFrontAndBack, stencil_front_ops.fail_op,
                                stencil_front_ops.pass_op, stencil_front_ops.depth_fail_op,
                                stencil_front_ops.compare_op);
        } else {
            if (dirty_state.stencil_front_ops) {
                dirty_state.stencil_front_ops = false;
                cmdbuf.setStencilOp(vk::StencilFaceFlagBits::eFront, stencil_front_ops.fail_op,
                                    stencil_front_ops.pass_op, stencil_front_ops.depth_fail_op,
                                    stencil_front_ops.compare_op);
            }
            if (dirty_state.stencil_back_ops) {
                dirty_state.stencil_back_ops = false;
                cmdbuf.setStencilOp(vk::StencilFaceFlagBits::eBack, stencil_back_ops.fail_op,
                                    stencil_back_ops.pass_op, stencil_back_ops.depth_fail_op,
                                    stencil_back_ops.compare_op);
            }
        }
        if (dirty_state.stencil_front_reference && dirty_state.stencil_back_reference &&
            stencil_front_reference == stencil_back_reference) {
            dirty_state.stencil_front_reference = false;
            dirty_state.stencil_back_reference = false;
            cmdbuf.setStencilReference(vk::StencilFaceFlagBits::eFrontAndBack,
                                       stencil_front_reference);
        } else {
            if (dirty_state.stencil_front_reference) {
                dirty_state.stencil_front_reference = false;
                cmdbuf.setStencilReference(vk::StencilFaceFlagBits::eFront,
                                           stencil_front_reference);
            }
            if (dirty_state.stencil_back_reference) {
                dirty_state.stencil_back_reference = false;
                cmdbuf.setStencilReference(vk::StencilFaceFlagBits::eBack, stencil_back_reference);
            }
        }
        if (dirty_state.stencil_front_write_mask && dirty_state.stencil_back_write_mask &&
            stencil_front_write_mask == stencil_back_write_mask) {
            dirty_state.stencil_front_write_mask = false;
            dirty_state.stencil_back_write_mask = false;
            cmdbuf.setStencilWriteMask(vk::StencilFaceFlagBits::eFrontAndBack,
                                       stencil_front_write_mask);
        } else {
            if (dirty_state.stencil_front_write_mask) {
                dirty_state.stencil_front_write_mask = false;
                cmdbuf.setStencilWriteMask(vk::StencilFaceFlagBits::eFront,
                                           stencil_front_write_mask);
            }
            if (dirty_state.stencil_back_write_mask) {
                dirty_state.stencil_back_write_mask = false;
                cmdbuf.setStencilWriteMask(vk::StencilFaceFlagBits::eBack, stencil_back_write_mask);
            }
        }
        if (dirty_state.stencil_front_compare_mask && dirty_state.stencil_back_compare_mask &&
            stencil_front_compare_mask == stencil_back_compare_mask) {
            dirty_state.stencil_front_compare_mask = false;
            dirty_state.stencil_back_compare_mask = false;
            cmdbuf.setStencilCompareMask(vk::StencilFaceFlagBits::eFrontAndBack,
                                         stencil_front_compare_mask);
        } else {
            if (dirty_state.stencil_front_compare_mask) {
                dirty_state.stencil_front_compare_mask = false;
                cmdbuf.setStencilCompareMask(vk::StencilFaceFlagBits::eFront,
                                             stencil_front_compare_mask);
            }
            if (dirty_state.stencil_back_compare_mask) {
                dirty_state.stencil_back_compare_mask = false;
                cmdbuf.setStencilCompareMask(vk::StencilFaceFlagBits::eBack,
                                             stencil_back_compare_mask);
            }
        }
    }
    if (dirty_state.primitive_restart_enable) {
        dirty_state.primitive_restart_enable = false;
        cmdbuf.setPrimitiveRestartEnable(primitive_restart_enable);
    }
    if (dirty_state.rasterizer_discard_enable) {
        dirty_state.rasterizer_discard_enable = false;
        cmdbuf.setRasterizerDiscardEnable(rasterizer_discard_enable);
    }
    if (dirty_state.cull_mode) {
        dirty_state.cull_mode = false;
        cmdbuf.setCullMode(cull_mode);
    }
    if (dirty_state.front_face) {
        dirty_state.front_face = false;
        cmdbuf.setFrontFace(front_face);
    }
    if (dirty_state.blend_constants) {
        dirty_state.blend_constants = false;
        cmdbuf.setBlendConstants(blend_constants.data());
    }
    if (dirty_state.color_write_masks) {
        dirty_state.color_write_masks = false;
        if (instance.IsDynamicColorWriteMaskSupported()) {
            cmdbuf.setColorWriteMaskEXT(0, color_write_masks);
        }
    }
    if (dirty_state.line_width) {
        dirty_state.line_width = false;
        cmdbuf.setLineWidth(line_width);
    }
    if (dirty_state.feedback_loop_enabled && instance.IsAttachmentFeedbackLoopLayoutSupported()) {
        dirty_state.feedback_loop_enabled = false;
        cmdbuf.setAttachmentFeedbackLoopEnableEXT(feedback_loop_enabled
                                                      ? vk::ImageAspectFlagBits::eColor
                                                      : vk::ImageAspectFlagBits::eNone);
    }
}

#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
void Scheduler::SetEndRenderingCallback(std::function<void()> callback) {
    s_end_rendering_callback = std::move(callback);
}

void Scheduler::SetSubmitCallback(std::function<void(u64)> callback) {
    s_submit_callback = std::move(callback);
}
#endif

} // namespace Vulkan

#endif
