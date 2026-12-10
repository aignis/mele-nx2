// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>

#ifdef __SWITCH__
#ifndef u128
#define u128 nx_u128
#include <switch/arm/counter.h>
#undef u128
#else
#include <switch/arm/counter.h>
#endif
#else
#include <chrono>
#endif

namespace T8::CpProf {

enum ScopeId : uint16_t {
    ID_Liverpool_ProcessCommands = 0,
    ID_Liverpool_ProcessGfxStep,
    ID_Liverpool_ProcessComputeStep,
    ID_Liverpool_ProcessCeStep,
    ID_Rasterizer_Draw,
    ID_Rasterizer_DrawIndirect,
    ID_Rasterizer_DispatchDirect,
    ID_Rasterizer_DispatchIndirect,
    ID_Rasterizer_FilterDraw,
    ID_Rasterizer_PrepareRenderState,
    ID_Rasterizer_EliminateFastClear,
    ID_Rasterizer_Resolve,
    ID_Rasterizer_DepthStencilCopy,
    ID_Rasterizer_BindResources,
    ID_Rasterizer_BindBuffers,
    ID_Rasterizer_BindTextures,
    ID_Rasterizer_BeginRendering,
    ID_Rasterizer_OnSubmit,
    ID_Rasterizer_Flush,
    ID_BufferCache_BindVertexBuffers,
    ID_BufferCache_BindIndexBuffer,
    ID_BufferCache_ObtainBuffer,
    ID_BufferCache_ObtainBufferForImage,
    ID_BufferCache_SynchronizeBuffer,
    ID_BufferCache_SynchronizeBuffersInRange,
    ID_BufferCache_DownloadBufferMemory,
    ID_BufferCache_InvalidateMemory,
    ID_BufferCache_ReadMemory,
    ID_BufferCache_RunGarbageCollector,
    ID_TextureCache_FindImage,
    ID_TextureCache_FindTexture,
    ID_TextureCache_FindRenderTarget,
    ID_TextureCache_FindDepthTarget,
    ID_TextureCache_RefreshImage,
    ID_TextureCache_InvalidateMemory,
    ID_TextureCache_RunGarbageCollector,
    ID_PipelineCache_GetGraphicsPipeline,
    ID_PipelineCache_GetComputePipeline,
    ID_PipelineCache_RefreshGraphicsKey,
    ID_PipelineCache_RefreshGraphicsStages,
    ID_PipelineCache_RefreshComputeKey,
    ID_Scheduler_BeginRendering,
    ID_Scheduler_EndRendering,
    ID_Scheduler_Flush,
    ID_Scheduler_Finish,
    ID_Scheduler_SubmitExecution,
    ID_Scheduler_VulkanQueueSubmit,
    ID_Scheduler_PopPendingOperationsCached,
    ID_Scheduler_AllocateWorkerCommandBuffers,
    ID_MasterSemaphore_Refresh,
    ID_MasterSemaphore_Wait,
    kNumScopes
};

inline constexpr const char* kScopeNames[] = {
    "Liverpool::ProcessCommands",
    "Liverpool::ProcessGfxStep",
    "Liverpool::ProcessComputeStep",
    "Liverpool::ProcessCeStep",
    "Rasterizer::Draw",
    "Rasterizer::DrawIndirect",
    "Rasterizer::DispatchDirect",
    "Rasterizer::DispatchIndirect",
    "Rasterizer::FilterDraw",
    "Rasterizer::PrepareRenderState",
    "Rasterizer::EliminateFastClear",
    "Rasterizer::Resolve",
    "Rasterizer::DepthStencilCopy",
    "Rasterizer::BindResources",
    "Rasterizer::BindBuffers",
    "Rasterizer::BindTextures",
    "Rasterizer::BeginRendering",
    "Rasterizer::OnSubmit",
    "Rasterizer::Flush",
    "BufferCache::BindVertexBuffers",
    "BufferCache::BindIndexBuffer",
    "BufferCache::ObtainBuffer",
    "BufferCache::ObtainBufferForImage",
    "BufferCache::SynchronizeBuffer",
    "BufferCache::SynchronizeBuffersInRange",
    "BufferCache::DownloadBufferMemory",
    "BufferCache::InvalidateMemory",
    "BufferCache::ReadMemory",
    "BufferCache::RunGarbageCollector",
    "TextureCache::FindImage",
    "TextureCache::FindTexture",
    "TextureCache::FindRenderTarget",
    "TextureCache::FindDepthTarget",
    "TextureCache::RefreshImage",
    "TextureCache::InvalidateMemory",
    "TextureCache::RunGarbageCollector",
    "PipelineCache::GetGraphicsPipeline",
    "PipelineCache::GetComputePipeline",
    "PipelineCache::RefreshGraphicsKey",
    "PipelineCache::RefreshGraphicsStages",
    "PipelineCache::RefreshComputeKey",
    "Scheduler::BeginRendering",
    "Scheduler::EndRendering",
    "Scheduler::Flush",
    "Scheduler::Finish",
    "Scheduler::SubmitExecution",
    "Scheduler::VulkanQueueSubmit",
    "Scheduler::PopPendingOperationsCached",
    "Scheduler::AllocateWorkerCommandBuffers",
    "MasterSemaphore::Refresh",
    "MasterSemaphore::Wait",
};

static_assert(sizeof(kScopeNames) / sizeof(kScopeNames[0]) == kNumScopes,
              "kScopeNames mismatch");

inline constexpr uint32_t kMaxScopes = 64;
inline constexpr uint32_t kMaxDepth = 64;
static_assert(kNumScopes <= kMaxScopes, "Too many CP profiler scopes");

enum class DrainSite : uint16_t {
    Unknown = 0,
    DrawPipe_Destructor,
    Backend_OutputBuffer,
    Liverpool_SubmissionEnd,
    Liverpool_DumpConstRam,
    Liverpool_GfxEventWriteEos,
    Liverpool_GfxEventWriteEop,
    Liverpool_GfxDmaData,
    Liverpool_GfxWriteData,
    Liverpool_CmpDmaData,
    Liverpool_CmpWriteData,
    Liverpool_CmpReleaseMem,
    Rasterizer_FilterEliminateFastClear,
    Rasterizer_FilterFmaskDecompress,
    Rasterizer_FilterResolve,
    Rasterizer_FilterPrimNone,
    Rasterizer_FilterDepthStencilCopy,
    Rasterizer_DrawFallback,
    Rasterizer_DrawIndirect,
    Rasterizer_DispatchDirect,
    Rasterizer_DispatchIndirect,
    Rasterizer_Flush,
    Rasterizer_Finish,
    Rasterizer_OnSubmit,
    Rasterizer_FillBuffer,
    Rasterizer_CopyBuffer,
    Rasterizer_ReadDataFromGds,
    Rasterizer_InvalidateMemory,
    Rasterizer_ReadMemory,
    Rasterizer_ProcessDownloadImages,
    Rasterizer_UnmapMemory,
    Rasterizer_ScopeMarkerBegin,
    Rasterizer_ScopeMarkerEnd,
    Rasterizer_ScopedMarkerInsert,
    Rasterizer_ScopedMarkerInsertColor,
    kNumDrainSites
};

inline constexpr const char* kDrainSiteNames[] = {
    "Unknown",
    "DrawPipe::Destructor",
    "Backend::OutputBuffer",
    "Liverpool::SubmissionEnd",
    "Liverpool::DumpConstRam",
    "Liverpool::GfxEventWriteEos",
    "Liverpool::GfxEventWriteEop",
    "Liverpool::GfxDmaData",
    "Liverpool::GfxWriteData",
    "Liverpool::CmpDmaData",
    "Liverpool::CmpWriteData",
    "Liverpool::CmpReleaseMem",
    "Rasterizer::FilterEliminateFastClear",
    "Rasterizer::FilterFmaskDecompress",
    "Rasterizer::FilterResolve",
    "Rasterizer::FilterPrimNone",
    "Rasterizer::FilterDepthStencilCopy",
    "Rasterizer::DrawFallback",
    "Rasterizer::DrawIndirect",
    "Rasterizer::DispatchDirect",
    "Rasterizer::DispatchIndirect",
    "Rasterizer::Flush",
    "Rasterizer::Finish",
    "Rasterizer::OnSubmit",
    "Rasterizer::FillBuffer",
    "Rasterizer::CopyBuffer",
    "Rasterizer::ReadDataFromGds",
    "Rasterizer::InvalidateMemory",
    "Rasterizer::ReadMemory",
    "Rasterizer::ProcessDownloadImages",
    "Rasterizer::UnmapMemory",
    "Rasterizer::ScopeMarkerBegin",
    "Rasterizer::ScopeMarkerEnd",
    "Rasterizer::ScopedMarkerInsert",
    "Rasterizer::ScopedMarkerInsertColor",
};

inline constexpr uint16_t kNumDrainSites = static_cast<uint16_t>(DrainSite::kNumDrainSites);
static_assert(sizeof(kDrainSiteNames) / sizeof(kDrainSiteNames[0]) == kNumDrainSites,
              "kDrainSiteNames mismatch");

struct Entry {
    uint64_t total_ticks = 0;
    uint64_t self_ticks = 0;
    uint64_t calls = 0;
    uint64_t max_ticks = 0;
};

struct Frame {
    uint64_t start_ticks = 0;
    uint64_t child_ticks = 0;
    uint16_t id = 0;
    uint16_t reserved[3]{};
};

struct DrainEntry {
    std::atomic<uint64_t> count{0};
    std::atomic<uint64_t> cycles{0};
    std::atomic<uint64_t> max_cycles{0};
};

struct ThreadBank {
    uint32_t stack_depth = 0;
    uint32_t reserved = 0;
    uint64_t draws = 0;
    uint64_t dispatches = 0;
    uint64_t submits = 0;
    uint64_t overflow_count = 0;
    uint64_t unmatched_count = 0;
    uint64_t start_wall_ticks = 0;
    uint64_t end_wall_ticks = 0;
    std::atomic<uint64_t> reset_ack_seq{0};
    Entry entries[kMaxScopes]{};
    Frame stack[kMaxDepth]{};
};

struct State {
    std::atomic<uint8_t> enabled{0};
    std::atomic<uint8_t> finalized{0};
    std::atomic<uint8_t> cp_thread_bound{0};
    std::atomic<uint8_t> stage_b_thread_bound{0};
    uint32_t stack_depth = 0;
    uint64_t draws = 0;
    uint64_t dispatches = 0;
    uint64_t submits = 0;
    uint64_t overflow_count = 0;
    uint64_t unmatched_count = 0;
    uint64_t start_wall_ticks = 0;
    uint64_t end_wall_ticks = 0;
    std::atomic<uint64_t> reset_req_seq{0};
    std::atomic<uint64_t> reset_ack_seq{0};
    std::atomic<uint64_t> reset_wall_ticks{0};
    Entry entries[kMaxScopes]{};
    Frame stack[kMaxDepth]{};
    alignas(64) ThreadBank stage_b{};
    alignas(64) DrainEntry drains[kNumDrainSites]{};
};

static_assert(sizeof(State) <= 64 * 1024, "CP profiler static table exceeds 64 KiB");

#if !defined(__SWITCH__) && !defined(T8_CP_PROF_EXTERN_STATE)
inline State g_state{};
#elif defined(T8_CP_PROF_DEFINE_STATE)
State g_state{};
#else
extern State g_state;
#endif

inline thread_local uint8_t tls_role = 0;

inline uint64_t ReadTicks() noexcept {
#ifdef __SWITCH__
    return armGetSystemTick();
#else
    return static_cast<uint64_t>(
        std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now().time_since_epoch())
            .count());
#endif
}

