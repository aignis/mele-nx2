#if defined(__SWITCH__) || defined(ME1_PC_PIPELINE_CACHE_OVERLAY)
// SPDX-FileCopyrightText: Copyright 2024 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <array>
#include <atomic>
#include <variant>
#include <tsl/robin_map.h>
#include "shader_recompiler/profile.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/specialization.h"
#include "video_core/amdgpu/regs.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "video_core/renderer_vulkan/vk_graphics_pipeline.h"
#include "video_core/renderer_vulkan/vk_resource_pool.h"

template <>
struct std::hash<vk::ShaderModule> {
    std::size_t operator()(const vk::ShaderModule& module) const noexcept {
        return std::hash<size_t>{}(reinterpret_cast<size_t>((VkShaderModule)module));
    }
};

namespace AmdGpu {
class Liverpool;
}

namespace Serialization {
struct Archive;
}

namespace Shader {
struct Info;
}

namespace Vulkan {

class Instance;
class Scheduler;
class ShaderCache;

struct Program {
    struct Module {
        vk::ShaderModule module;
        Shader::StageSpecialization spec;
    };
    static constexpr size_t MaxPermutations = 8;
    using ModuleList = boost::container::small_vector<Module, MaxPermutations>;

    Shader::Info info;
    ModuleList modules{};

    Program() = default;
    Program(Shader::Stage stage, Shader::LogicalStage l_stage, Shader::ShaderParams params)
        : info{stage, l_stage, params} {}

    void AddPermut(vk::ShaderModule module, Shader::StageSpecialization&& spec) {
        modules.emplace_back(module, std::move(spec));
    }

    void InsertPermut(vk::ShaderModule module, Shader::StageSpecialization&& spec,
                      size_t perm_idx) {
        modules.resize(std::max(modules.size(), perm_idx + 1)); // <-- beware of realloc
        modules[perm_idx] = {module, std::move(spec)};
    }
};

class PipelineCache {
public:
    explicit PipelineCache(const Instance& instance, Scheduler& scheduler,
                           AmdGpu::Liverpool* liverpool);
    ~PipelineCache();

    void WarmUp();
    void Sync();

    bool LoadComputePipeline(Serialization::Archive& ar);
    bool LoadGraphicsPipeline(Serialization::Archive& ar);
    bool LoadPipelineStage(Serialization::Archive& ar, size_t stage);

    const GraphicsPipeline* GetGraphicsPipeline();

    const ComputePipeline* GetComputePipeline();

    using Result = std::tuple<const Shader::Info*, vk::ShaderModule,
                              std::optional<Shader::Gcn::FetchShaderData>, u64>;
    Result GetProgram(Shader::Stage stage, Shader::LogicalStage l_stage,
                      const Shader::ShaderParams& params, Shader::Backend::Bindings& binding);

    std::optional<vk::ShaderModule> ReplaceShader(vk::ShaderModule module,
                                                  std::span<const u32> spv_code);

    void InvalidateMemory(VAddr addr, u64 size);
    void InvalidateLastGraphicsPipeline() noexcept;

    struct R11Stats {
        u64 fast_path_hits{};
        u64 fast_path_misses{};
        u64 graphics_xxh3_calls{};
        u64 graphics_cache_hits{};
        u64 graphics_cache_misses{};
    };
    [[nodiscard]] const R11Stats& GetR11Stats() const noexcept {
        return r11_stats;
    }
    void ResetR11Stats() noexcept {
        r11_stats = {};
    }

    static std::string GetShaderName(Shader::Stage stage, u64 hash,
                                     std::optional<size_t> perm = {});

    auto& GetProfile() const {
        return profile;
    }

private:
    struct LastGraphicsColorBuffer {
        bool active{};
        u32 format{};
        u32 number_type{};
        u32 comp_swap{};
        bool blend_bypass{};
        u8 num_fragments_log2{};
        AmdGpu::BlendControl blend_control{};
    };

