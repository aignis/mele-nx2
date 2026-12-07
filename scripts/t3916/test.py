#!/usr/bin/env python3
"""Host and AArch64 verification suite for T3916 (R1.1 PipelineCache + Fetch/BinaryInfo + T8::CpProf Reset)."""
import argparse
import concurrent.futures
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_INC = ROOT / 'renderer' / 'base133' / 'base'

CP_PROF_TEST_CPP = r'''
#define T8_CP_PROF_DEFINE_STATE
#include "t8_cp_scope_prof.h"

#include <atomic>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <thread>

static std::atomic<uint64_t> g_alloc_calls{0};
static std::atomic<bool> g_track_alloc{false};

extern "C" {
void* __real_malloc(size_t sz);
void* __real_calloc(size_t n, size_t sz);
void* __real_realloc(void* p, size_t sz);
void* __wrap_malloc(size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_malloc(sz);
}
void* __wrap_calloc(size_t n, size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_calloc(n, sz);
}
void* __wrap_realloc(void* p, size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_realloc(p, sz);
}
}

void* operator new(size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* p = __real_malloc(sz ? sz : 1)) {
        return p;
    }
    throw std::bad_alloc();
}
void* operator new[](size_t sz) { return ::operator new(sz); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete[](void* p, size_t) noexcept { std::free(p); }

#ifndef T8_CP_PROF_DEFAULT
#define T8_CP_PROF_DEFAULT 0
#endif

static void EmulateLiftVcPresentMark() {
    T8::CpProf::Reset();
}

int main() {
    using namespace T8::CpProf;
    static_assert(sizeof(State) <= 64 * 1024, "State exceeds 64 KiB");

    SetEnabled(T8_CP_PROF_DEFAULT != 0);
    BindCpThread();

#if T8_CP_PROF_DEFAULT == 0
    assert(!IsEnabled());
    g_alloc_calls.store(0, std::memory_order_relaxed);
    g_track_alloc.store(true, std::memory_order_release);
    for (int i = 0; i < 100; ++i) {
        T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
        RecordDraw();
    }
    EmulateLiftVcPresentMark();
    const Snapshot off_snap = CaptureSnapshot(true);
    g_track_alloc.store(false, std::memory_order_release);
    assert(!off_snap.enabled);
    assert(off_snap.draws == 0);
    assert(off_snap.calls[ID_PipelineCache_GetGraphicsPipeline] == 0);
    assert(g_alloc_calls.load(std::memory_order_relaxed) == 0);
    std::printf("[cp-prof-off] PASS allocs=0\n");
#else
    assert(IsEnabled());
    // 1. Pre-tramo=1 work (menu / loading before Normandy mark)
    Reset();
    for (int i = 0; i < 15; ++i) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            RecordDraw();
        }
        if ((i % 3) == 0) {
            RecordSubmit();
        }
    }
    const Snapshot pre = CaptureSnapshot(false);
    assert(pre.enabled);
    assert(pre.draws == 15);
    assert(pre.submits == 5);
    assert(pre.calls[ID_PipelineCache_GetGraphicsPipeline] == 15);

    // 2. tramo=1 mark triggers T8::CpProf::Reset() -> zeroed Normandy start
    EmulateLiftVcPresentMark();
    const Snapshot after_mark = CaptureSnapshot(false);
    assert(after_mark.draws == 0);
    assert(after_mark.submits == 0);
    assert(after_mark.dispatches == 0);
    assert(after_mark.unmatched == 0);
    assert(after_mark.overflow == 0);
    for (uint32_t id = 0; id < kNumScopes; ++id) {
        assert(after_mark.calls[id] == 0);
        assert(after_mark.total_ns[id] == 0);
        assert(after_mark.self_ns[id] == 0);
    }

    // 3. Normandy measurement phase: zero allocs
    g_alloc_calls.store(0, std::memory_order_relaxed);
    g_track_alloc.store(true, std::memory_order_release);
    for (int i = 0; i < 40; ++i) {
        T8_CP_PROF_SCOPE(Rasterizer_Draw);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            volatile uint64_t sink = 0;
            for (int j = 0; j < 200; ++j) {
                sink += uint64_t(j);
            }
        }
        RecordDraw();
    }
    g_track_alloc.store(false, std::memory_order_release);
    assert(g_alloc_calls.load(std::memory_order_relaxed) == 0);
    const Snapshot normandy = CaptureSnapshot(true);
    assert(normandy.draws == 40);
    assert(normandy.calls[ID_PipelineCache_GetGraphicsPipeline] == 40);
    assert(normandy.calls[ID_Rasterizer_Draw] == 40);
    assert(normandy.unmatched == 0);
    assert(normandy.overflow == 0);

    // 4. Cross-thread Reset() while CP thread actively enters/exits nested scopes
    SetEnabled(true);
    std::atomic<bool> start_post_reset{false};
    std::thread mark_thread([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        EmulateLiftVcPresentMark();
        start_post_reset.store(true, std::memory_order_release);
    });
    uint64_t post_iters = 0;
    while (!start_post_reset.load(std::memory_order_acquire)) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            RecordDraw();
        }
    }
    // Drain one frame cycle after reset ack so pending_reset finishes at depth 0
    for (int i = 0; i < 12; ++i) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            RecordDraw();
        }
        ++post_iters;
    }
    mark_thread.join();
    const Snapshot post = CaptureSnapshot(true);
    assert(post.unmatched == 0);
    assert(post.overflow == 0);
    assert(post.draws >= post_iters && post.draws <= post_iters + 4);
    assert(post.calls[ID_PipelineCache_GetGraphicsPipeline] == post.draws);
    std::printf("[cp-prof-on] PASS pre_draws=%llu normandy_draws=%llu post_draws=%llu allocs=0\n",
                static_cast<unsigned long long>(pre.draws),
                static_cast<unsigned long long>(normandy.draws),
                static_cast<unsigned long long>(post.draws));
#endif
    return 0;
}
'''