inline uint64_t TicksToNs(uint64_t ticks) noexcept {
#ifdef __SWITCH__
    return armTicksToNs(ticks);
#else
    return ticks;
#endif
}

inline void SetEnabled(bool on) noexcept {
    g_state.enabled.store(on ? 1 : 0, std::memory_order_release);
}

inline bool IsEnabled() noexcept {
    return g_state.enabled.load(std::memory_order_relaxed) != 0;
}

inline void BindCpThread() noexcept {
    tls_role = 1;
    g_state.cp_thread_bound.store(1, std::memory_order_relaxed);
    if (g_state.start_wall_ticks == 0) {
        g_state.start_wall_ticks = ReadTicks();
    }
}

inline void BindStageBThread() noexcept {
    tls_role = 2;
    g_state.stage_b_thread_bound.store(1, std::memory_order_relaxed);
    if (g_state.stage_b.start_wall_ticks == 0) {
        g_state.stage_b.start_wall_ticks = ReadTicks();
    }
}

inline void ResetDrainsNow() noexcept {
    for (auto& d : g_state.drains) {
        d.count.store(0, std::memory_order_relaxed);
        d.cycles.store(0, std::memory_order_relaxed);
        d.max_cycles.store(0, std::memory_order_relaxed);
    }
}

template <typename Bank>
inline void ResetBankStorageNow(Bank& b, uint64_t start_ticks) noexcept {
    b.stack_depth = 0;
    b.draws = 0;
    b.dispatches = 0;
    b.submits = 0;
    b.overflow_count = 0;
    b.unmatched_count = 0;
    b.start_wall_ticks = start_ticks;
    b.end_wall_ticks = 0;
    for (auto& e : b.entries) { e = Entry{}; }
    for (auto& f : b.stack) { f = Frame{}; }
}

