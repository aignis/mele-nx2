#!/usr/bin/env python3
"""Host (ext4) + optional AArch64 single-TU verification for T3972 PipelineCache fast-path."""
import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[1]

TEST_CPP = r'''
#include <array>
#include <atomic>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <memory>
#include <span>
#include <string>
#include <string_view>
#include <thread>
#include <unordered_map>
#include <vector>

#include <sys/mman.h>
#include <unistd.h>
#include <xxhash.h>

#include "common/arch.h"
#include "common/assert.h"
#include "common/hash.h"
#include "common/io_file.h"
#include "common/logging/log.h"
#include "common/path_util.h"
#include "common/thread.h"
#include "common/types.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/frontend/decode.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/profile.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/runtime_info.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/amdgpu/regs.h"
#include "video_core/amdgpu/regs_shader.h"
#include "video_core/amdgpu/resource.h"
#include "video_core/cache_storage.h"
#include "video_core/renderer_vulkan/liverpool_to_vk.h"
#include "video_core/renderer_vulkan/vk_graphics_pipeline.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_pipeline_cache.h"
#include "video_core/renderer_vulkan/vk_pipeline_serialization.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

static u32 RegWord(const AmdGpu::Regs& r, const void* field) {
    return static_cast<u32>(
        (reinterpret_cast<const u8*>(field) - reinterpret_cast<const u8*>(&r)) / sizeof(u32));
}

#define CTX_OFF(field)                                                                             \
    (RegWord(liverpool->regs, &liverpool->regs.field) - AmdGpu::Regs::ContextRegWordOffset)
#define SH_OFF(field)                                                                              \
    (RegWord(liverpool->regs, &liverpool->regs.field) - AmdGpu::Regs::ShRegWordOffset)
#define UCFG_OFF(field)                                                                            \
    (RegWord(liverpool->regs, &liverpool->regs.field) - AmdGpu::Regs::UconfigRegWordOffset)

#undef assert
#define assert(expr)                                                                               \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            std::fprintf(stderr, "ASSERT FAIL line %d: %s\n", __LINE__, #expr);                    \
            std::abort();                                                                          \
        }                                                                                          \
    } while (0)

#include <spdlog/sinks/null_sink.h>

// Track heap allocations + shader translation + pipeline creation invocations.
static std::atomic<uint64_t> g_alloc_calls{0};
static std::atomic<bool> g_track_alloc{false};
static std::atomic<uint64_t> g_translate_calls{0};
static std::atomic<uint64_t> g_pipeline_ctor_calls{0};

struct ScopedZeroAllocAndColdWorkCheck {
    const char* label;
    uint64_t translate_before;
    uint64_t ctor_before;
    explicit ScopedZeroAllocAndColdWorkCheck(const char* lbl)
        : label(lbl),
          translate_before(g_translate_calls.load(std::memory_order_relaxed)),
          ctor_before(g_pipeline_ctor_calls.load(std::memory_order_relaxed)) {
        g_alloc_calls.store(0, std::memory_order_release);
        g_track_alloc.store(true, std::memory_order_release);
    }
    ~ScopedZeroAllocAndColdWorkCheck() {
        g_track_alloc.store(false, std::memory_order_release);
        const uint64_t allocs = g_alloc_calls.load(std::memory_order_acquire);
        const uint64_t translates =
            g_translate_calls.load(std::memory_order_relaxed) - translate_before;
        const uint64_t ctors =
            g_pipeline_ctor_calls.load(std::memory_order_relaxed) - ctor_before;
        if (allocs != 0 || translates != 0 || ctors != 0) {
            std::fprintf(stderr,
                         "FAIL %s: allocs=%llu translates=%llu ctors=%llu (expected all 0)\n",
                         label, static_cast<unsigned long long>(allocs),
                         static_cast<unsigned long long>(translates),
                         static_cast<unsigned long long>(ctors));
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

[[noreturn]] void unreachable_impl() {
    std::fprintf(stderr, "unreachable_impl\n");
    std::abort();
}
void assert_fail_impl() {
    std::fprintf(stderr, "assert_fail_impl\n");
    std::abort();
}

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
std::string GetCurrentThreadName() { return "t3972-cp"; }
} // namespace Common

namespace Common::FS {
const std::filesystem::path& GetUserPath(PathType) {
    static const std::filesystem::path kDir{"/tmp/t3972_user"};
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
std::vector<u32> EmitSPIRV(const Profile&, const RuntimeInfo&, const IR::Program& prog,
                           Bindings& bnd) {
    prog.info.AddBindings(bnd);
    return {0x07230203u, 0x00010600u, 0u, 1u, 0u};
}
} // namespace Shader::Backend::SPIRV

namespace Shader {
IR::Program TranslateProgram(const std::span<const u32>&, Pools&, Info& info, RuntimeInfo&,
                               const Profile&) {
    g_translate_calls.fetch_add(1, std::memory_order_relaxed);
    info.RefreshFlatBuf();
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

// Mirror exact BeginRendering / EndRendering generation tracking from layers/10/vk_scheduler.cpp.
void Scheduler::BeginRendering(const RenderState& new_state) {
    if (is_rendering && render_state == new_state) {
        return;
    }
    EndRendering();
    render_state = new_state;
    is_rendering = true;
    ++render_pass_gen;
}

void Scheduler::EndRendering() {
    if (!is_rendering) {
        return;
    }
    is_rendering = false;
    ++render_pass_gen;
}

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
    g_pipeline_ctor_calls.fetch_add(1, std::memory_order_relaxed);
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

static void ConfigureBaselineRegs(AmdGpu::Regs& r, u64 vs_addr, u64 ps_addr) {
    std::memset(&r, 0, sizeof(r));
    r.stage_enable.raw = AmdGpu::ShaderStageEnable::VgtStages(0u);
    r.primitive_type = AmdGpu::PrimitiveType::TriangleList;
    r.vs_program.address = vs_addr >> 8;
    r.ps_program.address = ps_addr >> 8;
    r.ps_program.settings.num_user_regs = 0;
    r.vs_program.settings.num_user_regs = 0;
    r.color_buffers[0].info.format = u32(AmdGpu::DataFormat::Format8_8_8_8);
    r.color_buffers[0].info.number_type = u32(AmdGpu::NumberFormat::Unorm);
    r.color_buffers[0].info.comp_swap = AmdGpu::ColorBuffer::SwapMode::Standard;
    r.color_target_mask.raw = 0xFu;
    r.color_shader_mask.raw = 0xFu;
    r.color_export_format.raw = 0x4u;
    r.depth_buffer.z_info.format = AmdGpu::DepthBuffer::ZFormat::Z32Float;
    r.viewports[0].xscale = 640.0f;
    r.viewports[0].yscale = -360.0f;
    r.viewports[0].zscale = 1.0f;
    r.viewport_scissors[0].bottom_right_x = 1280;
    r.viewport_scissors[0].bottom_right_y = 720;
    r.screen_scissor.bottom_right_x = 1280;
    r.screen_scissor.bottom_right_y = 720;
}

int main() {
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
    T8::guest_base = nullptr;
    T8::guest_size = 0;
    const u64 arena_start = reinterpret_cast<uintptr_t>(g_arena_ptr);
    T8::mapped.push_back({arena_start, arena_start + g_arena_size});

    vk::detail::defaultDispatchLoaderDynamic.vkCreatePipelineCache = &DummyCreatePipelineCache;
    vk::detail::defaultDispatchLoaderDynamic.vkDestroyPipelineCache = &DummyDestroyPipelineCache;
    vk::detail::defaultDispatchLoaderDynamic.vkSetDebugUtilsObjectNameEXT =
        &DummySetDebugUtilsObjectNameEXT;
    vk::detail::defaultDispatchLoaderDynamic.vkDestroyShaderModule = &DummyDestroyShaderModule;

    Vulkan::Instance inst(false, false);
    Vulkan::Scheduler sched(inst);
    auto liverpool = std::make_unique<AmdGpu::Liverpool>();

    const u64 vs1_addr = MakeShaderInArena(20, 0xA0000001ULL, 0x11111111u);
    const u64 vs2_addr = MakeShaderInArena(20, 0xA0000002ULL, 0x22222222u);
    const u64 ps1_addr = MakeShaderInArena(20, 0xB0000001ULL, 0x33333333u);
    const u64 ps2_addr = MakeShaderInArena(20, 0xB0000002ULL, 0x44444444u);

    ConfigureBaselineRegs(liverpool->regs, vs1_addr, ps1_addr);

    Vulkan::RenderState rp1{};
    rp1.width = 1280;
    rp1.height = 720;
    rp1.num_layers = 1;
    rp1.num_color_attachments = 1;
    sched.BeginRendering(rp1);

    Vulkan::PipelineCache pc(inst, sched, liverpool.get());

    // 1. Cold draw populates cached_graphics (1 miss, 0 hits, translates VS+PS, 1 pipeline ctor).
    g_translate_calls.store(0, std::memory_order_relaxed);
    g_pipeline_ctor_calls.store(0, std::memory_order_relaxed);
    const auto* pA = pc.GetGraphicsPipeline();
    assert(pA != nullptr);
    {
        const auto st = pc.GetGraphicsCacheStats();
        const auto& cached = pc.GetCachedGraphicsState();
        assert(st.misses == 1);
        assert(st.hits == 0);
        assert(cached.valid);
        assert(cached.pipeline == pA);
        assert(cached.stages[u32(Shader::LogicalStage::Vertex)] ==
               &pA->GetStage(Shader::LogicalStage::Vertex));
        assert(cached.stages[u32(Shader::LogicalStage::Fragment)] ==
               &pA->GetStage(Shader::LogicalStage::Fragment));
        assert(g_translate_calls.load(std::memory_order_relaxed) == 2);
        assert(g_pipeline_ctor_calls.load(std::memory_order_relaxed) == 1);
    }

    // 2. Repeated draws must hit O(1) without RefreshGraphicsKey/Stages/GetProgram/allocs.
    {
        ScopedZeroAllocAndColdWorkCheck guard("50x repeated identical draws");
        for (int i = 0; i < 50; ++i) {
            assert(pc.GetGraphicsPipeline() == pA);
        }
    }
    {
        const auto st = pc.GetGraphicsCacheStats();
        assert(st.misses == 1);
        assert(st.hits == 50);
    }

    // 3. Proof that RefreshGraphicsStages/RefreshGraphicsKey were truly skipped on cache hit:
    //    if regs.vs_program.address changes WITHOUT notifying PM4 dirty gen, cache still returns pA
    //    without translating vs2 or building a second pipeline (proving stages/key skipped).
    {
        const u64 saved_addr = liverpool->regs.vs_program.address;
        liverpool->regs.vs_program.address = vs2_addr >> 8;
        {
            ScopedZeroAllocAndColdWorkCheck guard("skip stages/key proof");
            assert(pc.GetGraphicsPipeline() == pA);
        }
        assert(pc.GetGraphicsCacheStats().hits == 51);
        assert(pc.GetGraphicsCacheStats().misses == 1);
        liverpool->regs.vs_program.address = saved_addr;
    }

    // 4. Non-pipeline / dynamic-only PM4 writes and BeginRendering(same_state) MUST NOT invalidate.
    {
        const u64 gen_before = liverpool->GetGraphicsPipelineGen();
        const u64 rp_before = sched.GetRenderPassGeneration();

        // Dynamic context regs (blend_constants, stencil_control, depth_bounds, line_control, poly_offset, index_offset)
        liverpool->OnPm4SetContextReg(CTX_OFF(blend_constants), 4);
        liverpool->OnPm4SetContextReg(CTX_OFF(stencil_control), 3);
        liverpool->OnPm4SetContextReg(CTX_OFF(depth_bounds_min), 2);
        liverpool->OnPm4SetContextReg(CTX_OFF(line_control), 1);
        liverpool->OnPm4SetContextReg(CTX_OFF(poly_offset), 5);
        liverpool->OnPm4SetContextReg(CTX_OFF(index_offset), 1);
        // Draw / non-pipeline uconfig regs (num_indices, num_instances)
        liverpool->OnPm4SetUconfigReg(UCFG_OFF(num_indices), 2);
        // Compute SH regs (0x200..0x240)
        liverpool->OnPm4SetShReg(0x200u, 8);
        // Same renderpass BeginRendering is a no-op
        sched.BeginRendering(rp1);

        assert(liverpool->GetGraphicsPipelineGen() == gen_before);
        assert(sched.GetRenderPassGeneration() == rp_before);

        ScopedZeroAllocAndColdWorkCheck guard("non-pipeline PM4 writes still hit");
        assert(pc.GetGraphicsPipeline() == pA);
        assert(pc.GetGraphicsCacheStats().hits == 52);
        assert(pc.GetGraphicsCacheStats().misses == 1);
    }

    // Helper: trigger a mutation + PM4 notification, assert immediate miss,
    // then verify immediate second draw hits cleanly, then restore + PM4 notification.
    u64 expected_misses = 1;
    auto check_invalidates = [&](const char* name, auto&& mutate, auto&& restore) {
        mutate();
        const u64 hits_before = pc.GetGraphicsCacheStats().hits;
        const auto* p_new = pc.GetGraphicsPipeline();
        ++expected_misses;
        const auto st = pc.GetGraphicsCacheStats();
        if (p_new == nullptr || st.misses != expected_misses || st.hits != hits_before) {
            std::fprintf(stderr, "FAIL invalidation '%s': misses=%llu(exp %llu) hits=%llu\n",
                         name, static_cast<unsigned long long>(st.misses),
                         static_cast<unsigned long long>(expected_misses),
                         static_cast<unsigned long long>(st.hits));
            std::abort();
        }
        // Second call immediately after without further changes must hit cleanly!
        {
            ScopedZeroAllocAndColdWorkCheck guard(name);
            assert(pc.GetGraphicsPipeline() == p_new);
        }
        assert(pc.GetGraphicsCacheStats().hits == hits_before + 1);

        restore();
        const auto* p_restored = pc.GetGraphicsPipeline();
        ++expected_misses;
        if (p_restored != pA) {
            std::fprintf(stderr, "FAIL restore '%s': p_restored=%p pA=%p\n", name,
                         static_cast<const void*>(p_restored), static_cast<const void*>(pA));
            std::abort();
        }
        assert(pc.GetGraphicsCacheStats().misses == expected_misses);
    };

    // 5a. Shader program change (VS + PS SH reg)
    check_invalidates(
        "VS shader change (SetShReg)",
        [&] {
            liverpool->regs.vs_program.address = vs2_addr >> 8;
            liverpool->OnPm4SetShReg(SH_OFF(vs_program), 2);
        },
        [&] {
            liverpool->regs.vs_program.address = vs1_addr >> 8;
            liverpool->OnPm4SetShReg(SH_OFF(vs_program), 2);
        });

    check_invalidates(
        "PS shader change (SetShReg)",
        [&] {
            liverpool->regs.ps_program.address = ps2_addr >> 8;
            liverpool->OnPm4SetShReg(SH_OFF(ps_program), 2);
        },
        [&] {
            liverpool->regs.ps_program.address = ps1_addr >> 8;
            liverpool->OnPm4SetShReg(SH_OFF(ps_program), 2);
        });

    check_invalidates(
        "PS user_data change (SetShReg)",
        [&] {
            liverpool->regs.ps_program.user_data[0] = 0xDEADBEEFu;
            liverpool->OnPm4SetShReg(SH_OFF(ps_program.user_data[0]), 1);
        },
        [&] {
            liverpool->regs.ps_program.user_data[0] = 0u;
            liverpool->OnPm4SetShReg(SH_OFF(ps_program.user_data[0]), 1);
        });

    // stage_enable -> EsGs triggers invalidation & nullptr return; restoring Vs returns pA cleanly.
    {
        liverpool->regs.stage_enable.raw = AmdGpu::ShaderStageEnable::VgtStages::EsGs;
        liverpool->OnPm4SetContextReg(CTX_OFF(stage_enable), 1);
        const u64 hits_before = pc.GetGraphicsCacheStats().hits;
        assert(pc.GetGraphicsPipeline() == nullptr);
        ++expected_misses;
        assert(pc.GetGraphicsCacheStats().misses == expected_misses);
        assert(pc.GetGraphicsCacheStats().hits == hits_before);
        assert(!pc.GetCachedGraphicsState().valid);

        liverpool->regs.stage_enable.raw = AmdGpu::ShaderStageEnable::VgtStages::Vs;
        liverpool->OnPm4SetContextReg(CTX_OFF(stage_enable), 1);
        assert(pc.GetGraphicsPipeline() == pA);
        ++expected_misses;
        assert(pc.GetGraphicsCacheStats().misses == expected_misses);
        assert(pc.GetCachedGraphicsState().valid);
    }

    // 5b. Blend state change
    check_invalidates(
        "blend_control[0] (SetContextReg)",
        [&] {
            liverpool->regs.blend_control[0].enable = 1;
            liverpool->regs.blend_control[0].color_src_factor =
                AmdGpu::BlendControl::BlendFactor::SrcAlpha;
            liverpool->OnPm4SetContextReg(CTX_OFF(blend_control[0]), 1);
        },
        [&] {
            std::memset(&liverpool->regs.blend_control[0], 0,
                        sizeof(liverpool->regs.blend_control[0]));
            liverpool->OnPm4SetContextReg(CTX_OFF(blend_control[0]), 1);
        });

    check_invalidates(
        "color_target_mask (SetContextReg)",
        [&] {
            liverpool->regs.color_target_mask.raw = 0x7u;
            liverpool->OnPm4SetContextReg(CTX_OFF(color_target_mask), 1);
        },
        [&] {
            liverpool->regs.color_target_mask.raw = 0xFu;
            liverpool->OnPm4SetContextReg(CTX_OFF(color_target_mask), 1);
        });

    // 5c. Depth state change
    check_invalidates(
        "depth_buffer (SetContextReg)",
        [&] {
            liverpool->regs.depth_buffer.z_info.format = AmdGpu::DepthBuffer::ZFormat::Invalid;
            liverpool->OnPm4SetContextReg(CTX_OFF(depth_buffer), sizeof(AmdGpu::DepthBuffer) / 4);
        },
        [&] {
            liverpool->regs.depth_buffer.z_info.format = AmdGpu::DepthBuffer::ZFormat::Z32Float;
            liverpool->OnPm4SetContextReg(CTX_OFF(depth_buffer), sizeof(AmdGpu::DepthBuffer) / 4);
        });

    check_invalidates(
        "depth_control (SetContextReg)",
        [&] {
            liverpool->regs.depth_control.depth_enable = 1;
            liverpool->OnPm4SetContextReg(CTX_OFF(depth_control), 1);
        },
        [&] {
            liverpool->regs.depth_control.depth_enable = 0;
            liverpool->OnPm4SetContextReg(CTX_OFF(depth_control), 1);
        });

    // 5d. Viewport change
    check_invalidates(
        "viewports[0] (SetContextReg)",
        [&] {
            liverpool->regs.viewports[0].xscale = 320.0f;
            liverpool->OnPm4SetContextReg(CTX_OFF(viewports[0]), sizeof(AmdGpu::ViewportBounds) / 4);
        },
        [&] {
            liverpool->regs.viewports[0].xscale = 640.0f;
            liverpool->OnPm4SetContextReg(CTX_OFF(viewports[0]), sizeof(AmdGpu::ViewportBounds) / 4);
        });

    check_invalidates(
        "viewport_scissors[0] (SetContextReg)",
        [&] {
            liverpool->regs.viewport_scissors[0].bottom_right_x = 640;
            liverpool->OnPm4SetContextReg(CTX_OFF(viewport_scissors[0]), 2);
        },
        [&] {
            liverpool->regs.viewport_scissors[0].bottom_right_x = 1280;
            liverpool->OnPm4SetContextReg(CTX_OFF(viewport_scissors[0]), 2);
        });

    // 5e. Color buffer & primitive_type
    check_invalidates(
        "color_buffers[0] (SetContextReg)",
        [&] {
            liverpool->regs.color_buffers[0].info.format =
                u32(AmdGpu::DataFormat::Format16_16_16_16);
            liverpool->OnPm4SetContextReg(CTX_OFF(color_buffers[0]),
                                          sizeof(AmdGpu::ColorBuffer) / 4);
        },
        [&] {
            liverpool->regs.color_buffers[0].info.format = u32(AmdGpu::DataFormat::Format8_8_8_8);
            liverpool->OnPm4SetContextReg(CTX_OFF(color_buffers[0]),
                                          sizeof(AmdGpu::ColorBuffer) / 4);
        });

    check_invalidates(
        "primitive_type (SetUconfigReg)",
        [&] {
            liverpool->regs.primitive_type = AmdGpu::PrimitiveType::TriangleStrip;
            liverpool->OnPm4SetUconfigReg(UCFG_OFF(primitive_type), 1);
        },
        [&] {
            liverpool->regs.primitive_type = AmdGpu::PrimitiveType::TriangleList;
            liverpool->OnPm4SetUconfigReg(UCFG_OFF(primitive_type), 1);
        });

    // 5f. RenderPass change via Scheduler
    Vulkan::RenderState rp2 = rp1;
    rp2.num_color_attachments = 2;
    check_invalidates(
        "Scheduler BeginRendering (new RenderState)",
        [&] { sched.BeginRendering(rp2); },
        [&] { sched.BeginRendering(rp1); });

    // EndRendering + BeginRendering(rp1) increments render_pass_gen cleanly too
    check_invalidates(
        "Scheduler EndRendering",
        [&] { sched.EndRendering(); },
        [&] { sched.BeginRendering(rp1); });

    // 5g. PM4 ClearState (wipes regs via SetDefaults + increments graphics_pipeline_gen)
    check_invalidates(
        "Liverpool::OnPm4ClearState",
        [&] { liverpool->OnPm4ClearState(); },
        [&] {
            ConfigureBaselineRegs(liverpool->regs, vs1_addr, ps1_addr);
            liverpool->MarkGraphicsPipelineDirty();
        });

    // 5h. InvalidateGraphicsCache (e.g. from Rasterizer::UnmapMemory / ReplaceShader), across threads
    check_invalidates(
        "PipelineCache::InvalidateGraphicsCache (cross-thread)",
        [&] {
            std::thread t([&] { pc.InvalidateGraphicsCache(); });
            t.join();
        },
        [&] { pc.InvalidateGraphicsCache(); });

    std::printf(
        "[t3972-pipeline-cache] PASS hits=%llu misses=%llu all_invalidations_verified\n",
        static_cast<unsigned long long>(pc.GetGraphicsCacheStats().hits),
        static_cast<unsigned long long>(pc.GetGraphicsCacheStats().misses));

    ::munmap(g_arena_ptr, g_arena_size);
    return 0;
}
'''