R11_TEST_CPP = r'''
#include "t8_cp_scope_prof.h"
#include "common/assert.h"
#include "common/hash.h"
#include "common/io_file.h"
#include "common/logging/log.h"
#include "common/path_util.h"
#include "common/thread.h"
#include <spdlog/sinks/null_sink.h>
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/frontend/decode.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/runtime_info.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/amdgpu/regs_shader.h"
#include "video_core/amdgpu/resource.h"
#include "video_core/cache_storage.h"
#include "video_core/renderer_vulkan/liverpool_to_vk.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_pipeline_cache.h"
#include "video_core/renderer_vulkan/vk_pipeline_serialization.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

#include <atomic>
#include <cassert>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <exception>
#include <execinfo.h>
#include <memory>
#include <new>
#include <sys/mman.h>
#include <ucontext.h>
#include <vector>

[[noreturn]] static void PrintBtAndAbort(const char* why, void* fault_ip = nullptr,
                                         void* fault_addr = nullptr) {
    std::fprintf(stderr, "FATAL: %s addr=%p ip=%p\n", why, fault_addr, fault_ip);
    if (fault_ip) {
        Dl_info dl{};
        if (dladdr(fault_ip, &dl) && dl.dli_fbase) {
            std::fprintf(stderr, "FAULT_REL (+0x%zx) sym=%s\n",
                         static_cast<size_t>(reinterpret_cast<uintptr_t>(fault_ip) -
                                             reinterpret_cast<uintptr_t>(dl.dli_fbase)),
                         dl.dli_sname ? dl.dli_sname : "?");
        }
    }
    void* frames[32]{};
    const int n = ::backtrace(frames, 32);
    ::backtrace_symbols_fd(frames, n, 2);
    std::_Exit(6);
}
static void SigSegvHandler(int, siginfo_t* si, void* uctx) {
    auto* uc = static_cast<ucontext_t*>(uctx);
    void* ip = reinterpret_cast<void*>(uc->uc_mcontext.gregs[REG_RIP]);
    PrintBtAndAbort("SIGSEGV", ip, si ? si->si_addr : nullptr);
}

#undef assert
#define assert(expr)                                                                               \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            std::fprintf(stderr, "ASSERT FAIL line %d: %s\n", __LINE__, #expr);                    \
            std::abort();                                                                          \
        }                                                                                          \
    } while (0)

// Global allocation instrumentation (for --wrap=malloc/calloc/realloc)
static std::atomic<uint64_t> g_alloc_calls{0};
static std::atomic<bool> g_track_alloc{false};

struct ScopedZeroAllocCheck {
    const char* label;
    explicit ScopedZeroAllocCheck(const char* lbl) : label(lbl) {
        g_alloc_calls.store(0, std::memory_order_release);
        g_track_alloc.store(true, std::memory_order_release);
    }
    ~ScopedZeroAllocCheck() {
        g_track_alloc.store(false, std::memory_order_release);
        const uint64_t count = g_alloc_calls.load(std::memory_order_acquire);
        if (count != 0) {
            std::fprintf(stderr, "FAIL: %s performed %llu heap alloc(s)\n", label,
                         static_cast<unsigned long long>(count));
            std::abort();
        }
    }
};

extern "C" {
void* __real_malloc(size_t sz);
void* __real_calloc(size_t n, size_t sz);
void* __real_realloc(void* p, size_t sz);
void* __wrap_malloc(size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_malloc(sz);
}
void* __wrap_calloc(size_t n, size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_calloc(n, sz);
}
void* __wrap_realloc(void* p, size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_realloc(p, sz);
}
}

// --- Minimal Engine/Vulkan/Shader Stubs to run real vk_pipeline_cache.o & fetch_shader.o ---
[[noreturn]] void unreachable_impl() { PrintBtAndAbort("unreachable_impl"); }
void assert_fail_impl() { PrintBtAndAbort("assert_fail_impl"); }

namespace vk::detail {
DispatchLoaderDynamic defaultDispatchLoaderDynamic{};
}

namespace {
VkResult VKAPI_CALL DummyCreatePipelineCache(VkDevice, const VkPipelineCacheCreateInfo*,
                                             const VkAllocationCallbacks*,
                                             VkPipelineCache* pCache) {
    *pCache = reinterpret_cast<VkPipelineCache>(0x1234ULL);
    return VK_SUCCESS;
}
void VKAPI_CALL DummyDestroyPipelineCache(VkDevice, VkPipelineCache,
                                          const VkAllocationCallbacks*) {}
VkResult VKAPI_CALL DummySetDebugUtilsObjectNameEXT(VkDevice,
                                                    const VkDebugUtilsObjectNameInfoEXT*) {
    return VK_SUCCESS;
}
void VKAPI_CALL DummyDestroyShaderModule(VkDevice, VkShaderModule,
                                        const VkAllocationCallbacks*) {}
std::atomic<uintptr_t> g_next_shader_module{0x10000};
} // namespace

namespace Common {
std::string GetCurrentThreadName() { return "cp-test"; }
} // namespace Common
namespace Common::FS {
const std::filesystem::path& GetUserPath(PathType) {
    static const std::filesystem::path kDir{"/tmp/t3916_user"};
    return kDir;
}
IOFile::IOFile(const std::filesystem::path&, FileAccessMode, FileType, FileShareFlag) {}
IOFile::~IOFile() = default;
u64 IOFile::GetSize() const { return 0; }
} // namespace Common::FS
namespace Common::Log {
bool g_should_append = false;
static std::shared_ptr<spdlog::logger> MakeNullLogger(const char* name) {
    auto sink = std::make_shared<spdlog::sinks::null_sink_mt>();
    auto lg = std::make_shared<spdlog::logger>(name, sink);
    lg->set_level(spdlog::level::off);
    return lg;
}
std::unordered_map<std::string_view, std::shared_ptr<spdlog::logger>> ALL_LOGGERS = {
    {Class::Common, MakeNullLogger(Class::Common)},
    {Class::Core, MakeNullLogger(Class::Core)},
    {Class::Config, MakeNullLogger(Class::Config)},
    {Class::Log, MakeNullLogger(Class::Log)},
    {Class::Render, MakeNullLogger(Class::Render)},
    {Class::Render_Recompiler, MakeNullLogger(Class::Render_Recompiler)},
    {Class::Render_Vulkan, MakeNullLogger(Class::Render_Vulkan)},
    {Class::Tty, MakeNullLogger(Class::Tty)},
};
} // namespace Common::Log

namespace Storage {
void DataBase::Open(const void*, size_t) { opened = false; }
} // namespace Storage

namespace AmdGpu {
Liverpool::Liverpool() {}
Liverpool::~Liverpool() = default;
std::array<u8, 48_KB> Liverpool::ConstantEngine::constants_heap{};
u32 NumComponents(DataFormat fmt) {
    switch (fmt) {
    case DataFormat::Format8:
    case DataFormat::Format16:
    case DataFormat::Format32:
        return 1;
    case DataFormat::Format8_8:
    case DataFormat::Format16_16:
    case DataFormat::Format32_32:
        return 2;
    case DataFormat::Format32_32_32:
        return 3;
    case DataFormat::Format8_8_8_8:
    case DataFormat::Format16_16_16_16:
    case DataFormat::Format32_32_32_32:
    default:
        return 4;
    }
}
} // namespace AmdGpu

namespace Shader::Backend::SPIRV {
std::vector<u32> EmitSPIRV(const Profile&, const RuntimeInfo&, const IR::Program& prog, Bindings& bnd) {
    prog.info.AddBindings(bnd);
    return {0x07230203u, 0x00010600u, 0u, 1u, 0u};
}
} // namespace Shader::Backend::SPIRV

// Configurable test shader program recipe keyed by BinaryInfo::shader_hash
struct TestShaderRecipe {
    bool has_fetch{false};
    u32 fetch_sgpr_base{0};
    bool has_buffer{false};
    bool has_image{false};
    bool has_sampler{false};
    bool use_srt{false};
    std::vector<u32> srt_prog{};
};
static std::unordered_map<u64, TestShaderRecipe> g_recipes;

namespace Shader {
IR::Program TranslateProgram(const std::span<const u32>&, Pools&, Info& info, RuntimeInfo&,
                               const Profile&) {
    auto it = g_recipes.find(info.pgm_hash);
    if (it != g_recipes.end()) {
        const auto& r = it->second;
        info.has_fetch_shader = r.has_fetch;
        info.fetch_shader_sgpr_base = r.fetch_sgpr_base;
        if (r.has_fetch) {
            info.ud_mask.Set(static_cast<IR::ScalarReg>(r.fetch_sgpr_base));
            info.ud_mask.Set(static_cast<IR::ScalarReg>(r.fetch_sgpr_base + 1));
        }
        if (r.use_srt) {
            info.srt_info.program = r.srt_prog;
            info.srt_info.flattened_bufsize_dw = 32;
            info.ud_mask.Set(IR::ScalarReg::S0);
            info.ud_mask.Set(IR::ScalarReg::S1);
            if (r.has_buffer) {
                info.buffers.push_back(BufferResource{
                    .sharp_idx = 16,
                    .used_types = IR::Type::F32,
                    .inline_cbuf = {},
                    .buffer_type = BufferType::Guest,
                    .is_formatted = true,
                });
            }
        } else {
            if (r.has_buffer) {
                info.ud_mask.Set(IR::ScalarReg::S0);
                info.ud_mask.Set(IR::ScalarReg::S1);
                info.ud_mask.Set(IR::ScalarReg::S2);
                info.ud_mask.Set(IR::ScalarReg::S3);
                info.buffers.push_back(BufferResource{
                    .sharp_idx = 0,
                    .used_types = IR::Type::F32,
                    .inline_cbuf = {},
                    .buffer_type = BufferType::Guest,
                });
            }
            if (r.has_image) {
                for (u32 s = 4; s < 12; ++s) {
                    info.ud_mask.Set(static_cast<IR::ScalarReg>(s));
                }
                info.images.push_back(ImageResource{
                    .sharp_idx = 4,
                });
            }
            if (r.has_sampler) {
                for (u32 s = 12; s < 16; ++s) {
                    info.ud_mask.Set(static_cast<IR::ScalarReg>(s));
                }
                info.samplers.push_back(SamplerResource{
                    .sharp_idx = 12,
                });
            }
        }
        info.RefreshFlatBuf();
    }
    return IR::Program{info};
}
} // namespace Shader

namespace Vulkan {
Instance::Instance(bool, bool) {
    std::memset(&properties, 0, sizeof(properties));
    properties.limits.maxViewportDimensions[0] = 4096;
    properties.limits.maxViewportDimensions[1] = 4096;
    properties.limits.minStorageBufferOffsetAlignment = 16;
    std::memset(&vk12_props, 0, sizeof(vk12_props));
    std::memset(&vk12_features, 0, sizeof(vk12_features));
    std::memset(&vk13_features, 0, sizeof(vk13_features));
}
Instance::~Instance() = default;

MasterSemaphore::MasterSemaphore(const Instance& inst) : instance(inst) {}
MasterSemaphore::~MasterSemaphore() = default;
void MasterSemaphore::Refresh() {}

ResourcePool::ResourcePool(MasterSemaphore* master_semaphore_, std::size_t grow_step_)
    : master_semaphore{master_semaphore_}, grow_step{grow_step_} {}

CommandPool::CommandPool(const Instance& inst, MasterSemaphore* ms)
    : ResourcePool(ms, 8), instance(inst) {}
CommandPool::~CommandPool() = default;
void CommandPool::Allocate(std::size_t, std::size_t) {}

Scheduler::Scheduler(const Instance& inst)
    : instance(inst), master_semaphore(inst), command_pool(inst, &master_semaphore) {}
Scheduler::~Scheduler() = default;

DescriptorHeap::DescriptorHeap(const Instance&, MasterSemaphore* ms,
                               std::span<const vk::DescriptorPoolSize> ps, u32 cnt)
    : master_semaphore(ms), descriptor_heap_count(cnt), pool_sizes(ps) {}
DescriptorHeap::~DescriptorHeap() = default;

Pipeline::Pipeline(const Instance& inst, Scheduler& sched, DescriptorHeap& dh,
                   const Shader::Profile& prof, vk::PipelineCache, bool compute)
    : instance(inst), scheduler(sched), desc_heap(dh), profile(prof), is_compute(compute) {}
Pipeline::~Pipeline() = default;

GraphicsPipeline::GraphicsPipeline(const Instance& inst, Scheduler& sched, DescriptorHeap& dh,
                                   const Shader::Profile& prof, const GraphicsPipelineKey& k,
                                   vk::PipelineCache pc,
                                   std::span<const Shader::Info*, MaxShaderStages> st,
                                   std::span<const Shader::RuntimeInfo, MaxShaderStages>,
                                   std::optional<const Shader::Gcn::FetchShaderData> fs,
                                   std::span<const vk::ShaderModule>, SerializationSupport&, bool)
    : Pipeline(inst, sched, dh, prof, pc, false), key(k), fetch_shader(std::move(fs)) {
    for (size_t i = 0; i < st.size() && i < stages.size(); ++i) {
        stages[i] = st[i];
    }
}
GraphicsPipeline::~GraphicsPipeline() = default;

ComputePipeline::ComputePipeline(const Instance& inst, Scheduler& sched, DescriptorHeap& dh,
                                 const Shader::Profile& prof, vk::PipelineCache pc,
                                 ComputePipelineKey ck, const Shader::Info& info, vk::ShaderModule,
                                 SerializationSupport&, bool)
    : Pipeline(inst, sched, dh, prof, pc, true), compute_key(ck) {
    stages[u32(Shader::LogicalStage::Compute)] = &info;
}
ComputePipeline::~ComputePipeline() = default;

vk::ShaderModule CompileSPV(std::span<const u32>, vk::Device) {
    const auto id = g_next_shader_module.fetch_add(1, std::memory_order_relaxed);
    return vk::ShaderModule{reinterpret_cast<VkShaderModule>(id)};
}

void PipelineCache::WarmUp() {}
void RegisterShaderMeta(const Shader::Info&, const std::optional<Shader::Gcn::FetchShaderData>&,
                        const Shader::StageSpecialization&, u64, u64) {}
void RegisterPipelineData(const ComputePipelineKey&, ComputePipeline::SerializationSupport&) {}
void RegisterPipelineData(const GraphicsPipelineKey&, u64,
                          GraphicsPipeline::SerializationSupport&) {}
void RegisterShaderBinary(std::vector<u32>&&, u64, u64) {}

namespace LiverpoolToVK {
vk::Format SurfaceFormat(AmdGpu::DataFormat data_format, AmdGpu::NumberFormat num_format) {
    if (data_format == AmdGpu::DataFormat::Format32_32_32 &&
        num_format == AmdGpu::NumberFormat::Float) {
        return vk::Format::eR32G32B32Sfloat;
    }
    if (data_format == AmdGpu::DataFormat::Format32_32_32_32 &&
        num_format == AmdGpu::NumberFormat::Float) {
        return vk::Format::eR32G32B32A32Sfloat;
    }
    if (data_format == AmdGpu::DataFormat::Format8_8_8_8 &&
        num_format == AmdGpu::NumberFormat::Unorm) {
        return vk::Format::eR8G8B8A8Unorm;
    }
    return vk::Format::eR32G32B32A32Uint;
}
bool IsDualSourceBlendFactor(AmdGpu::BlendControl::BlendFactor) { return false; }
} // namespace LiverpoolToVK
} // namespace Vulkan

// --- Guest Arena Helpers ---
struct ShaderBlob {
    static constexpr size_t CodeWords = 32;
    std::vector<u32> words;
    u64 guest_addr{};
    AmdGpu::BinaryInfo* BinInfo() {
        return reinterpret_cast<AmdGpu::BinaryInfo*>(
            words.data() + words.size() - sizeof(AmdGpu::BinaryInfo) / 4);
    }
};

static u8* g_arena_ptr = nullptr;
static size_t g_arena_size = 0;
static size_t g_arena_cursor = 0;

static u64 AllocArenaAligned(size_t bytes, size_t align = 256) {
    g_arena_cursor = (g_arena_cursor + align - 1) & ~(align - 1);
    assert(g_arena_cursor + bytes <= g_arena_size);
    const u64 addr = reinterpret_cast<uintptr_t>(g_arena_ptr + g_arena_cursor);
    g_arena_cursor += bytes;
    return addr;
}

static u64 MakeShaderInArena(size_t code_words, u64 hash, u32 crc = 0x11223344u) {
    const size_t bi_words = (sizeof(AmdGpu::BinaryInfo) + 3) / 4;
    const u64 addr = AllocArenaAligned((code_words + bi_words) * 4, 256);
    u32* p = T8::GuestCast<u32*>(addr);
    for (size_t i = 0; i < code_words; ++i) {
        p[i] = 0xBF800000u ^ u32(i) ^ u32(hash & 0xFFFFu);
    }
    p[code_words - 1] = 0xBF810000u; // s_endpgm
    auto* bi = reinterpret_cast<AmdGpu::BinaryInfo*>(p + code_words);
    std::memset(bi, 0, sizeof(*bi));
    bi->signature = AmdGpu::BinaryInfo::signature_ref;
    bi->version = 7;
    bi->shader_hash = hash;
    bi->length = u32(code_words * 4);
    bi->crc32 = crc;
    return addr;
}

// Encodes GCN fetch shader: `num_loads` x (s_load_dwordx4 + buffer_load_format_xyzw)
// followed by `s_setpc_b64 s[0:1]` (3 dwords per attribute).
static u64 MakeFetchShaderInArena(u32 num_loads, u32 sgpr_base, u32 base_offset_dw) {
    std::vector<u32> words;
    words.reserve(num_loads * 3 + 2);
    for (u32 i = 0; i < num_loads; ++i) {
        // SMRD: bits[31:27]=11000, op=s_load_dwordx4(2)<<22, imm=1<<8, sdst=(4+i*4)<<15, sbase=(sgpr_base/2)<<9, offset=dw
        const u32 sdst = (4u + (i % 12u) * 4u) & 0x7Fu;
        const u32 sbase = (sgpr_base / 2u) & 0x3Fu;
        const u32 off_dw = (base_offset_dw + i * 4u) & 0xFFu;
        const u32 smrd = (0b11000u << 27) | (2u << 22) | (sdst << 15) | (sbase << 9) | (1u << 8) | off_dw;
        // MUBUF: bits[31:26]=111000 (0x38), op=BUFFER_LOAD_FORMAT_XYZW(3)<<18, srsrc=(sdst/4)<<16, vdata=vgpr<<8
        const u32 srsrc = (sdst / 4u) & 0x1Fu;
        const u32 vdata = (4u + (i % 48u) * 4u) & 0xFFu;
        const u32 mubuf_w0 = (0x38u << 26) | (3u << 18);
        const u32 mubuf_w1 = (srsrc << 16) | (vdata << 8);
        words.push_back(smrd);
        words.push_back(mubuf_w0);
        words.push_back(mubuf_w1);
    }
    // SOP1 s_setpc_b64 s[0:1]: bits[31:23]=101111101, op=s_setpc_b64(32)<<8, sdst=0<<16, ssrc0=0
    words.push_back(0xBE802000u);
    const u64 addr = AllocArenaAligned(words.size() * 4 + 64, 256);
    std::memcpy(T8::GuestCast<void*>(addr), words.data(), words.size() * 4);
    return addr;
}

static AmdGpu::Buffer MakeVBufSharp(u64 base_addr, AmdGpu::DataFormat dfmt,
                                    AmdGpu::NumberFormat nfmt, u32 stride, u32 num_records) {
    AmdGpu::Buffer buf{};
    buf.base_address = base_addr & ((1ULL << 44) - 1);
    buf.stride = stride;
    buf.num_records = num_records;
    buf.data_format = static_cast<u32>(dfmt);
    buf.num_format = static_cast<u32>(nfmt);
    buf.dst_sel_x = 4;
    buf.dst_sel_y = 5;
    buf.dst_sel_z = 6;
    buf.dst_sel_w = 7;
    return buf;
}

static AmdGpu::Image MakeImageSharp(u64 base_addr, AmdGpu::DataFormat dfmt,
                                    AmdGpu::NumberFormat nfmt, AmdGpu::ImageType type) {
    AmdGpu::Image img{};
    img.base_address = static_cast<u32>(base_addr >> 8);
    img.data_format = static_cast<u32>(dfmt);
    img.num_format = static_cast<u32>(nfmt);
    img.type = static_cast<u32>(type);
    img.width = 511;
    img.height = 511;
    img.dst_sel_x = 4;
    img.dst_sel_y = 5;
    img.dst_sel_z = 6;
    img.dst_sel_w = 7;
    return img;
}

static AmdGpu::Sampler MakeSamplerSharp(AmdGpu::Filter xy_filter, AmdGpu::ClampMode clamp) {
    AmdGpu::Sampler smp{};
    smp.xy_mag_filter.Assign(xy_filter);
    smp.xy_min_filter.Assign(xy_filter);
    smp.clamp_x.Assign(clamp);
    smp.clamp_y.Assign(clamp);
    smp.clamp_z.Assign(clamp);
    return smp;
}

static void TestBinaryInfoCache() {
    AmdGpu::InvalidateBinaryInfoCache();
    std::vector<u64> addrs;
    for (int i = 0; i < 70; ++i) {
        addrs.push_back(MakeShaderInArena(16 + (i % 7), 0xAAA00000ULL + i, 0x1000u + i));
    }
    const auto* c0 = T8::GuestCast<const u32*>(addrs[0]);
    const auto* c1 = T8::GuestCast<const u32*>(addrs[1]);
    // Warm up slots
    assert(AmdGpu::SearchBinaryInfo(c0).shader_hash == 0xAAA00000ULL);
    assert(AmdGpu::SearchBinaryInfo(c1).shader_hash == 0xAAA00001ULL);

    {
        ScopedZeroAllocCheck z("SearchBinaryInfo hit");
        for (int i = 0; i < 100; ++i) {
            assert(AmdGpu::SearchBinaryInfo(c0).shader_hash == 0xAAA00000ULL);
            assert(AmdGpu::SearchBinaryInfo(c1).shader_hash == 0xAAA00001ULL);
        }
        // Cache set replacement / pressure (70 > 64) still 0 heap allocs
        for (size_t i = 0; i < addrs.size(); ++i) {
            const auto& bi = AmdGpu::SearchBinaryInfo(T8::GuestCast<const u32*>(addrs[i]));
            assert(bi.shader_hash == 0xAAA00000ULL + i);
        }
    }

    // Mutate code[0], interior mid_word, bininfo.shader_hash, and invalidate -> 0 false hits
    u32* rw0 = T8::GuestCast<u32*>(addrs[0]);
    assert(AmdGpu::SearchBinaryInfo(rw0).shader_hash == 0xAAA00000ULL);
    // Shift binary inside buffer cleanly (new length/hash/code0)
    rw0[0] ^= 0x111u;
    auto* bi0 = reinterpret_cast<AmdGpu::BinaryInfo*>(rw0 + 16);
    bi0->shader_hash = 0xBBBB0001ULL;
    assert(AmdGpu::SearchBinaryInfo(rw0).shader_hash == 0xBBBB0001ULL);

    // Mutate interior word while keeping code[0], code[1] unchanged
    rw0[8] ^= 0x222u;
    bi0->shader_hash = 0xBBBB0002ULL;
    assert(AmdGpu::SearchBinaryInfo(rw0).shader_hash == 0xBBBB0002ULL);

    // Mutate only BinaryInfo hash/crc32 in place
    bi0->shader_hash = 0xBBBB0003ULL;
    bi0->crc32 = 0xDEADBEEFu;
    assert(AmdGpu::SearchBinaryInfo(rw0).shader_hash == 0xBBBB0003ULL);

    AmdGpu::InvalidateBinaryInfoCache();
    bi0->shader_hash = 0xBBBB0004ULL;
    assert(AmdGpu::SearchBinaryInfo(rw0).shader_hash == 0xBBBB0004ULL);
    std::printf("[r1.1-bininfo] PASS allocs=0 zero_false_hits=yes\n");
}

static void TestFetchShaderCache() {
    Shader::Gcn::InvalidateFetchShaderCache();

    // Short fetch shader (<=256B, 3 loads = 40B) and long fetch shader (>256B, 30 loads = 364B exercising XXH3)
    const u64 short_addr = MakeFetchShaderInArena(3, 6, 0);
    const u64 short_addr2 = MakeFetchShaderInArena(4, 6, 0);
    const u64 long_addr = MakeFetchShaderInArena(30, 6, 0);

    std::array<u32, AmdGpu::NUM_USER_DATA> ud{};
    ud[0] = static_cast<u32>(short_addr & 0xFFFFFFFFu);
    ud[1] = static_cast<u32>(short_addr >> 32);

    Shader::Info info{};
    info.stage = Shader::Stage::Vertex;
    info.l_stage = Shader::LogicalStage::Vertex;
    info.has_fetch_shader = true;
    info.fetch_shader_sgpr_base = 0;
    info.user_data = ud;

    const auto fs1 = Shader::Gcn::ParseFetchShader(info);
    assert(fs1.has_value());
    assert(fs1->attributes.size() == 3);

    {
        ScopedZeroAllocCheck z("ParseFetchShader short cache hit");
        for (int i = 0; i < 100; ++i) {
            const auto hit = Shader::Gcn::ParseFetchShader(info);
            assert(hit.has_value() && hit->attributes.size() == 3);
        }
    }

    // Mutate instruction dword in place -> 0 false hits
    u32* short_rw = T8::GuestCast<u32*>(short_addr);
    short_rw[3] = (short_rw[3] & ~0xFFu) | 32u; // attr 1 SMRD dword_offset
    const auto fs_mut_inst = Shader::Gcn::ParseFetchShader(info);
    assert(fs_mut_inst.has_value() && fs_mut_inst->attributes[1].dword_offset == 32u);

    // Mutate guest fetch shader address in user_data -> 0 false hits
    ud[0] = static_cast<u32>(short_addr2 & 0xFFFFFFFFu);
    ud[1] = static_cast<u32>(short_addr2 >> 32);
    const auto fs_new_addr = Shader::Gcn::ParseFetchShader(info);
    assert(fs_new_addr.has_value() && fs_new_addr->attributes.size() == 4);

    // Mutate user_data size (avail_bytes check: too small when sgpr_base == num_ud - 1) -> 0 false hits
    info.user_data = std::span<const u32>(ud.data(), 1);
    const auto fs_small_ud = Shader::Gcn::ParseFetchShader(info);
    assert(!fs_small_ud.has_value());
    info.user_data = ud;

    // Mutate fetch_shader_sgpr_base -> read pointer from ud[2:3]
    ud[2] = static_cast<u32>(short_addr & 0xFFFFFFFFu);
    ud[3] = static_cast<u32>(short_addr >> 32);
    info.fetch_shader_sgpr_base = 2;
    const auto fs_sgpr = Shader::Gcn::ParseFetchShader(info);
    assert(fs_sgpr.has_value() && fs_sgpr->attributes.size() == 3);
    info.fetch_shader_sgpr_base = 0;

    // Long fetch shader (>256B, 30 loads = 364B -> XXH3 fingerprint) -> 0 allocs on hit & detects edit at tail >256B!
    ud[0] = static_cast<u32>(long_addr & 0xFFFFFFFFu);
    ud[1] = static_cast<u32>(long_addr >> 32);
    const auto fs_long = Shader::Gcn::ParseFetchShader(info);
    assert(fs_long.has_value() && fs_long->attributes.size() == 30);
    {
        ScopedZeroAllocCheck z("ParseFetchShader long cache hit");
        for (int i = 0; i < 50; ++i) {
            const auto hit = Shader::Gcn::ParseFetchShader(info);
            assert(hit.has_value() && hit->attributes.size() == 30);
        }
    }
    u32* long_rw = T8::GuestCast<u32*>(long_addr);
    long_rw[84] = (long_rw[84] & ~0xFFu) | 99u; // attr 28 SMRD at byte offset 336 (>256B)
    const auto fs_long_mut = Shader::Gcn::ParseFetchShader(info);
    assert(fs_long_mut.has_value() && fs_long_mut->attributes[28].dword_offset == 99u);

    Shader::Gcn::InvalidateFetchShaderCache();
    const auto fs_reparse = Shader::Gcn::ParseFetchShader(info);
    assert(fs_reparse.has_value() && fs_reparse->attributes.size() == 30);
    std::printf("[r1.1-fetch] PASS allocs=0 zero_false_hits=yes (short+long>256B)\n");
}

static void ConfigureBaselinePipelineState(AmdGpu::Regs& regs, u64 vs_addr, u64 ps_addr,
                                         u64 fs_addr, u64 vbuf_addr, u64 srt_buf_addr) {
    std::memset(&regs, 0, sizeof(regs));
    regs.depth_buffer.z_read_base = 0x200;
    regs.depth_buffer.stencil_read_base = 0x300;
    regs.depth_buffer.z_info.format = AmdGpu::DepthBuffer::ZFormat::Z32Float;
    regs.depth_buffer.stencil_info.format = AmdGpu::DepthBuffer::StencilFormat::Invalid;
    regs.depth_render_override.disable_viewport_clamp = 0;
    regs.clipper_control.clip_space = AmdGpu::ClipSpace::ZeroToW;
    regs.polygon_control.enable_polygon_mode = 0;
    regs.polygon_control.polygon_mode_front = AmdGpu::PolygonMode::Fill;
    regs.primitive_type = AmdGpu::PrimitiveType::TriangleList;
    regs.color_control.mode = AmdGpu::ColorControl::OperationMode::Normal;
    regs.color_control.rop3 = AmdGpu::ColorControl::LogicOp::Copy;
    regs.color_shader_mask.raw = 0xFu;
    regs.color_target_mask.raw = 0xFu;
    regs.color_export_format.raw = 0x4u;
    regs.color_buffers[0].base_address = 0x10000;
    regs.color_buffers[0].info.format = u32(AmdGpu::DataFormat::Format8_8_8_8);
    regs.color_buffers[0].info.number_type = u32(AmdGpu::NumberFormat::Unorm);
    regs.color_buffers[0].info.comp_swap = AmdGpu::ColorBuffer::SwapMode::Standard;
    regs.num_interp = 1;
    regs.ps_inputs[0].input_offset = 0;

    auto& vs = regs.vs_program;
    vs.address = vs_addr >> 8;
    vs.settings.num_user_regs = 16;
    const auto vb0 = MakeVBufSharp(vbuf_addr, AmdGpu::DataFormat::Format32_32_32_32,
                                   AmdGpu::NumberFormat::Float, 16, 1024);
    const auto vb1 = MakeVBufSharp(vbuf_addr + 0x10000, AmdGpu::DataFormat::Format8_8_8_8,
                                   AmdGpu::NumberFormat::Unorm, 4, 1024);
    auto* fs_table = T8::GuestCast<AmdGpu::Buffer*>(vbuf_addr - 0x1000);
    fs_table[0] = vb0;
    fs_table[1] = vb1;
    // VS user_data[0..1] = SRT pointer -> flattened[16..19], user_data[4..5] = fetch shader table ptr, user_data[6..7] = fetch shader ptr
    auto* srt_src = T8::GuestCast<AmdGpu::Buffer*>(srt_buf_addr);
    srt_src[0] = vb0;
    vs.user_data[0] = static_cast<u32>(srt_buf_addr & 0xFFFFFFFFu);
    vs.user_data[1] = static_cast<u32>(srt_buf_addr >> 32);
    const u64 fs_tbl_addr = vbuf_addr - 0x1000;
    vs.user_data[4] = static_cast<u32>(fs_tbl_addr & 0xFFFFFFFFu);
    vs.user_data[5] = static_cast<u32>(fs_tbl_addr >> 32);
    vs.user_data[6] = static_cast<u32>(fs_addr & 0xFFFFFFFFu);
    vs.user_data[7] = static_cast<u32>(fs_addr >> 32);

    auto& ps = regs.ps_program;
    ps.address = ps_addr >> 8;
    ps.settings.num_user_regs = 16;
    const auto cb0 = MakeVBufSharp(vbuf_addr + 0x20000, AmdGpu::DataFormat::Format32_32_32_32,
                                   AmdGpu::NumberFormat::Float, 16, 64);
    const auto tex0 = MakeImageSharp(vbuf_addr + 0x30000, AmdGpu::DataFormat::Format8_8_8_8,
                                     AmdGpu::NumberFormat::Unorm, AmdGpu::ImageType::Color2D);
    const auto smp0 = MakeSamplerSharp(AmdGpu::Filter::Bilinear, AmdGpu::ClampMode::Wrap);
    std::memcpy(&ps.user_data[0], &cb0, sizeof(cb0));
    std::memcpy(&ps.user_data[4], &tex0, sizeof(tex0));
    std::memcpy(&ps.user_data[12], &smp0, sizeof(smp0));
}

static void TestPipelineCache() {
    VULKAN_HPP_DEFAULT_DISPATCHER.vkCreatePipelineCache = DummyCreatePipelineCache;
    VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyPipelineCache = DummyDestroyPipelineCache;
    VULKAN_HPP_DEFAULT_DISPATCHER.vkSetDebugUtilsObjectNameEXT = DummySetDebugUtilsObjectNameEXT;
    VULKAN_HPP_DEFAULT_DISPATCHER.vkDestroyShaderModule = DummyDestroyShaderModule;

    Vulkan::Instance inst(false, false);
    Vulkan::Scheduler sched(inst);
    auto liverpool = std::make_unique<AmdGpu::Liverpool>();

    const u64 vs1_addr = MakeShaderInArena(20, 0x10000001ULL);
    const u64 ps1_addr = MakeShaderInArena(20, 0x20000001ULL);
    const u64 vs2_addr = MakeShaderInArena(20, 0x10000002ULL);
    const u64 fs_addr = MakeFetchShaderInArena(2, 4, 0);
    const u64 scratch_base = AllocArenaAligned(0x80000, 4096);
    const u64 vbuf_addr = scratch_base + 0x2000;
    const u64 srt_buf_addr = scratch_base + 0x4000;
    const u64 srt_buf_addr2 = scratch_base + 0x5000;

    g_recipes.clear();
    g_recipes[0x10000001ULL] = TestShaderRecipe{
        .has_fetch = true,
        .fetch_sgpr_base = 6,
        .has_buffer = true,
        .use_srt = true,
        .srt_prog = {
            u32(Shader::SrtOp::PushPtrUd), 0u,
            u32(Shader::SrtOp::CopyImm), 0u, 16u,
            u32(Shader::SrtOp::CopyImm), 1u, 17u,
            u32(Shader::SrtOp::CopyImm), 2u, 18u,
            u32(Shader::SrtOp::CopyImm), 3u, 19u,
            u32(Shader::SrtOp::PopPtr),
            u32(Shader::SrtOp::End),
        },
    };
    g_recipes[0x20000001ULL] = TestShaderRecipe{
        .has_fetch = false,
        .has_buffer = true,
        .has_image = true,
        .has_sampler = true,
        .use_srt = false,
    };
    g_recipes[0x10000002ULL] = TestShaderRecipe{
        .has_fetch = false,
        .has_buffer = true,
        .use_srt = false,
    };

    ConfigureBaselinePipelineState(liverpool->regs, vs1_addr, ps1_addr, fs_addr, vbuf_addr,
                                   srt_buf_addr);

    Vulkan::PipelineCache pc(inst, sched, liverpool.get());

    // T3a: Cold lookup -> 1 XXH3, 1 fast-path miss, 1 cache miss
    pc.ResetR11Stats();
    const auto* pA0 = pc.GetGraphicsPipeline();
    assert(pA0 != nullptr);
    {
        const auto st = pc.GetR11Stats();
        assert(st.fast_path_misses == 1);
        assert(st.fast_path_hits == 0);
        assert(st.graphics_xxh3_calls == 1);
        assert(st.graphics_cache_misses == 1);
        assert(st.graphics_cache_hits == 0);
    }

    // T3b: Identical repeated draw -> 50x fast-path hit, 0 XXH3, 0 allocs
    pc.ResetR11Stats();
    {
        ScopedZeroAllocCheck z("GetGraphicsPipeline repeat fast-path");
        for (int i = 0; i < 50; ++i) {
            assert(pc.GetGraphicsPipeline() == pA0);
        }
    }
    {
        const auto st = pc.GetR11Stats();
        assert(st.fast_path_hits == 50);
        assert(st.fast_path_misses == 0);
        assert(st.graphics_xxh3_calls == 0);
    }

    // T3c: Changing only base addresses (VB/CB/SRT pointer) hits Tier-2 fast-path with 0 XXH3, 0 allocs
    // AND freshly updates info.user_data & flattened_ud_buf!
    const auto cb_new = MakeVBufSharp(vbuf_addr + 0x24000, AmdGpu::DataFormat::Format32_32_32_32,
                                      AmdGpu::NumberFormat::Float, 16, 64);
    const auto tex_new = MakeImageSharp(vbuf_addr + 0x38000, AmdGpu::DataFormat::Format8_8_8_8,
                                        AmdGpu::NumberFormat::Unorm, AmdGpu::ImageType::Color2D);
    std::memcpy(&liverpool->regs.ps_program.user_data[0], &cb_new, sizeof(cb_new));
    std::memcpy(&liverpool->regs.ps_program.user_data[4], &tex_new, sizeof(tex_new));
    auto* srt2 = T8::GuestCast<AmdGpu::Buffer*>(srt_buf_addr2);
    srt2[0] = MakeVBufSharp(vbuf_addr + 0x1000, AmdGpu::DataFormat::Format32_32_32_32,
                            AmdGpu::NumberFormat::Float, 16, 1024);
    liverpool->regs.vs_program.user_data[0] = static_cast<u32>(srt_buf_addr2 & 0xFFFFFFFFu);
    liverpool->regs.vs_program.user_data[1] = static_cast<u32>(srt_buf_addr2 >> 32);

    pc.ResetR11Stats();
    {
        ScopedZeroAllocCheck z("GetGraphicsPipeline Tier-2 base-addr change fast-path");
        assert(pc.GetGraphicsPipeline() == pA0);
    }
    {
        const auto st = pc.GetR11Stats();
        assert(st.fast_path_hits == 1);
        assert(st.fast_path_misses == 0);
        assert(st.graphics_xxh3_calls == 0);
        // Verify flattened_ud_buf updated on VS and PS!
        const auto& vs_info = pA0->GetStage(Shader::LogicalStage::Vertex);
        const auto& ps_info = pA0->GetStage(Shader::LogicalStage::Fragment);
        assert(vs_info.flattened_ud_buf[16] == static_cast<u32>((vbuf_addr + 0x1000) & 0xFFFFFFFFu));
        assert(ps_info.flattened_ud_buf[0] == static_cast<u32>((vbuf_addr + 0x24000) & 0xFFFFFFFFu));
    }

    // T3d: Switch to pipeline B (miss, 1 XXH3) then switch back to A (map hit, 1 XXH3)
    pc.ResetR11Stats();
    liverpool->regs.vs_program.address = vs2_addr >> 8;
    const auto* pB = pc.GetGraphicsPipeline();
    assert(pB != nullptr && pB != pA0);
    liverpool->regs.vs_program.address = vs1_addr >> 8;
    const auto* pA1 = pc.GetGraphicsPipeline();
    assert(pA1 == pA0);
    {
        const auto st = pc.GetR11Stats();
        assert(st.fast_path_misses == 2);
        assert(st.graphics_xxh3_calls == 2);
        assert(st.graphics_cache_misses == 1);
        assert(st.graphics_cache_hits == 1);
    }

    // T3e: Exact invalidation matrix (0 false hits across 17 state/shader/resource/memory mutations)
    const auto expect_miss_and_restore = [&](const char* name, auto&& mutate) {
        // First ensure fast path is warm on baseline state A
        ConfigureBaselinePipelineState(liverpool->regs, vs1_addr, ps1_addr, fs_addr, vbuf_addr,
                                       srt_buf_addr);
        // Prime baseline hash if needed and force a warm last_graphics hit
        assert(pc.GetGraphicsPipeline() == pA0);
        assert(pc.GetGraphicsPipeline() == pA0);

        pc.ResetR11Stats();
        mutate();
        const auto* res = pc.GetGraphicsPipeline();
        const auto st = pc.GetR11Stats();
        if (st.fast_path_misses != 1 || st.fast_path_hits != 0 || res == nullptr) {
            std::fprintf(stderr, "FAIL invalidation check '%s': hits=%llu misses=%llu\n", name,
                         static_cast<unsigned long long>(st.fast_path_hits),
                         static_cast<unsigned long long>(st.fast_path_misses));
            std::abort();
        }
        // Restore baseline state so subsequent tests start cleanly
        ConfigureBaselinePipelineState(liverpool->regs, vs1_addr, ps1_addr, fs_addr, vbuf_addr,
                                       srt_buf_addr);
        if (auto* bi_vs = reinterpret_cast<AmdGpu::BinaryInfo*>(T8::GuestCast<u32*>(vs1_addr) + 20)) {
            bi_vs->shader_hash = 0x10000001ULL;
        }
        AmdGpu::InvalidateBinaryInfoCache();
        Shader::Gcn::InvalidateFetchShaderCache();
    };

    expect_miss_and_restore("depth z_format", [&] {
        liverpool->regs.depth_buffer.z_info.format = AmdGpu::DepthBuffer::ZFormat::Invalid;
    });
    expect_miss_and_restore("depth stencil_format", [&] {
        liverpool->regs.depth_buffer.stencil_info.format =
            AmdGpu::DepthBuffer::StencilFormat::Stencil8;
    });
    expect_miss_and_restore("color_buffer format", [&] {
        liverpool->regs.color_buffers[0].info.format =
            u32(AmdGpu::DataFormat::Format16_16_16_16);
    });
    expect_miss_and_restore("color_buffer comp_swap", [&] {
        liverpool->regs.color_buffers[0].info.comp_swap = AmdGpu::ColorBuffer::SwapMode::Alternate;
    });
    expect_miss_and_restore("blend_control enable", [&] {
        liverpool->regs.blend_control[0].enable = 1;
        liverpool->regs.blend_control[0].color_src_factor =
            AmdGpu::BlendControl::BlendFactor::SrcAlpha;
    });
    expect_miss_and_restore("color_target_mask", [&] {
        liverpool->regs.color_target_mask.raw = 0x7u;
    });
    expect_miss_and_restore("primitive_type", [&] {
        liverpool->regs.primitive_type = AmdGpu::PrimitiveType::TriangleStrip;
    });
    expect_miss_and_restore("polygon_control poly_mode", [&] {
        liverpool->regs.polygon_control.enable_polygon_mode = 1;
        liverpool->regs.polygon_control.polygon_mode_front = AmdGpu::PolygonMode::Line;
    });
    expect_miss_and_restore("clipper_control clip_space", [&] {
        liverpool->regs.clipper_control.clip_space = AmdGpu::ClipSpace::MinusWToW;
    });
    expect_miss_and_restore("stage_enable", [&] {
        // Enable PS disabled vs null check, or change vs_program vs step rate: toggle clip distance
        liverpool->regs.vgt_instance_step_rate_0 = 2;
    });
    expect_miss_and_restore("ps num_interp", [&] {
        liverpool->regs.num_interp = 2;
    });
    expect_miss_and_restore("vs program address", [&] {
        liverpool->regs.vs_program.address = vs2_addr >> 8;
    });
    expect_miss_and_restore("ps settings num_user_regs", [&] {
        liverpool->regs.ps_program.settings.num_user_regs = 15;
    });
    expect_miss_and_restore("vs BinaryInfo hash in memory", [&] {
        auto* bi = reinterpret_cast<AmdGpu::BinaryInfo*>(T8::GuestCast<u32*>(vs1_addr) + 20);
        g_recipes[0x10000099ULL] = g_recipes[0x10000001ULL];
        bi->shader_hash = 0x10000099ULL;
    });
    expect_miss_and_restore("fetch-shader vbuf format", [&] {
        auto* fs_tbl = T8::GuestCast<AmdGpu::Buffer*>(vbuf_addr - 0x1000);
        fs_tbl[0] = MakeVBufSharp(vbuf_addr, AmdGpu::DataFormat::Format32_32_32,
                                  AmdGpu::NumberFormat::Float, 12, 1024);
        // Restoring fs_tbl[0] below manually after return; reset it cleanly on next iteration via MakeVBufSharp in ConfigureBaseline
    });
    expect_miss_and_restore("SRT buffer stride/format mismatch", [&] {
        auto* srt = T8::GuestCast<AmdGpu::Buffer*>(srt_buf_addr);
        srt[0].stride = 32;
        srt[0].data_format = u32(AmdGpu::DataFormat::Format16_16);
    });
    expect_miss_and_restore("PS image uint/type", [&] {
        const auto tex_diff = MakeImageSharp(vbuf_addr + 0x30000, AmdGpu::DataFormat::Format32,
                                             AmdGpu::NumberFormat::Uint, AmdGpu::ImageType::Color2D);
        std::memcpy(&liverpool->regs.ps_program.user_data[4], &tex_diff, sizeof(tex_diff));
    });
    expect_miss_and_restore("PS sampler force_unnormalized", [&] {
        auto smp_diff = MakeSamplerSharp(AmdGpu::Filter::Point, AmdGpu::ClampMode::Mirror);
        smp_diff.force_unnormalized.Assign(1ULL);
        std::memcpy(&liverpool->regs.ps_program.user_data[12], &smp_diff, sizeof(smp_diff));
    });
    expect_miss_and_restore("PipelineCache::InvalidateMemory", [&] {
        pc.InvalidateMemory(vs1_addr, 4096);
    });

    std::printf("[r1.1-vkpc] PASS 1xxh3=yes fast_path_allocs=0 invalidations=19/19\n");
}

int main() {
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::setvbuf(stderr, nullptr, _IONBF, 0);
    std::set_terminate([]() { PrintBtAndAbort("std::terminate"); });
    std::signal(SIGABRT, [](int) { PrintBtAndAbort("SIGABRT"); });
    struct sigaction sa{};
    sa.sa_sigaction = SigSegvHandler;
    sa.sa_flags = SA_SIGINFO;
    sigemptyset(&sa.sa_mask);
    ::sigaction(SIGSEGV, &sa, nullptr);
    g_arena_size = 2 * 1024 * 1024;
    void* mapped_mem = ::mmap(reinterpret_cast<void*>(0x1000000000ULL), g_arena_size,
                              PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE,
                              -1, 0);
    if (mapped_mem == MAP_FAILED) {
        mapped_mem = ::mmap(nullptr, g_arena_size, PROT_READ | PROT_WRITE,
                            MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    }
    assert(mapped_mem != MAP_FAILED);
    g_arena_ptr = static_cast<u8*>(mapped_mem);
    // T8::GuestCast identity-maps host pointers when guest_base == nullptr
    T8::guest_base = nullptr;
    T8::guest_size = 0;
    const u64 arena_start = reinterpret_cast<uintptr_t>(g_arena_ptr);
    T8::mapped.push_back({arena_start, arena_start + g_arena_size});

    TestBinaryInfoCache();
    TestFetchShaderCache();
    TestPipelineCache();
    ::munmap(g_arena_ptr, g_arena_size);
    return 0;
}
'''