inline void ResetStorageNow(uint64_t start_ticks) noexcept {
    g_state.finalized.store(0, std::memory_order_relaxed);
    ResetBankStorageNow(g_state, start_ticks);
}

template <typename Bank, bool ResetDrains>
inline void DrainBankPendingReset(Bank& b, const std::atomic<uint8_t>& bound) noexcept {
    const uint64_t req = g_state.reset_req_seq.load(std::memory_order_acquire);
    if (req != b.reset_ack_seq.load(std::memory_order_relaxed)) {
        const uint64_t start_t = bound.load(std::memory_order_relaxed) ? ReadTicks() : 0;
        if constexpr (ResetDrains) {
            ResetStorageNow(start_t);
            ResetDrainsNow();
        } else {
            ResetBankStorageNow(b, start_t);
        }
        b.reset_ack_seq.store(req, std::memory_order_release);
    }
}

inline void DrainPendingReset() noexcept {
    DrainBankPendingReset<State, true>(g_state, g_state.cp_thread_bound);
}

inline void RequestReset() noexcept {
    g_state.reset_wall_ticks.store(ReadTicks(), std::memory_order_relaxed);
    g_state.reset_req_seq.fetch_add(1, std::memory_order_release);
}

inline void Reset() noexcept {
    g_state.reset_wall_ticks.store(ReadTicks(), std::memory_order_relaxed);
    const uint64_t req = g_state.reset_req_seq.fetch_add(1, std::memory_order_acq_rel) + 1;
    if (!g_state.cp_thread_bound.load(std::memory_order_acquire) ||
        (tls_role == 1 && g_state.stack_depth == 0)) {
        const uint64_t start_t =
            g_state.cp_thread_bound.load(std::memory_order_relaxed) ? ReadTicks() : 0;
        ResetStorageNow(start_t);
        ResetDrainsNow();
        g_state.reset_ack_seq.store(req, std::memory_order_release);
    }
    if (!g_state.stage_b_thread_bound.load(std::memory_order_acquire) ||
        (tls_role == 2 && g_state.stage_b.stack_depth == 0)) {
        const uint64_t start_t =
            g_state.stage_b_thread_bound.load(std::memory_order_relaxed) ? ReadTicks() : 0;
        ResetBankStorageNow(g_state.stage_b, start_t);
        g_state.stage_b.reset_ack_seq.store(req, std::memory_order_release);
    }
}