    struct LastGraphicsPsInput {
        u8 input_offset{};
        bool use_default{};
        bool flat_shade{};
        u8 default_value{};
    };

    struct LastGraphicsStage {
        bool active{};
        Shader::Stage stage_in{};
        Program* program{};
        u32 perm_idx{};
        u64 pgm_addr{};
        u64 shader_hash{};
        u64 settings_bits{};
        std::array<u32, AmdGpu::NUM_USER_DATA> user_data{};
    };

    struct LastGraphicsState {
        bool valid{};
        u64 epoch{};
        u64 pipeline_hash{};
        const GraphicsPipeline* pipeline{};
        u32 stage_enable_raw{};
        bool db_depth_valid{};
        bool db_stencil_valid{};
        AmdGpu::DepthBuffer::ZFormat z_format{};
        AmdGpu::DepthBuffer::StencilFormat stencil_format{};
        u8 depth_samples{};
        bool disable_viewport_clamp{};
        bool depth_clip_enable{};
        AmdGpu::ClipSpace clip_space{};
        bool clip_disable{};
        u32 user_clip_plane_enable{};
        AmdGpu::ProvokingVtxLast provoking_vtx_last{};
        AmdGpu::PolygonMode polygon_mode{};
        AmdGpu::PrimitiveType prim_type{};
        AmdGpu::ColorControl::LogicOp logic_op{};
        AmdGpu::ColorControl::OperationMode color_mode{};
        u32 cb_shader_mask_raw{};
        u32 color_target_mask_raw{};
        u32 color_export_format_raw{};
        u32 vs_output_clip_dist_enable{};
        u32 vs_output_cull_dist_enable{};
        u32 vs_output_misc_mask{};
        u32 step_rate_0{};
        u32 step_rate_1{};
        u32 hs_input_control_points{};
        u32 hs_output_control_points{};
        AmdGpu::TessellationType tess_type{};
        AmdGpu::TessellationTopology tess_topology{};
        AmdGpu::TessellationPartitioning tess_partitioning{};
        u32 gs_mode{};
        u32 strmout_config_raw{};
        u32 esgs_ring_itemsize{};
        u32 gs_vert_itemsize0{};
        u32 gs_out_prim_type_raw{};
        u32 gs_max_vert_out{};
        u32 gs_instance_cnt_raw{};
        u64 vs_copy_addr{};
        u64 vs_copy_hash{};
        AmdGpu::PsInput ps_input_ena{};
        AmdGpu::PsInput ps_input_addr{};
        u32 num_interp{};
        AmdGpu::ShaderExportFormat z_export_format{};
        u8 mrtz_mask{};
        std::array<LastGraphicsPsInput, 32> ps_inputs{};
        std::array<LastGraphicsColorBuffer, AmdGpu::NUM_COLOR_BUFFERS> color_buffers{};
        std::array<LastGraphicsStage, MaxShaderStages> stages{};
        bool has_vbuf_formats{};
        std::array<vk::Format, MaxVertexBufferCount> vbuf_formats{};
        bool has_tess_constants{};
        Shader::TessellationDataConstantBuffer tess_constants{};

        void Invalidate() noexcept {
            valid = false;
            pipeline = nullptr;
        }
    };

    const GraphicsPipeline* TryGetLastGraphicsPipeline();
    void UpdateLastGraphicsPipeline(const GraphicsPipeline* pipeline, u64 pipeline_hash);
    bool RefreshGraphicsKey();
    bool RefreshGraphicsStages();
    bool RefreshComputeKey();

    void DumpShader(std::span<const u32> code, u64 hash, Shader::Stage stage, size_t perm_idx,
                    std::string_view ext);
    std::optional<std::vector<u32>> GetShaderPatch(u64 hash, Shader::Stage stage, size_t perm_idx,
                                                   std::string_view ext);
    vk::ShaderModule CompileModule(Shader::Info& info, Shader::RuntimeInfo& runtime_info,
                                   const std::span<const u32>& code, size_t perm_idx,
                                   Shader::Backend::Bindings& binding);
    const Shader::RuntimeInfo& BuildRuntimeInfo(Shader::Stage stage, Shader::LogicalStage l_stage);