def sync_workspace_to_ext4(dst: Path):
    """Copy source dirs to /home ext4 so -I never crosses /mnt/v (decision #920)."""
    dst.mkdir(parents=True, exist_ok=True)
    rel_dirs = [
        'renderer/base133',
        'renderer/switch_videocore/diagnostics',
        'runtime/switch/source',
        'third_party/noncorpus',
    ]
    for rel in rel_dirs:
        src_dir = SRC_ROOT / rel
        dst_dir = dst / rel
        dst_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ['rsync', '-a', '--delete', str(src_dir) + '/', str(dst_dir) + '/'],
            check=True,
        )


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


def host_common_flags(ws: Path, shim: Path):
    base_inc = ws / 'renderer' / 'base133' / 'base'
    return [
        '-std=gnu++23', '-O2', '-g', '-fno-omit-frame-pointer', '-DNDEBUG',
        '-DME1_PC_PIPELINE_CACHE_OVERLAY=1',
        '-DFMT_HEADER_ONLY', '-DSPDLOG_HEADER_ONLY', '-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0',
        '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0', '-DXBYAK_DONT_USE_MMAP',
        '-DBOOST_PLATFORM_CONFIG="boost/config/user.hpp"',
        '-Wno-attributes', '-Wno-deprecated-declarations',
        '-I' + str(shim),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '01'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '02'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '03'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '04'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '05'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '06'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '08'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '09'),
        '-I' + str(base_inc),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'vulkan-headers' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'spdlog' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'fmt' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'magic_enum' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'robin-map' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'tracy' / 'public'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'half' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'align' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'range' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'optional' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'utility' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'tuple' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'iterator' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'vma' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'sirit' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'sirit' / 'externals' / 'SPIRV-Headers' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'xxhash'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'glslang' / 'glslang' / '..'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'generated' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'generated' / 'glslang-build'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'miniz'),
        '-I' + str(ws / 'runtime' / 'switch' / 'source'),
        '-I' + str(ws / 'renderer' / 'switch_videocore' / 'diagnostics'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '00'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '07'),
        '-include', str(shim / 'core' / 'memory.h'),
    ]