template <typename Bank, bool ResetDrains>
inline void RecordBankCounter(Bank& b, const std::atomic<uint8_t>& bound,
                              uint64_t Bank::* field) noexcept {
    if (b.stack_depth == 0) {
        DrainBankPendingReset<Bank, ResetDrains>(b, bound);
    }
    ++(b.*field);
}

inline void RecordDraw() noexcept {
    if (!g_state.enabled.load(std::memory_order_relaxed)) {
        return;
    }
    const uint8_t role = tls_role;
    if (role == 1) {
        RecordBankCounter<State, true>(g_state, g_state.cp_thread_bound, &State::draws);
    } else if (role == 2) {
        RecordBankCounter<ThreadBank, false>(g_state.stage_b, g_state.stage_b_thread_bound,
                                             &ThreadBank::draws);
    }
}

inline void RecordDispatch() noexcept {
    if (!g_state.enabled.load(std::memory_order_relaxed)) {
        return;
    }
    const uint8_t role = tls_role;
    if (role == 1) {
        RecordBankCounter<State, true>(g_state, g_state.cp_thread_bound, &State::dispatches);
    } else if (role == 2) {
        RecordBankCounter<ThreadBank, false>(g_state.stage_b, g_state.stage_b_thread_bound,
                                             &ThreadBank::dispatches);
    }
}

inline void RecordSubmit() noexcept {
    if (!g_state.enabled.load(std::memory_order_relaxed)) {
        return;
    }
    const uint8_t role = tls_role;
    if (role == 1) {
        RecordBankCounter<State, true>(g_state, g_state.cp_thread_bound, &State::submits);
    } else if (role == 2) {
        RecordBankCounter<ThreadBank, false>(g_state.stage_b, g_state.stage_b_thread_bound,
                                             &ThreadBank::submits);
    }
}