def host_common_flags(shim: Path):
    return [
        '-std=gnu++23', '-O2', '-g', '-fno-omit-frame-pointer', '-DNDEBUG', '-DME1_PC_PIPELINE_CACHE_OVERLAY=1',
        '-DFMT_HEADER_ONLY', '-DSPDLOG_HEADER_ONLY', '-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0',
        '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0', '-DXBYAK_DONT_USE_MMAP',
        '-DBOOST_PLATFORM_CONFIG="boost/config/user.hpp"',
        '-Wno-attributes', '-Wno-deprecated-declarations',
        '-I' + str(shim),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '01'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '02'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '03'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '04'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '05'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '06'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '08'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '09'),
        '-I' + str(BASE_INC),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'vulkan-headers' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'spdlog' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'fmt' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'magic_enum' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'robin-map' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'tracy' / 'public'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'half' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'align' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'range' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'optional' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'utility' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'tuple' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'iterator' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'vma' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'sirit' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'sirit' / 'externals' / 'SPIRV-Headers' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'xxhash'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'glslang' / 'glslang' / '..'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'generated' / 'include'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'generated' / 'glslang-build'),
        '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'miniz'),
        '-I' + str(ROOT / 'runtime' / 'switch' / 'source'),
        '-I' + str(ROOT / 'renderer' / 'switch_videocore' / 'diagnostics'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '00'),
        '-I' + str(ROOT / 'renderer' / 'base133' / 'layers' / '07'),
        '-include', str(shim / 'core' / 'memory.h'),
    ]