    [[nodiscard]] bool IsPipelineCacheDirty() const {
        return num_new_pipelines > 0;
    }

public:
    [[nodiscard]] vk::PipelineCache Handle() const {
        return *pipeline_cache;
    }

private:
    const Instance& instance;
    Scheduler& scheduler;
    AmdGpu::Liverpool* liverpool;
    DescriptorHeap desc_heap;
    vk::UniquePipelineCache pipeline_cache;
    vk::UniquePipelineLayout pipeline_layout;
    Shader::Profile profile{};
    Shader::Pools pools;
    tsl::robin_map<size_t, std::unique_ptr<Program>> program_cache;
    tsl::robin_map<ComputePipelineKey, std::unique_ptr<ComputePipeline>> compute_pipelines;
    tsl::robin_map<GraphicsPipelineKey, std::unique_ptr<GraphicsPipeline>> graphics_pipelines;
    std::array<Shader::RuntimeInfo, MaxShaderStages> runtime_infos{};
    std::array<const Shader::Info*, MaxShaderStages> infos{};
    std::array<vk::ShaderModule, MaxShaderStages> modules{};
    std::optional<Shader::Gcn::FetchShaderData> fetch_shader{};
    GraphicsPipelineKey graphics_key{};
    ComputePipelineKey compute_key{};
    std::array<Program*, MaxShaderStages> last_bound_programs{};
    std::array<u32, MaxShaderStages> last_bound_perms{};
    std::atomic<u64> invalidate_epoch{1};
    LastGraphicsState last_graphics{};
    R11Stats r11_stats{};
    u32 num_new_pipelines{}; // new pipelines added to the cache since the game start

    // Only if Config::collectShadersForDebug()
    tsl::robin_map<vk::ShaderModule,
                   std::vector<std::variant<GraphicsPipelineKey, ComputePipelineKey>>>
        module_related_pipelines;
};

} // namespace Vulkan

#else
// SPDX-FileCopyrightText: Copyright 2024 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <array>
#include <atomic>
#include <variant>
#include <tsl/robin_map.h>
#include "shader_recompiler/profile.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/specialization.h"
#include "video_core/amdgpu/regs.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "video_core/renderer_vulkan/vk_graphics_pipeline.h"
#include "video_core/renderer_vulkan/vk_resource_pool.h"

template <>
struct std::hash<vk::ShaderModule> {
    std::size_t operator()(const vk::ShaderModule& module) const noexcept {
        return std::hash<size_t>{}(reinterpret_cast<size_t>((VkShaderModule)module));
    }
};

namespace AmdGpu {
class Liverpool;
}

namespace Serialization {
struct Archive;
}

namespace Shader {
struct Info;
}

namespace Vulkan {

class Instance;
class Scheduler;
class ShaderCache;

struct Program {
    struct Module {
        vk::ShaderModule module;
        Shader::StageSpecialization spec;
    };
    static constexpr size_t MaxPermutations = 8;
    using ModuleList = boost::container::small_vector<Module, MaxPermutations>;

    Shader::Info info;
    ModuleList modules{};

    Program() = default;
    Program(Shader::Stage stage, Shader::LogicalStage l_stage, Shader::ShaderParams params)
        : info{stage, l_stage, params} {}

    void AddPermut(vk::ShaderModule module, Shader::StageSpecialization&& spec) {
        modules.emplace_back(module, std::move(spec));
    }

    void InsertPermut(vk::ShaderModule module, Shader::StageSpecialization&& spec,
                      size_t perm_idx) {
        modules.resize(std::max(modules.size(), perm_idx + 1)); // <-- beware of realloc
        modules[perm_idx] = {module, std::move(spec)};
    }
};

class PipelineCache {
public:
    explicit PipelineCache(const Instance& instance, Scheduler& scheduler,
                           AmdGpu::Liverpool* liverpool);
    ~PipelineCache();