inline void RecordDrain(DrainSite site, uint64_t cycles) noexcept {
    if (!g_state.enabled.load(std::memory_order_relaxed)) {
        return;
    }
    const uint16_t raw = static_cast<uint16_t>(site);
    const uint16_t idx = (raw < kNumDrainSites) ? raw : 0;
    DrainEntry& d = g_state.drains[idx];
    d.count.fetch_add(1, std::memory_order_relaxed);
    d.cycles.fetch_add(cycles, std::memory_order_relaxed);
    uint64_t prev = d.max_cycles.load(std::memory_order_relaxed);
    while (cycles > prev &&
           !d.max_cycles.compare_exchange_weak(prev, cycles, std::memory_order_relaxed)) {}
}

template <typename Bank, bool ResetDrains>
inline int32_t EnterBankScope(Bank& b, const std::atomic<uint8_t>& bound, ScopeId id) noexcept {
    if (b.stack_depth == 0) {
        DrainBankPendingReset<Bank, ResetDrains>(b, bound);
    }
    const uint32_t d = b.stack_depth;
    if (d >= kMaxDepth) {
        ++b.overflow_count;
        return -1;
    }
    Frame& f = b.stack[d];
    f.id = static_cast<uint16_t>(id);
    f.child_ticks = 0;
    f.start_ticks = ReadTicks();
    b.stack_depth = d + 1;
    return static_cast<int32_t>(d);
}

template <typename Bank, bool ResetDrains>
inline void ExitBankScope(Bank& b, const std::atomic<uint8_t>& bound, int32_t depth) noexcept {
    const uint64_t end_ticks = ReadTicks();
    const uint32_t cur = b.stack_depth;
    const uint32_t expected = static_cast<uint32_t>(depth);
    if (cur == 0 || expected >= cur) {
        ++b.unmatched_count;
        return;
    }
    if (expected + 1 != cur) {
        ++b.unmatched_count;
    }
    const Frame& f = b.stack[expected];
    const uint64_t elapsed = (end_ticks >= f.start_ticks) ? (end_ticks - f.start_ticks) : 0;
    const uint64_t child = (f.child_ticks <= elapsed) ? f.child_ticks : elapsed;
    const uint64_t self = elapsed - child;
    if (f.id < kNumScopes) {
        Entry& e = b.entries[f.id];
        e.total_ticks += elapsed;
        e.self_ticks += self;
        e.calls += 1;
        if (elapsed > e.max_ticks) {
            e.max_ticks = elapsed;
        }
    }
    if (expected > 0) {
        b.stack[expected - 1].child_ticks += elapsed;
    }
    b.stack_depth = expected;
    if (expected == 0) {
        DrainBankPendingReset<Bank, ResetDrains>(b, bound);
    }
}

class Scope {
public:
    explicit Scope(ScopeId id) noexcept {
        if (!g_state.enabled.load(std::memory_order_relaxed)) {
            return;
        }
        const uint8_t role = tls_role;
        if (role == 1) {
            role_ = 1;
            depth_ = EnterBankScope<State, true>(g_state, g_state.cp_thread_bound, id);
        } else if (role == 2) {
            role_ = 2;
            depth_ = EnterBankScope<ThreadBank, false>(g_state.stage_b,
                                                      g_state.stage_b_thread_bound, id);
        }
    }

    ~Scope() noexcept {
        if (depth_ < 0) {
            return;
        }
        if (role_ == 1) {
            ExitBankScope<State, true>(g_state, g_state.cp_thread_bound, depth_);
        } else if (role_ == 2) {
            ExitBankScope<ThreadBank, false>(g_state.stage_b, g_state.stage_b_thread_bound,
                                             depth_);
        }
    }

    Scope(const Scope&) = delete;
    Scope& operator=(const Scope&) = delete;

private:
    int32_t depth_ = -1;
    uint8_t role_ = 0;
};

struct Snapshot {
    bool enabled = false;
    bool cp_bound = false;
    uint64_t draws = 0;
    uint64_t dispatches = 0;
    uint64_t submits = 0;
    uint64_t overflow = 0;
    uint64_t unmatched = 0;
    uint64_t wall_ns = 0;
    uint64_t total_self_ns = 0;
    uint32_t non_zero_count = 0;
    uint16_t order[kNumScopes]{};
    uint64_t self_ns[kNumScopes]{};
    uint64_t total_ns[kNumScopes]{};
    uint64_t max_ns[kNumScopes]{};
    uint64_t calls[kNumScopes]{};
};