def write_host_shims(shim: Path):
    (shim / 'core' / 'libraries' / 'kernel').mkdir(parents=True, exist_ok=True)
    (shim / 'core' / 'libraries' / 'kernel' / 'process.h').write_text('#pragma once\n')
    (shim / 'core' / 'debug_state.h').write_text('''#pragma once
#include <atomic>
struct T8DebugState {
    std::atomic<unsigned> draws{}, dispatches{}, flips{};
    void IncDrawCall(){++draws;}
    void IncDispatch(){++dispatches;}
    void IncFlipFrameNum(){++flips;}
    bool DumpingCurrentReg() const { return false; }
    template<class... T> void PushRegsDump(T&&...) {}
    template<class... T> void PushRegsDumpCompute(T&&...) {}
    template<class... T> void CollectShader(T&&...) {}
};
inline T8DebugState DebugState;
''')
    (shim / 'core' / 'emulator_settings.h').write_text('''#pragma once
#include <string_view>
enum GpuReadbacksMode{Disabled,Relaxed,Precise};
struct T8Settings {
    int GetGpuId()const{return 0;}
    std::string_view GetPresentMode()const{return "Fifo";}
    int GetRcasAttenuation()const{return 0;}
    GpuReadbacksMode GetReadbacksMode()const{return Disabled;}
    bool IsCopyGpuBuffers()const{return true;}
    bool IsDirectMemoryAccessEnabled()const{return false;}
    bool IsDumpShaders()const{return false;}
    bool IsFsrEnabled()const{return false;}
    bool IsHdrAllowed()const{return false;}
    bool IsNullGPU()const{return false;}
    bool IsPatchShaders()const{return false;}
    bool IsPipelineCacheArchived()const{return false;}
    bool IsPipelineCacheEnabled()const{return true;}
    bool IsRcasEnabled()const{return false;}
    bool IsReadbackLinearImagesEnabled()const{return false;}
    bool IsRenderdocEnabled()const{return false;}
    bool IsShaderCollect()const{return false;}
    bool IsVkCrashDiagnosticEnabled()const{return false;}
    bool IsVkGuestMarkersEnabled()const{return false;}
    bool IsVkHostMarkersEnabled()const{return false;}
    bool IsVkValidationCoreEnabled()const{return false;}
    bool IsVkValidationEnabled()const{return false;}
    bool IsVkValidationGpuEnabled()const{return false;}
    bool IsVkValidationSyncEnabled()const{return false;}
};
inline const T8Settings EmulatorSettings{};
''')
    (shim / 'core' / 'memory.h').write_text('''#pragma once
#include "common/types.h"
#include <algorithm>
#include <cstring>
#include <vector>
namespace T8 {
struct Range { uint64_t begin, end; };
inline unsigned char* guest_base{};
inline uint64_t guest_size{};
inline std::vector<Range> mapped;
template<class T> inline T GuestCast(uint64_t a) {
    if constexpr (std::is_pointer_v<T>) {
        if (!a) return nullptr;
        if (guest_base && a < guest_size) return reinterpret_cast<T>(guest_base + a);
        return reinterpret_cast<T>(static_cast<uintptr_t>(a));
    } else return static_cast<T>(a);
}
inline unsigned char* GuestToHost(uint64_t a, uint64_t n = 1) {
    if (!guest_base || a > guest_size || n > guest_size - a) return reinterpret_cast<unsigned char*>(static_cast<uintptr_t>(a));
    return guest_base + a;
}
}
namespace Vulkan { class Rasterizer; }
namespace Core {
class MemoryManager {
    Vulkan::Rasterizer* rasterizer{};
public:
    static MemoryManager* Instance() { static MemoryManager m; return &m; }
    void SetRasterizer(Vulkan::Rasterizer* r) { rasterizer = r; }
    static constexpr VAddr ManagedMinimum = 0x400000;
    bool IsValidMapping(VAddr a, u64 n = 0) {
        if (a < ManagedMinimum) return false;
        const u64 sz = n ? n : 1;
        for (auto r : T8::mapped) if (r.begin <= a && a + sz <= r.end) return true;
        return false;
    }
    bool IsValidGpuMapping(VAddr a, u64 n) { return IsValidMapping(a, n); }
    u64 ClampRangeSize(VAddr a, u64 n) {
        if (a < ManagedMinimum) return 0;
        for (auto r : T8::mapped) if (r.begin <= a && a < r.end) return std::min(n, r.end - a);
        return 0;
    }
    void CopySparseMemory(VAddr source, u8* dest, u64 size) {
        std::memset(dest, 0, size);
        for (auto r : T8::mapped) {
            const auto lo = std::max({source, r.begin, u64(ManagedMinimum)}), hi = std::min(source + size, r.end);
            if (lo < hi) std::memcpy(dest + lo - source, T8::GuestToHost(lo, hi - lo), hi - lo);
        }
    }
};
using Memory = MemoryManager;
}
''')