    void WarmUp();
    void Sync();

    bool LoadComputePipeline(Serialization::Archive& ar);
    bool LoadGraphicsPipeline(Serialization::Archive& ar);
    bool LoadPipelineStage(Serialization::Archive& ar, size_t stage);

    const GraphicsPipeline* GetGraphicsPipeline();

    const ComputePipeline* GetComputePipeline();

    using Result = std::tuple<const Shader::Info*, vk::ShaderModule,
                              std::optional<Shader::Gcn::FetchShaderData>, u64>;
    Result GetProgram(Shader::Stage stage, Shader::LogicalStage l_stage,
                      const Shader::ShaderParams& params, Shader::Backend::Bindings& binding);

    std::optional<vk::ShaderModule> ReplaceShader(vk::ShaderModule module,
                                                  std::span<const u32> spv_code);

    void InvalidateMemory(VAddr addr, u64 size);
    void InvalidateLastGraphicsPipeline() noexcept;

    struct R11Stats {
        u64 fast_path_hits{};
        u64 fast_path_misses{};
        u64 graphics_xxh3_calls{};
        u64 graphics_cache_hits{};
        u64 graphics_cache_misses{};
    };
    [[nodiscard]] const R11Stats& GetR11Stats() const noexcept {
        return r11_stats;
    }
    void ResetR11Stats() noexcept {
        r11_stats = {};
    }

    static std::string GetShaderName(Shader::Stage stage, u64 hash,
                                     std::optional<size_t> perm = {});

    auto& GetProfile() const {
        return profile;
    }

private:
    struct LastGraphicsColorBuffer {
        bool active{};
        u32 format{};
        u32 number_type{};
        u32 comp_swap{};
        bool blend_bypass{};
        u8 num_fragments_log2{};
        AmdGpu::BlendControl blend_control{};
    };

    struct LastGraphicsPsInput {
        u8 input_offset{};
        bool use_default{};
        bool flat_shade{};
        u8 default_value{};
    };

    struct LastGraphicsStage {
        bool active{};
        Shader::Stage stage_in{};
        Program* program{};
        u32 perm_idx{};
        u64 pgm_addr{};
        u64 shader_hash{};
        u64 settings_bits{};
        std::array<u32, AmdGpu::NUM_USER_DATA> user_data{};
    };

    struct LastGraphicsState {
        bool valid{};
        u64 epoch{};
        u64 pipeline_hash{};
        const GraphicsPipeline* pipeline{};
        u32 stage_enable_raw{};
        bool db_depth_valid{};
        bool db_stencil_valid{};
        AmdGpu::DepthBuffer::ZFormat z_format{};
        AmdGpu::DepthBuffer::StencilFormat stencil_format{};
        u8 depth_samples{};
        bool disable_viewport_clamp{};
        bool depth_clip_enable{};
        AmdGpu::ClipSpace clip_space{};
        bool clip_disable{};
        u32 user_clip_plane_enable{};
        AmdGpu::ProvokingVtxLast provoking_vtx_last{};
        AmdGpu::PolygonMode polygon_mode{};
        AmdGpu::PrimitiveType prim_type{};
        AmdGpu::ColorControl::LogicOp logic_op{};
        AmdGpu::ColorControl::OperationMode color_mode{};
        u32 cb_shader_mask_raw{};
        u32 color_target_mask_raw{};
        u32 color_export_format_raw{};
        u32 vs_output_clip_dist_enable{};
        u32 vs_output_cull_dist_enable{};
        u32 vs_output_misc_mask{};
        u32 step_rate_0{};
        u32 step_rate_1{};
        u32 hs_input_control_points{};
        u32 hs_output_control_points{};
        AmdGpu::TessellationType tess_type{};
        AmdGpu::TessellationTopology tess_topology{};
        AmdGpu::TessellationPartitioning tess_partitioning{};
        u32 gs_mode{};
        u32 strmout_config_raw{};
        u32 esgs_ring_itemsize{};
        u32 gs_vert_itemsize0{};
        u32 gs_out_prim_type_raw{};
        u32 gs_max_vert_out{};
        u32 gs_instance_cnt_raw{};
        u64 vs_copy_addr{};
        u64 vs_copy_hash{};
        AmdGpu::PsInput ps_input_ena{};
        AmdGpu::PsInput ps_input_addr{};
        u32 num_interp{};
        AmdGpu::ShaderExportFormat z_export_format{};
        u8 mrtz_mask{};
        std::array<LastGraphicsPsInput, 32> ps_inputs{};
        std::array<LastGraphicsColorBuffer, AmdGpu::NUM_COLOR_BUFFERS> color_buffers{};
        std::array<LastGraphicsStage, MaxShaderStages> stages{};
        bool has_vbuf_formats{};
        std::array<vk::Format, MaxVertexBufferCount> vbuf_formats{};
        bool has_tess_constants{};
        Shader::TessellationDataConstantBuffer tess_constants{};