template <typename Bank>
inline Snapshot CaptureBankSnapshot(const Bank& b, const std::atomic<uint8_t>& bound,
                                    bool was_enabled) noexcept {
    Snapshot snap{};
    snap.enabled = was_enabled;
    snap.cp_bound = (bound.load(std::memory_order_relaxed) != 0);
    const uint64_t end_t = ReadTicks();
    if (g_state.reset_req_seq.load(std::memory_order_acquire) !=
        b.reset_ack_seq.load(std::memory_order_relaxed)) {
        const uint64_t reset_t = g_state.reset_wall_ticks.load(std::memory_order_relaxed);
        if (reset_t && end_t >= reset_t) {
            snap.wall_ns = TicksToNs(end_t - reset_t);
        }
        for (uint16_t i = 0; i < kNumScopes; ++i) {
            snap.order[i] = i;
        }
        return snap;
    }
    snap.draws = b.draws;
    snap.dispatches = b.dispatches;
    snap.submits = b.submits;
    snap.overflow = b.overflow_count;
    snap.unmatched = b.unmatched_count;
    if (b.start_wall_ticks && end_t >= b.start_wall_ticks) {
        snap.wall_ns = TicksToNs(end_t - b.start_wall_ticks);
    }

    uint16_t count = 0;
    for (uint16_t i = 0; i < kNumScopes; ++i) {
        snap.self_ns[i] = TicksToNs(b.entries[i].self_ticks);
        snap.total_ns[i] = TicksToNs(b.entries[i].total_ticks);
        snap.max_ns[i] = TicksToNs(b.entries[i].max_ticks);
        snap.calls[i] = b.entries[i].calls;
        snap.total_self_ns += snap.self_ns[i];
        snap.order[i] = i;
        if (snap.calls[i] > 0) {
            ++count;
        }
    }
    snap.non_zero_count = count;

    for (uint16_t i = 0; i < kNumScopes; ++i) {
        uint16_t best = i;
        for (uint16_t j = i + 1; j < kNumScopes; ++j) {
            const uint16_t a = snap.order[j];
            const uint16_t c = snap.order[best];
            const bool better =
                (snap.self_ns[a] > snap.self_ns[c]) ||
                (snap.self_ns[a] == snap.self_ns[c] && snap.total_ns[a] > snap.total_ns[c]) ||
                (snap.self_ns[a] == snap.self_ns[c] && snap.total_ns[a] == snap.total_ns[c] &&
                 snap.calls[a] > snap.calls[c]);
            if (better) {
                best = j;
            }
        }
        if (best != i) {
            const uint16_t tmp = snap.order[i];
            snap.order[i] = snap.order[best];
            snap.order[best] = tmp;
        }
    }
    return snap;
}

inline Snapshot CaptureSnapshot(bool disable_after = true) noexcept {
    const uint8_t was = disable_after
                            ? g_state.enabled.exchange(0, std::memory_order_acq_rel)
                            : g_state.enabled.load(std::memory_order_acquire);
    std::atomic_thread_fence(std::memory_order_acquire);
    return CaptureBankSnapshot(g_state, g_state.cp_thread_bound, was != 0);
}

inline Snapshot CaptureStageBSnapshot(bool disable_after = false) noexcept {
    const uint8_t was = disable_after
                            ? g_state.enabled.exchange(0, std::memory_order_acq_rel)
                            : g_state.enabled.load(std::memory_order_acquire);
    std::atomic_thread_fence(std::memory_order_acquire);
    return CaptureBankSnapshot(g_state.stage_b, g_state.stage_b_thread_bound, was != 0);
}

struct DrainSnapshot {
    bool enabled = false;
    uint64_t total_count = 0;
    uint64_t total_cycles = 0;
    uint64_t wall_ns = 0;
    uint32_t non_zero_count = 0;
    uint16_t order[kNumDrainSites]{};
    uint64_t count[kNumDrainSites]{};
    uint64_t cycles[kNumDrainSites]{};
    uint64_t max_cycles[kNumDrainSites]{};
};