def run_cpprof_tests(tmpdir: Path):
    src = tmpdir / 'test_cpprof.cpp'
    src.write_text(CP_PROF_TEST_CPP)
    for val, label in [(0, 'off'), (1, 'on')]:
        exe = tmpdir / f'test_cpprof_{label}'
        subprocess.run([
            'g++', '-O2', '-std=gnu++23', '-Wall', '-Wextra', '-Werror',
            f'-DT8_CP_PROF_DEFAULT={val}',
            f'-I{BASE_INC}', str(src), '-o', str(exe),
            '-lpthread', '-Wl,--wrap=malloc', '-Wl,--wrap=calloc', '-Wl,--wrap=realloc',
        ], check=True)
        out = subprocess.check_output([str(exe)], text=True).strip()
        print(out, flush=True)


def run_r11_tests(tmpdir: Path):
    shim = tmpdir / 'shim'
    write_host_shims(shim)
    flags = host_common_flags(shim)

    xxh_c = tmpdir / 'xxhash_impl.c'
    xxh_c.write_text('#define XXH_STATIC_LINKING_ONLY\n#define XXH_IMPLEMENTATION\n#include "xxhash.h"\n')
    xxh_o = tmpdir / 'xxhash_impl.o'
    test_src = tmpdir / 'test_r11.cpp'
    test_src.write_text(R11_TEST_CPP)
    test_o = tmpdir / 'test_r11.o'

    spd_flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG', '-DFMT_HEADER_ONLY', '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
        f'-I{ROOT / "third_party" / "noncorpus" / "spdlog" / "include"}',
        f'-I{ROOT / "third_party" / "noncorpus" / "fmt" / "include"}',
        '-w',
    ]
    spd_srcs = [
        'common.cpp', 'logger.cpp', 'pattern_formatter.cpp', 'spdlog.cpp',
        'details/err_helper.cpp', 'details/log_msg.cpp', 'details/os_filesystem.cpp',
        'details/os_unix.cpp', 'details/file_helper.cpp', 'sinks/base_sink.cpp',
        'sinks/ansicolor_sink.cpp',
    ]
    spd_objs = []
    jobs = [
        (['gcc', '-O2', '-c', '-I' + str(ROOT / 'third_party' / 'noncorpus' / 'headers' / 'xxhash'),
          str(xxh_c), '-o', str(xxh_o)]),
        (['g++', *flags, '-w', '-c',
          str(ROOT / 'renderer' / 'base133' / 'base' / 'shader_recompiler' / 'frontend' / 'decode.cpp'),
          '-o', str(tmpdir / 'decode.o')]),
        (['g++', *flags, '-w', '-c',
          str(ROOT / 'renderer' / 'base133' / 'base' / 'shader_recompiler' / 'frontend' / 'format.cpp'),
          '-o', str(tmpdir / 'format.o')]),
        (['g++', *flags, '-w', '-c',
          str(ROOT / 'renderer' / 'base133' / 'base' / 'shader_recompiler' / 'frontend' / 'fetch_shader.cpp'),
          '-o', str(tmpdir / 'fetch_shader.o')]),
        (['g++', *flags, '-w', '-c',
          str(ROOT / 'renderer' / 'base133' / 'base' / 'video_core' / 'renderer_vulkan' / 'vk_pipeline_cache.cpp'),
          '-o', str(tmpdir / 'vk_pipeline_cache.o')]),
        (['g++', *flags, '-Wall', '-Wextra', '-Wno-unused-parameter', '-Wno-sign-compare',
          '-Wno-class-memaccess', '-Wno-reorder', '-Wno-parentheses', '-Wno-missing-field-initializers',
          '-Wno-unknown-pragmas', '-Wno-unused-value',
          '-Werror', '-c', str(test_src), '-o', str(test_o)]),
    ]
    for s in spd_srcs:
        obj = tmpdir / ('spd_' + s.replace('/', '_') + '.o')
        spd_objs.append(str(obj))
        jobs.append(['g++', *spd_flags, '-c',
                     str(ROOT / 'third_party' / 'noncorpus' / 'spdlog' / 'src' / s), '-o', str(obj)])

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda cmd: subprocess.run(cmd, check=True), jobs))

    objs = [
        str(xxh_o),
        str(tmpdir / 'decode.o'),
        str(tmpdir / 'format.o'),
        str(tmpdir / 'fetch_shader.o'),
        str(tmpdir / 'vk_pipeline_cache.o'),
        *spd_objs,
    ]

    exe = tmpdir / 'test_r11'
    subprocess.run([
        'g++', '-rdynamic', str(test_o), *objs, '-o', str(exe),
        '-lpthread', '-ldl', '-Wl,--wrap=malloc', '-Wl,--wrap=calloc', '-Wl,--wrap=realloc',
    ], check=True)
    res = subprocess.run([str(exe)], text=True, capture_output=True)
    for line in res.stdout.splitlines():
        print(line, flush=True)
    if res.stderr:
        sys.stderr.write(res.stderr)
        import re
        offs = re.findall(r'\(\+0x([0-9a-fA-F]+)\)', res.stderr)
        if offs:
            a2l = subprocess.run(['addr2line', '-e', str(exe), '-f', '-C', '-i', *offs],
                                 text=True, capture_output=True)
            sys.stderr.write('ADDR2LINE:\n' + a2l.stdout)
        sys.stderr.flush()
    if res.returncode != 0:
        raise RuntimeError(f'test_r11 exited with code {res.returncode}')