        void Invalidate() noexcept {
            valid = false;
            pipeline = nullptr;
        }
    };

    const GraphicsPipeline* TryGetLastGraphicsPipeline();
    void UpdateLastGraphicsPipeline(const GraphicsPipeline* pipeline, u64 pipeline_hash);
    bool RefreshGraphicsKey();
    bool RefreshGraphicsStages();
    bool RefreshComputeKey();

    void DumpShader(std::span<const u32> code, u64 hash, Shader::Stage stage, size_t perm_idx,
                    std::string_view ext);
    std::optional<std::vector<u32>> GetShaderPatch(u64 hash, Shader::Stage stage, size_t perm_idx,
                                                   std::string_view ext);
    vk::ShaderModule CompileModule(Shader::Info& info, Shader::RuntimeInfo& runtime_info,
                                   const std::span<const u32>& code, size_t perm_idx,
                                   Shader::Backend::Bindings& binding);
    const Shader::RuntimeInfo& BuildRuntimeInfo(Shader::Stage stage, Shader::LogicalStage l_stage);

    [[nodiscard]] bool IsPipelineCacheDirty() const {
        return num_new_pipelines > 0;
    }

private:
    const Instance& instance;
    Scheduler& scheduler;
    AmdGpu::Liverpool* liverpool;
    DescriptorHeap desc_heap;
    vk::UniquePipelineCache pipeline_cache;
    vk::UniquePipelineLayout pipeline_layout;
    Shader::Profile profile{};
    Shader::Pools pools;
    tsl::robin_map<size_t, std::unique_ptr<Program>> program_cache;
    tsl::robin_map<ComputePipelineKey, std::unique_ptr<ComputePipeline>> compute_pipelines;
    tsl::robin_map<GraphicsPipelineKey, std::unique_ptr<GraphicsPipeline>> graphics_pipelines;
    std::array<Shader::RuntimeInfo, MaxShaderStages> runtime_infos{};
    std::array<const Shader::Info*, MaxShaderStages> infos{};
    std::array<vk::ShaderModule, MaxShaderStages> modules{};
    std::optional<Shader::Gcn::FetchShaderData> fetch_shader{};
    GraphicsPipelineKey graphics_key{};
    ComputePipelineKey compute_key{};
    std::array<Program*, MaxShaderStages> last_bound_programs{};
    std::array<u32, MaxShaderStages> last_bound_perms{};
    std::atomic<u64> invalidate_epoch{1};
    LastGraphicsState last_graphics{};
    R11Stats r11_stats{};
    u32 num_new_pipelines{}; // new pipelines added to the cache since the game start

    // Only if Config::collectShadersForDebug()
    tsl::robin_map<vk::ShaderModule,
                   std::vector<std::variant<GraphicsPipelineKey, ComputePipelineKey>>>
        module_related_pipelines;
};

} // namespace Vulkan

#endif