inline DrainSnapshot CaptureDrainSnapshot(bool was_enabled = false) noexcept {
    DrainSnapshot ds{};
    ds.enabled = was_enabled || IsEnabled();
    std::atomic_thread_fence(std::memory_order_acquire);
    const uint64_t end_t = ReadTicks();
    if (g_state.reset_req_seq.load(std::memory_order_acquire) !=
        g_state.reset_ack_seq.load(std::memory_order_relaxed)) {
        const uint64_t reset_t = g_state.reset_wall_ticks.load(std::memory_order_relaxed);
        if (reset_t && end_t >= reset_t) {
            ds.wall_ns = TicksToNs(end_t - reset_t);
        }
        for (uint16_t i = 0; i < kNumDrainSites; ++i) {
            ds.order[i] = i;
        }
        return ds;
    }
    if (g_state.start_wall_ticks && end_t >= g_state.start_wall_ticks) {
        ds.wall_ns = TicksToNs(end_t - g_state.start_wall_ticks);
    }
    uint32_t nz = 0;
    for (uint16_t i = 0; i < kNumDrainSites; ++i) {
        ds.count[i] = g_state.drains[i].count.load(std::memory_order_relaxed);
        ds.cycles[i] = g_state.drains[i].cycles.load(std::memory_order_relaxed);
        ds.max_cycles[i] = g_state.drains[i].max_cycles.load(std::memory_order_relaxed);
        ds.total_count += ds.count[i];
        ds.total_cycles += ds.cycles[i];
        ds.order[i] = i;
        if (ds.count[i] > 0) {
            ++nz;
        }
    }
    ds.non_zero_count = nz;
    for (uint16_t i = 0; i < kNumDrainSites; ++i) {
        uint16_t best = i;
        for (uint16_t j = i + 1; j < kNumDrainSites; ++j) {
            const uint16_t a = ds.order[j];
            const uint16_t b = ds.order[best];
            const bool better = (ds.cycles[a] > ds.cycles[b]) ||
                                (ds.cycles[a] == ds.cycles[b] && ds.count[a] > ds.count[b]);
            if (better) {
                best = j;
            }
        }
        if (best != i) {
            const uint16_t tmp = ds.order[i];
            ds.order[i] = ds.order[best];
            ds.order[best] = tmp;
        }
    }
    return ds;
}

inline bool AppendFmt(char* out, size_t cap, size_t& pos, int n) noexcept {
    (void)out;
    if (n < 0 || pos + static_cast<size_t>(n) >= cap) {
        return false;
    }
    pos += static_cast<size_t>(n);
    return true;
}

inline size_t FormatJson(const Snapshot& s, const char* build, const char* run, char* out,
                         size_t cap) noexcept {
    if (!out || cap == 0) {
        return 0;
    }
    const char* b = (build && *build) ? build : "unknown";
    const char* r = (run && *run) ? run : "unknown";
    const double total_self_us = static_cast<double>(s.total_self_ns) / 1000.0;
    const double total_us_per_draw = s.draws ? (total_self_us / static_cast<double>(s.draws)) : 0.0;

    size_t pos = 0;
    int n = std::snprintf(
        out + pos, cap - pos,
        "{\n"
        "  \"schema\": 1,\n"
        "  \"enabled\": %s,\n"
        "  \"cp_thread_bound\": %s,\n"
        "  \"build\": \"%s\",\n"
        "  \"run\": \"%s\",\n"
        "  \"table_bytes\": %zu,\n"
        "  \"scope_capacity\": %u,\n"
        "  \"depth_capacity\": %u,\n"
        "  \"draws\": %llu,\n"
        "  \"dispatches\": %llu,\n"
        "  \"submits\": %llu,\n"
        "  \"overflow\": %llu,\n"
        "  \"unmatched\": %llu,\n"
        "  \"wall_us\": %.3f,\n"
        "  \"self_sum_us\": %.3f,\n"
        "  \"total_us_per_draw\": %.3f,\n"
        "  \"top20\": [",
        s.enabled ? "true" : "false", s.cp_bound ? "true" : "false", b, r, sizeof(State),
        kMaxScopes, kMaxDepth, static_cast<unsigned long long>(s.draws),
        static_cast<unsigned long long>(s.dispatches),
        static_cast<unsigned long long>(s.submits),
        static_cast<unsigned long long>(s.overflow),
        static_cast<unsigned long long>(s.unmatched),
        static_cast<double>(s.wall_ns) / 1000.0, total_self_us, total_us_per_draw);
    if (!AppendFmt(out, cap, pos, n)) {
        return 0;
    }

    uint32_t emitted = 0;
    for (uint16_t i = 0; i < kNumScopes && emitted < 20; ++i) {
        const uint16_t id = s.order[i];
        if (s.calls[id] == 0) {
            continue;
        }
        const double self_us = static_cast<double>(s.self_ns[id]) / 1000.0;
        const double tot_us = static_cast<double>(s.total_ns[id]) / 1000.0;
        const double max_us = static_cast<double>(s.max_ns[id]) / 1000.0;
        const double us_per_call = self_us / static_cast<double>(s.calls[id]);
        const double us_per_draw = s.draws ? (self_us / static_cast<double>(s.draws)) : 0.0;
        const double pct =
            s.total_self_ns ? (static_cast<double>(s.self_ns[id]) * 100.0 /
                               static_cast<double>(s.total_self_ns))
                            : 0.0;
        n = std::snprintf(
            out + pos, cap - pos,
            "%s\n"
            "    {\"rank\": %u, \"id\": %u, \"name\": \"%s\", \"self_ns\": %llu, "
            "\"self_us\": %.3f, \"total_ns\": %llu, \"total_us\": %.3f, \"calls\": %llu, "
            "\"us_per_call\": %.3f, \"us_per_draw\": %.3f, \"max_us\": %.3f, \"pct_self\": %.2f}",
            emitted ? "," : "", emitted + 1, id, kScopeNames[id],
            static_cast<unsigned long long>(s.self_ns[id]), self_us,
            static_cast<unsigned long long>(s.total_ns[id]), tot_us,
            static_cast<unsigned long long>(s.calls[id]), us_per_call, us_per_draw, max_us, pct);
        if (!AppendFmt(out, cap, pos, n)) {
            return 0;
        }
        ++emitted;
    }

    n = std::snprintf(out + pos, cap - pos, "%s]\n}\n", emitted ? "\n  " : "");
    if (!AppendFmt(out, cap, pos, n)) {
        return 0;
    }
    return pos;
}