def run_host_test(ws: Path):
    bld = ws / 'build_host'
    shim = bld / 'shim'
    bld.mkdir(parents=True, exist_ok=True)
    write_host_shims(shim)
    flags = host_common_flags(ws, shim)

    xxh_c = bld / 'xxhash_impl.c'
    xxh_c.write_text('#define XXH_STATIC_LINKING_ONLY\n#define XXH_IMPLEMENTATION\n#include "xxhash.h"\n')
    xxh_o = bld / 'xxhash_impl.o'
    test_src = bld / 'test_t3972.cpp'
    test_src.write_text(TEST_CPP)
    test_o = bld / 'test_t3972.o'

    spd_flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG', '-DFMT_HEADER_ONLY', '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
        f'-I{ws / "third_party" / "noncorpus" / "spdlog" / "include"}',
        f'-I{ws / "third_party" / "noncorpus" / "fmt" / "include"}',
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
        (['gcc', '-O2', '-c', '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'xxhash'),
          str(xxh_c), '-o', str(xxh_o)]),
        (['g++', *flags, '-c',
          str(ws / 'renderer' / 'base133' / 'base' / 'video_core' / 'amdgpu' / 'regs.cpp'),
          '-o', str(bld / 'regs.o')]),
        (['g++', *flags, '-w', '-c',
          str(ws / 'renderer' / 'base133' / 'base' / 'shader_recompiler' / 'frontend' / 'decode.cpp'),
          '-o', str(bld / 'decode.o')]),
        (['g++', *flags, '-w', '-c',
          str(ws / 'renderer' / 'base133' / 'base' / 'shader_recompiler' / 'frontend' / 'format.cpp'),
          '-o', str(bld / 'format.o')]),
        (['g++', *flags, '-w', '-c',
          str(ws / 'renderer' / 'base133' / 'base' / 'shader_recompiler' / 'frontend' / 'fetch_shader.cpp'),
          '-o', str(bld / 'fetch_shader.o')]),
        (['g++', *flags, '-w', '-c',
          str(ws / 'renderer' / 'base133' / 'base' / 'video_core' / 'renderer_vulkan' / 'vk_pipeline_cache.cpp'),
          '-o', str(bld / 'vk_pipeline_cache.o')]),
        (['g++', *flags, '-Wall', '-Wextra', '-Wno-unused-parameter', '-Wno-sign-compare',
          '-Wno-class-memaccess', '-Wno-reorder', '-Wno-parentheses', '-Wno-missing-field-initializers',
          '-Wno-unknown-pragmas', '-Wno-unused-value', '-Wno-unused-variable', '-Werror',
          '-c', str(test_src), '-o', str(test_o)]),
    ]
    for s in spd_srcs:
        obj = bld / ('spd_' + s.replace('/', '_') + '.o')
        spd_objs.append(str(obj))
        jobs.append(['g++', *spd_flags, '-c',
                     str(ws / 'third_party' / 'noncorpus' / 'spdlog' / 'src' / s), '-o', str(obj)])

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda cmd: subprocess.run(cmd, check=True), jobs))

    exe = bld / 'test_t3972'
    subprocess.run([
        'g++', str(test_o), str(xxh_o), str(bld / 'regs.o'),
        str(bld / 'decode.o'), str(bld / 'format.o'), str(bld / 'fetch_shader.o'),
        str(bld / 'vk_pipeline_cache.o'), *spd_objs,
        '-o', str(exe), '-lpthread', '-ldl',
        '-Wl,--wrap=malloc', '-Wl,--wrap=calloc', '-Wl,--wrap=realloc',
    ], check=True)
    res = subprocess.run([str(exe)], text=True, capture_output=True)
    for line in res.stdout.splitlines():
        print(line, flush=True)
    if res.stderr:
        sys.stderr.write(res.stderr)
    if res.returncode != 0:
        raise RuntimeError(f'test_t3972 exited with code {res.returncode}')