def run_aarch64_checks(tmpdir: Path, full: bool):
    tc = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
    libounce = Path('/opt/devkitpro/libounce/include')
    if not Path(tc + 'g++').exists() or not libounce.exists():
        print('[aarch64] SKIP (devkitA64 not found)')
        return
    # Fast codegen sanity for t8_cp_scope_prof.h (OFF & ON with -Wall -Wextra -Werror)
    src = tmpdir / 'a64_cp.cpp'
    src.write_text(
        '#define T8_CP_PROF_DEFINE_STATE\n'
        '#include "t8_cp_scope_prof.h"\n'
        'extern "C" void mark_cb() { T8::CpProf::Reset(); }\n'
        'extern "C" void hot_cb() { T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline); T8::CpProf::RecordDraw(); }\n'
    )
    for val in (0, 1):
        obj = tmpdir / f'a64_cp_{val}.o'
        subprocess.run([
            tc + 'g++', '-O2', '-std=gnu++23', '-Wall', '-Wextra', '-Werror',
            '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-D__SWITCH__', '-D__SWITCH2__',
            f'-DT8_CP_PROF_DEFAULT={val}',
            f'-I{BASE_INC}', f'-isystem{libounce}',
            '-c', str(src), '-o', str(obj),
        ], check=True)
    print('[aarch64-cp-prof] PASS (-DT8_CP_PROF_DEFAULT=0 and 1 cleanly compiled with -Werror)', flush=True)

    if not full:
        return
    S = str(ROOT)
    flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG', '-D__SWITCH__', '-D__SWITCH2__',
        '-DFMT_HEADER_ONLY', '-DSPDLOG_HEADER_ONLY', '-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0',
        '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
        '-DT577_ENABLE=1', '-DT3367_BLACKBOX_GUARD=1', '-DR0V3_SOURCE_COMMIT="t3916test"',
        '-DLIFT_T73_SIX_CORE', '-DLIFT_SYNC_CHECKS',
        '-DT292_BUFFER_GC=1', '-DT292_BUDGET_MIB=0', '-DME1_HOST_IMPORT_BUFFERS=1', '-DXBYAK_DONT_USE_MMAP',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-mno-outline-atomics', '-Wno-attributes',
        '-I' + S + '/renderer/base133/layers/01', '-I' + S + '/renderer/base133/layers/02',
        '-I' + S + '/renderer/base133/layers/03', '-I' + S + '/renderer/base133/layers/04',
        '-I' + S + '/renderer/base133/layers/05', '-I' + S + '/renderer/base133/layers/06',
        '-I' + S + '/renderer/base133/layers/08', '-I' + S + '/renderer/base133/layers/09',
        '-I' + S + '/renderer/base133/base',
        '-I' + S + '/third_party/noncorpus/headers/vulkan-headers/include',
        '-I' + S + '/third_party/noncorpus/spdlog/include',
        '-I' + S + '/third_party/noncorpus/fmt/include',
        '-I' + S + '/third_party/noncorpus/headers/magic_enum/include',
        '-I' + S + '/third_party/noncorpus/headers/robin-map/include',
        '-I' + S + '/third_party/noncorpus/headers/tracy/public',
        '-I' + S + '/third_party/noncorpus/headers/half/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/align/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/range/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/optional/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/utility/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/tuple/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/iterator/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost',
        '-I' + S + '/third_party/noncorpus/headers/vma/include',
        '-I' + S + '/third_party/noncorpus/sirit/include',
        '-I' + S + '/third_party/noncorpus/sirit/externals/SPIRV-Headers/include',
        '-I' + S + '/third_party/noncorpus/headers/xxhash',
        '-I' + S + '/third_party/noncorpus/glslang/glslang/..',
        '-I' + S + '/third_party/noncorpus/generated/include',
        '-I' + S + '/third_party/noncorpus/generated/glslang-build',
        '-I' + S + '/third_party/noncorpus/miniz',
        '-I/opt/devkitpro/libounce/include',
        '-I/opt/devkitpro/libnx/include',
        '-I/opt/devkitpro/portlibs/switch2/include',
        '-I' + S + '/runtime/switch/source',
        '-I' + S + '/renderer/switch_videocore/diagnostics',
        '-I' + S + '/renderer/base133/layers/00',
        '-I' + S + '/renderer/base133/layers/07',
        '-include', S + '/renderer/base133/layers/02/t8_guest_memory.h',
    ]
    tus = [
        ('a64_fetch.o', S + '/renderer/base133/base/shader_recompiler/frontend/fetch_shader.cpp', []),
        ('a64_vkpc.o', S + '/renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_cache.cpp', []),
        ('a64_rast.o', S + '/renderer/base133/layers/01/vk_rasterizer.cpp', []),
        ('a64_back_off.o', S + '/renderer/base133/layers/01/backend.cpp', ['-DT8_CP_PROF_DEFAULT=0']),
        ('a64_back_on.o', S + '/renderer/base133/layers/01/backend.cpp', ['-DT8_CP_PROF_DEFAULT=1']),
    ]
    for oname, src_f, extra in tus:
        subprocess.run([tc + 'g++', *flags, *extra, '-c', src_f, '-o', str(tmpdir / oname)], check=True)
        print(f'[aarch64-tu] PASS {oname}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aarch64-full', action='store_true',
                    help='Also cross-compile all modified base133 AArch64 translation units')
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        tmpdir = Path(d)
        run_cpprof_tests(tmpdir)
        run_r11_tests(tmpdir)
        run_aarch64_checks(tmpdir, args.aarch64_full)


if __name__ == '__main__':
    main()