inline size_t FormatDrainsJson(const DrainSnapshot& ds, const char* build, const char* run,
                               char* out, size_t cap) noexcept {
    if (!out || cap == 0) {
        return 0;
    }
    const char* b = (build && *build) ? build : "unknown";
    const char* r = (run && *run) ? run : "unknown";
    const double total_wait_us = static_cast<double>(TicksToNs(ds.total_cycles)) / 1000.0;

    size_t pos = 0;
    int n = std::snprintf(
        out + pos, cap - pos,
        "{\n"
        "  \"schema\": 1,\n"
        "  \"enabled\": %s,\n"
        "  \"build\": \"%s\",\n"
        "  \"run\": \"%s\",\n"
        "  \"site_capacity\": %u,\n"
        "  \"total_drains\": %llu,\n"
        "  \"total_cycles\": %llu,\n"
        "  \"total_wait_us\": %.3f,\n"
        "  \"wall_us\": %.3f,\n"
        "  \"sites\": [",
        ds.enabled ? "true" : "false", b, r, kNumDrainSites,
        static_cast<unsigned long long>(ds.total_count),
        static_cast<unsigned long long>(ds.total_cycles), total_wait_us,
        static_cast<double>(ds.wall_ns) / 1000.0);
    if (!AppendFmt(out, cap, pos, n)) {
        return 0;
    }

    uint32_t emitted = 0;
    for (uint16_t i = 0; i < kNumDrainSites; ++i) {
        const uint16_t id = ds.order[i];
        if (ds.count[id] == 0) {
            continue;
        }
        const double wait_us = static_cast<double>(TicksToNs(ds.cycles[id])) / 1000.0;
        const double avg_cycles =
            static_cast<double>(ds.cycles[id]) / static_cast<double>(ds.count[id]);
        const double pct = ds.total_cycles
                               ? (static_cast<double>(ds.cycles[id]) * 100.0 /
                                  static_cast<double>(ds.total_cycles))
                               : 0.0;
        n = std::snprintf(
            out + pos, cap - pos,
            "%s\n"
            "    {\"rank\": %u, \"id\": %u, \"name\": \"%s\", \"count\": %llu, "
            "\"cycles\": %llu, \"wait_us\": %.3f, \"avg_cycles\": %.3f, "
            "\"max_cycles\": %llu, \"pct_cycles\": %.2f}",
            emitted ? "," : "", emitted + 1, id, kDrainSiteNames[id],
            static_cast<unsigned long long>(ds.count[id]),
            static_cast<unsigned long long>(ds.cycles[id]), wait_us, avg_cycles,
            static_cast<unsigned long long>(ds.max_cycles[id]), pct);
        if (!AppendFmt(out, cap, pos, n)) {
            return 0;
        }
        ++emitted;
    }

    n = std::snprintf(out + pos, cap - pos, "%s]\n}\n", emitted ? "\n  " : "");
    if (!AppendFmt(out, cap, pos, n)) {
        return 0;
    }
    return pos;
}

} // namespace T8::CpProf

#define T8_CP_PROF_SCOPE(name) T8::CpProf::Scope _t8_cp_prof_scope_##__LINE__{T8::CpProf::ID_##name}