def run_aarch64_checks(ws: Path):
    tc = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
    libounce = Path('/opt/devkitpro/libounce/include')
    if not Path(tc + 'g++').exists() or not libounce.exists():
        print('[aarch64] SKIP (devkitA64 not found)')
        return
    S = str(ws)
    bld = ws / 'build_a64'
    bld.mkdir(parents=True, exist_ok=True)
    flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG', '-D__SWITCH__', '-D__SWITCH2__',
        '-DFMT_HEADER_ONLY', '-DSPDLOG_HEADER_ONLY', '-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0',
        '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
        '-DT577_ENABLE=1', '-DT3367_BLACKBOX_GUARD=1', '-DR0V3_SOURCE_COMMIT="t3972test"',
        '-DLIFT_T73_SIX_CORE', '-DLIFT_SYNC_CHECKS',
        '-DT292_BUFFER_GC=1', '-DT292_BUDGET_MIB=0', '-DME1_HOST_IMPORT_BUFFERS=1', '-DXBYAK_DONT_USE_MMAP',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-mno-outline-atomics', '-Wno-attributes',
        '-I' + S + '/renderer/base133/layers/01', '-I' + S + '/renderer/base133/layers/02',
        '-I' + S + '/renderer/base133/layers/03', '-I' + S + '/renderer/base133/layers/04',
        '-I' + S + '/renderer/base133/layers/05', '-I' + S + '/renderer/base133/layers/06',
        '-I' + S + '/renderer/base133/layers/08', '-I' + S + '/renderer/base133/layers/09',
        '-I' + S + '/renderer/base133/layers/10',
        '-I' + S + '/renderer/base133/base',
        '-I' + S + '/renderer/base133/fallback-f952',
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
        ('a64_regs.o', S + '/renderer/base133/base/video_core/amdgpu/regs.cpp'),
        ('a64_liverpool.o', S + '/renderer/base133/layers/09/liverpool.cpp'),
        ('a64_sched.o', S + '/renderer/base133/layers/10/vk_scheduler.cpp'),
        ('a64_vkpc.o', S + '/renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_cache.cpp'),
        ('a64_rast.o', S + '/renderer/base133/layers/01/vk_rasterizer.cpp'),
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        def compile_one(item):
            oname, src_f = item
            subprocess.run([tc + 'g++', *flags, '-c', src_f, '-o', str(bld / oname)], check=True)
            return oname
        for oname in ex.map(compile_one, tus):
            print(f'[aarch64-tu] PASS {oname}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aarch64-check', action='store_true',
                    help='Also compile modified base133 Switch TUs (-c only, no NRO)')
    ap.add_argument('--keep-ws', action='store_true')
    args = ap.parse_args()
    ws = Path.home() / 't3972_ws'
    try:
        sync_workspace_to_ext4(ws)
        run_host_test(ws)
        if args.aarch64_check:
            run_aarch64_checks(ws)
    finally:
        if not args.keep_ws and ws.exists():
            shutil.rmtree(ws, ignore_errors=True)


if __name__ == '__main__':
    main()
