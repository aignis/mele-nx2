#include "t8_diag_switches.h"
#include "t8_cp_scope_prof.h"
#ifdef __SWITCH__
#include <cstdint>
extern "C" void t33_graphics(uint64_t);
extern "C" void t33_compute(uint64_t);
#endif
#ifdef __SWITCH__
// T149_VULKAN_EMERGENCY
#include "lift_session.h"
#endif
#include "video_core/cache_storage.h"
#include "t8_cache_io.h"
#include "t8_build_cache.h"
#include "t521_vkpc_save.h"
#if defined(__SWITCH__) || defined(ME1_PC_PIPELINE_CACHE_OVERLAY)
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "common/path_util.h"
// SPDX-FileCopyrightText: Copyright 2024-2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include <ranges>

#include "common/hash.h"
#include "common/io_file.h"
#include "common/path_util.h"
#include "core/debug_state.h"
#include "core/emulator_settings.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/runtime_info.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/cache_storage.h"
#include "video_core/renderer_vulkan/liverpool_to_vk.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_pipeline_serialization.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

namespace Vulkan {

using Shader::LogicalStage;
using Shader::Output;
using Shader::Stage;

constexpr static auto SpirvVersion1_6 = 0x00010600U;

constexpr static std::array DescriptorHeapSizes = {
    vk::DescriptorPoolSize{vk::DescriptorType::eUniformBuffer, 512},
    vk::DescriptorPoolSize{vk::DescriptorType::eStorageBuffer, 8192},
    vk::DescriptorPoolSize{vk::DescriptorType::eSampledImage, 8192},
    vk::DescriptorPoolSize{vk::DescriptorType::eStorageImage, 1024},
    vk::DescriptorPoolSize{vk::DescriptorType::eSampler, 1024},
};

static u32 MapOutputs(std::span<Shader::OutputMap, 3> outputs, const AmdGpu::VsOutputControl& ctl) {
    u32 num_outputs = 0;

    if (ctl.vs_out_misc_enable) {
        auto& misc_vec = outputs[num_outputs++];
        misc_vec[0] = ctl.use_vtx_point_size ? Output::PointSize : Output::None;
        misc_vec[1] = ctl.use_vtx_edge_flag
                          ? Output::EdgeFlag
                          : (ctl.use_vtx_gs_cut_flag ? Output::GsCutFlag : Output::None);
        misc_vec[2] =
            ctl.use_vtx_kill_flag
                ? Output::KillFlag
                : (ctl.use_vtx_render_target_idx ? Output::RenderTargetIndex : Output::None);
        misc_vec[3] = ctl.use_vtx_viewport_idx ? Output::ViewportIndex : Output::None;
    }

    if (ctl.vs_out_ccdist0_enable) {
        auto& ccdist0 = outputs[num_outputs++];
        ccdist0[0] = ctl.IsClipDistEnabled(0)
                         ? Output::ClipDist0
                         : (ctl.IsCullDistEnabled(0) ? Output::CullDist0 : Output::None);
        ccdist0[1] = ctl.IsClipDistEnabled(1)
                         ? Output::ClipDist1
                         : (ctl.IsCullDistEnabled(1) ? Output::CullDist1 : Output::None);
        ccdist0[2] = ctl.IsClipDistEnabled(2)
                         ? Output::ClipDist2
                         : (ctl.IsCullDistEnabled(2) ? Output::CullDist2 : Output::None);
        ccdist0[3] = ctl.IsClipDistEnabled(3)
                         ? Output::ClipDist3
                         : (ctl.IsCullDistEnabled(3) ? Output::CullDist3 : Output::None);
    }

    if (ctl.vs_out_ccdist1_enable) {
        auto& ccdist1 = outputs[num_outputs++];
        ccdist1[0] = ctl.IsClipDistEnabled(4)
                         ? Output::ClipDist4
                         : (ctl.IsCullDistEnabled(4) ? Output::CullDist4 : Output::None);
        ccdist1[1] = ctl.IsClipDistEnabled(5)
                         ? Output::ClipDist5
                         : (ctl.IsCullDistEnabled(5) ? Output::CullDist5 : Output::None);
        ccdist1[2] = ctl.IsClipDistEnabled(6)
                         ? Output::ClipDist6
                         : (ctl.IsCullDistEnabled(6) ? Output::CullDist6 : Output::None);
        ccdist1[3] = ctl.IsClipDistEnabled(7)
                         ? Output::ClipDist7
                         : (ctl.IsCullDistEnabled(7) ? Output::CullDist7 : Output::None);
    }

    return num_outputs;
}

const Shader::RuntimeInfo& PipelineCache::BuildRuntimeInfo(Stage stage, LogicalStage l_stage) {
    auto& info = runtime_infos[u32(l_stage)];
    const auto& regs = liverpool->regs;
    const auto BuildCommon = [&](const auto& program) {
        info.num_user_data = program.settings.num_user_regs;
        info.num_input_vgprs = program.settings.vgpr_comp_cnt;
        info.num_allocated_vgprs = program.NumVgprs();
        info.fp_denorm_mode32 = program.settings.fp_denorm_mode32;
        info.fp_denorm_mode16_64 = program.settings.fp_denorm_mode64;
        info.fp_round_mode32 = program.settings.fp_round_mode32;
        info.fp_round_mode16_64 = program.settings.fp_round_mode64;
    };
    info.Initialize(stage);
    switch (stage) {
    case Stage::Local: {
        BuildCommon(regs.ls_program);
        Shader::TessellationDataConstantBuffer tess_constants{};
        const auto* hull_info = infos[u32(Shader::LogicalStage::TessellationControl)];
        hull_info->ReadTessConstantBuffer(tess_constants);
        info.ls_info.ls_stride = tess_constants.ls_stride;
        break;
    }
    case Stage::Hull: {
        BuildCommon(regs.hs_program);
        info.hs_info.num_input_control_points = regs.ls_hs_config.hs_input_control_points;
        info.hs_info.num_threads = regs.ls_hs_config.hs_output_control_points;
        info.hs_info.tess_type = regs.tess_config.type;
        info.hs_info.offchip_lds_enable = regs.hs_program.settings.oc_lds_en;

        // We need to initialize most hs_info fields after finding the V# with tess constants
        break;
    }
    case Stage::Export: {
        BuildCommon(regs.es_program);
        info.es_info.vertex_data_size = regs.vgt_esgs_ring_itemsize;
        if (l_stage == LogicalStage::TessellationEval) {
            info.es_vs_info.tess_type = regs.tess_config.type;
            info.es_vs_info.tess_topology = regs.tess_config.topology;
            info.es_vs_info.tess_partitioning = regs.tess_config.partitioning;
        }
        break;
    }
    case Stage::Vertex: {
        BuildCommon(regs.vs_program);
        info.vs_info.user_clip_plane_mask = regs.clipper_control.user_clip_plane_enable;
        info.vs_info.step_rate_0 = regs.vgt_instance_step_rate_0;
        info.vs_info.step_rate_1 = regs.vgt_instance_step_rate_1;
        info.vs_info.num_outputs = MapOutputs(info.vs_info.outputs, regs.vs_output_control);
        info.vs_info.emulate_depth_negative_one_to_one =
            !instance.IsDepthClipControlSupported() &&
            regs.clipper_control.clip_space == AmdGpu::ClipSpace::MinusWToW;
        info.vs_info.tess_emulated_primitive =
            regs.primitive_type == AmdGpu::PrimitiveType::RectList ||
            regs.primitive_type == AmdGpu::PrimitiveType::QuadList;
        info.vs_info.clip_disable = regs.IsClipDisabled();
        if (l_stage == LogicalStage::TessellationEval) {
            info.es_vs_info.tess_type = regs.tess_config.type;
            info.es_vs_info.tess_topology = regs.tess_config.topology;
            info.es_vs_info.tess_partitioning = regs.tess_config.partitioning;
        }
        break;
    }
    case Stage::Geometry: {
        BuildCommon(regs.gs_program);
        auto& gs_info = info.gs_info;
        gs_info.num_outputs = MapOutputs(gs_info.outputs, regs.vs_output_control);
        gs_info.output_vertices = regs.vgt_gs_max_vert_out;
        gs_info.num_invocations =
            regs.vgt_gs_instance_cnt.IsEnabled() ? regs.vgt_gs_instance_cnt.count : 1;
        if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::LsHsEsGs) {
            gs_info.in_primitive = [&]() {
                switch (regs.tess_config.topology) {
                case AmdGpu::TessellationTopology::Point:
                    return AmdGpu::PrimitiveType::PointList;
                case AmdGpu::TessellationTopology::Line:
                    return AmdGpu::PrimitiveType::LineList;
                case AmdGpu::TessellationTopology::TriangleCw:
                case AmdGpu::TessellationTopology::TriangleCcw:
                    return AmdGpu::PrimitiveType::TriangleList;
                default:
                    UNREACHABLE();
                }
            }();
        } else {
            gs_info.in_primitive = regs.primitive_type;
        }
        for (u32 stream_id = 0; stream_id < Shader::GsMaxOutputStreams; ++stream_id) {
            gs_info.out_primitive[stream_id] =
                regs.vgt_gs_out_prim_type.GetPrimitiveType(stream_id);
        }
        gs_info.in_vertex_data_size = regs.vgt_esgs_ring_itemsize;
        gs_info.out_vertex_data_size = regs.vgt_gs_vert_itemsize[0];
        gs_info.mode = regs.vgt_gs_mode.mode;
        const auto params_vc = AmdGpu::GetParams(regs.vs_program);
        gs_info.vs_copy = params_vc.code;
        gs_info.vs_copy_hash = params_vc.hash;
        DumpShader(gs_info.vs_copy, gs_info.vs_copy_hash, Shader::Stage::Vertex, 0, "copy.bin");
        break;
    }
    case Stage::Fragment: {
        BuildCommon(regs.ps_program);
        info.fs_info.en_flags = regs.ps_input_ena;
        info.fs_info.addr_flags = regs.ps_input_addr;
        info.fs_info.num_inputs = regs.num_interp;
        info.fs_info.z_export_format = regs.z_export_format;
        u8 stencil_ref_export_enable = regs.depth_shader_control.stencil_op_val_export_enable |
                                       regs.depth_shader_control.stencil_test_val_export_enable;
        info.fs_info.mrtz_mask = regs.depth_shader_control.z_export_enable |
                                 (stencil_ref_export_enable << 1) |
                                 (regs.depth_shader_control.mask_export_enable << 2) |
                                 (regs.depth_shader_control.coverage_to_mask_enable << 3);
        const auto& cb0_blend = regs.blend_control[0];
        if (cb0_blend.enable) {
            info.fs_info.dual_source_blending =
                LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.color_dst_factor) ||
                LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.color_src_factor);
            if (cb0_blend.separate_alpha_blend) {
                info.fs_info.dual_source_blending |=
                    LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.alpha_dst_factor) ||
                    LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.alpha_src_factor);
            }
        } else {
            info.fs_info.dual_source_blending = false;
        }
        const auto& ps_inputs = regs.ps_inputs;
        for (u32 i = 0; i < regs.num_interp; i++) {
            info.fs_info.inputs[i] = {
                .param_index = u8(ps_inputs[i].input_offset),
                .is_default = bool(ps_inputs[i].use_default),
                .is_flat = bool(ps_inputs[i].flat_shade),
                .default_value = u8(ps_inputs[i].default_value),
            };
        }
        info.fs_info.mrt_remap = Shader::BuildMrtRemap(regs);
        for (u32 i = 0; i < Shader::MaxColorBuffers; i++) {
            info.fs_info.color_buffers[i] = graphics_key.color_buffers[i];
        }
        // Lowered user clip planes ride the same emulation path as guest-exported distances, so
        // the fragment side arms whenever the hardware vertex stage lowers them, keeping its input
        // locations in sync with the shifted vertex outputs.
        const bool lowers_user_clip_planes =
            regs.clipper_control.user_clip_plane_enable &&
            !regs.stage_enable.IsStageEnabled(static_cast<u32>(Stage::Geometry));
        info.fs_info.clip_distance_emulation =
            ((regs.vs_output_control.clip_distance_enable &&
              !regs.stage_enable.IsStageEnabled(static_cast<u32>(Stage::Local))) ||
             lowers_user_clip_planes) &&
            profile.needs_clip_distance_emulation;
        break;
    }
    case Stage::Compute: {
        const auto& cs_pgm = liverpool->GetCsRegs();
        info.num_user_data = cs_pgm.settings.num_user_regs;
        info.num_allocated_vgprs = cs_pgm.settings.num_vgprs * 4;
        info.cs_info.workgroup_size = {cs_pgm.num_thread_x.full, cs_pgm.num_thread_y.full,
                                       cs_pgm.num_thread_z.full};
        info.cs_info.tgid_enable = {cs_pgm.IsTgidEnabled(0), cs_pgm.IsTgidEnabled(1),
                                    cs_pgm.IsTgidEnabled(2)};
        info.cs_info.shared_memory_size = cs_pgm.SharedMemSize();
        break;
    }
    default:
        break;
    }
    return info;
}

PipelineCache::PipelineCache(const Instance& instance_, Scheduler& scheduler_,
                             AmdGpu::Liverpool* liverpool_)
    : instance{instance_}, scheduler{scheduler_}, liverpool{liverpool_},
      desc_heap{instance, scheduler.GetMasterSemaphore(), DescriptorHeapSizes} {
    const auto& vk12_props = instance.GetVk12Properties();
    profile = Shader::Profile{
        .max_viewport_width = instance.GetMaxViewportWidth(),
        .max_viewport_height = instance.GetMaxViewportHeight(),
        .max_shared_memory_size = instance.MaxComputeSharedMemorySize(),
        .supported_spirv = SpirvVersion1_6,
        .subgroup_size = instance.SubgroupSize(),
        .support_int8 = instance.IsShaderInt8Supported(),
        .support_int16 = instance.IsShaderInt16Supported(),
        .support_int64 = instance.IsShaderInt64Supported(),
        .support_float16 = instance.IsShaderFloat16Supported(),
        .support_float64 = instance.IsShaderFloat64Supported(),
        .supports_denorm_behavior_independence =
            vk12_props.denormBehaviorIndependence != vk::ShaderFloatControlsIndependence::eNone,
        .supports_rounding_mode_independence =
            vk12_props.roundingModeIndependence != vk::ShaderFloatControlsIndependence::eNone,
        .support_fp16_denorm_preserve = bool(vk12_props.shaderDenormPreserveFloat16),
        .support_fp16_denorm_flush = bool(vk12_props.shaderDenormFlushToZeroFloat16),
        .support_fp16_round_to_zero = bool(vk12_props.shaderRoundingModeRTZFloat16),
        .support_fp32_denorm_preserve = bool(vk12_props.shaderDenormPreserveFloat32),
        .support_fp32_denorm_flush = bool(vk12_props.shaderDenormFlushToZeroFloat32),
        .support_fp32_round_to_zero = bool(vk12_props.shaderRoundingModeRTZFloat32),
        .support_fp64_denorm_preserve = bool(vk12_props.shaderDenormPreserveFloat64),
        .support_fp64_denorm_flush = bool(vk12_props.shaderDenormFlushToZeroFloat64),
        .support_fp64_round_to_zero = bool(vk12_props.shaderRoundingModeRTZFloat64),
        .support_fp16_signed_zero_inf_nan_preserve =
            bool(vk12_props.shaderSignedZeroInfNanPreserveFloat16),
        .support_fp32_signed_zero_inf_nan_preserve =
            bool(vk12_props.shaderSignedZeroInfNanPreserveFloat32),
        .support_fp64_signed_zero_inf_nan_preserve =
            bool(vk12_props.shaderSignedZeroInfNanPreserveFloat64),
        .supports_image_load_store_lod = instance_.IsImageLoadStoreLodSupported(),
        .supports_native_cube_calc = instance_.IsAmdGcnShaderSupported(),
        .supports_trinary_minmax = instance_.IsAmdShaderTrinaryMinMaxSupported(),
        .supports_buffer_fp32_atomic_min_max =
            instance_.IsShaderAtomicFloatBuffer32MinMaxSupported(),
        .supports_image_fp32_atomic_min_max = instance_.IsShaderAtomicFloatImage32MinMaxSupported(),
        .supports_buffer_int64_atomics = instance_.IsBufferInt64AtomicsSupported(),
        .supports_shared_int64_atomics = instance_.IsSharedInt64AtomicsSupported(),
        .supports_workgroup_explicit_memory_layout =
            instance_.IsWorkgroupMemoryExplicitLayoutSupported(),
        .supports_amd_shader_explicit_vertex_parameter =
            instance_.IsAmdShaderExplicitVertexParameterSupported(),
        .supports_fragment_shader_barycentric = instance_.IsFragmentShaderBarycentricSupported(),
        .needs_manual_interpolation = instance.IsFragmentShaderBarycentricSupported() &&
                                      instance.GetDriverID() == vk::DriverId::eNvidiaProprietary,
        .needs_lds_barriers = !instance.IsSubgroupSize64Supported(),
        .needs_buffer_offsets = instance.StorageMinAlignment() > 4,
        .needs_unorm_fixup = instance.GetDriverID() == vk::DriverId::eMesaKosmickrisp,
        .needs_clip_distance_emulation = instance.GetDriverID() == vk::DriverId::eNvidiaProprietary,
        .supports_shader_stencil_export = instance_.IsShaderStencilExportSupported(),
    };
#ifdef ME1_PC_PIPELINE_CACHE_OVERLAY
    if(const char* variant=std::getenv("T8_TEST_PROFILE_VARIANT");variant && *variant=='1') --profile.max_viewport_width;
#endif
    Storage::DataBase::Instance().Open(&profile,sizeof(profile));
    std::vector<u8> vkpc_blob{};
    {
        std::filesystem::path base_dir = Common::FS::GetUserPath(Common::FS::PathType::CacheDir);
#ifndef __SWITCH__
        if (const char* env = std::getenv("ME1_T8_CACHE_DIR"); env && *env) {
            base_dir = std::filesystem::path(env);
        }
#endif
        const auto vkpc_path = Storage::DataBase::Instance().Directory() / "vkpc.bin";
        std::vector<unsigned char> raw;
        if(T8::Cache::HasBuild() && Storage::DataBase::Instance().IsOpened() && T8::Cache::Read(vkpc_path,raw) && raw.size()>=32) {
                    u32 hdr_size{}, hdr_ver{}, vendor{}, dev{};
                    std::memcpy(&hdr_size, raw.data() + 0, 4);
                    std::memcpy(&hdr_ver, raw.data() + 4, 4);
                    std::memcpy(&vendor, raw.data() + 8, 4);
                    std::memcpy(&dev, raw.data() + 12, 4);
                    const auto props = instance.GetPhysicalDevice().getProperties();
                    if (hdr_size == 32 && hdr_ver == 1 && vendor == props.vendorID &&
                        dev == props.deviceID &&
                        std::memcmp(raw.data() + 16, props.pipelineCacheUUID.data(), 16) == 0) {
                        vkpc_blob = std::move(raw);
                        LOG_INFO(Render_Vulkan, "Loaded VkPipelineCache blob ({} bytes)", vkpc_blob.size());
                    } else {
                        LOG_WARNING(Render_Vulkan, "Ignoring incompatible/corrupted vkpc.bin (hdr={}, ver={}, vendor={:#x}, dev={:#x})",
                                    hdr_size, hdr_ver, vendor, dev);
                    }
        } else LOG_WARNING(Render_Vulkan,"Ignoring cache identity/size/read: vkpc.bin");
    }
    vk::PipelineCacheCreateInfo pc_ci{};
    if (!vkpc_blob.empty()) {
        pc_ci.initialDataSize = vkpc_blob.size();
        pc_ci.pInitialData = vkpc_blob.data();
    }
    #ifdef __SWITCH__
    (void)lift_session_phase("vk_pipeline_cache","createPipelineCacheUnique");
    #endif
    auto [cache_result, cache] = instance.GetDevice().createPipelineCacheUnique(pc_ci);
    if (cache_result != vk::Result::eSuccess && !vkpc_blob.empty()) {
        LOG_WARNING(Render_Vulkan, "createPipelineCacheUnique failed with vkpc.bin ({}), falling back to empty cache",
                    vk::to_string(cache_result));
        #ifdef __SWITCH__
        (void)lift_session_phase("vk_pipeline_cache","createPipelineCacheUnique");
        #endif
        auto [fallback_rc, fallback_cache] = instance.GetDevice().createPipelineCacheUnique({});
        cache_result = fallback_rc;
        cache = std::move(fallback_cache);
    }
    #ifdef __SWITCH__
    if (cache_result != vk::Result::eSuccess) (void)lift_session_failure("vk_pipeline_cache","createPipelineCacheUnique",static_cast<int32_t>(cache_result),0,-1,0);
    #endif
    ASSERT_MSG(cache_result == vk::Result::eSuccess, "Failed to create pipeline cache: {}",
               vk::to_string(cache_result));
    pipeline_cache = std::move(cache);

    WarmUp();
}

PipelineCache::~PipelineCache() = default;

static constexpr u32 PackVsOutputMiscMask(const AmdGpu::VsOutputControl& ctl) noexcept {
    return (u32(ctl.vs_out_misc_enable) << 0) | (u32(ctl.vs_out_ccdist0_enable) << 1) |
           (u32(ctl.vs_out_ccdist1_enable) << 2) | (u32(ctl.use_vtx_point_size) << 3) |
           (u32(ctl.use_vtx_edge_flag) << 4) | (u32(ctl.use_vtx_gs_cut_flag) << 5) |
           (u32(ctl.use_vtx_kill_flag) << 6) | (u32(ctl.use_vtx_render_target_idx) << 7) |
           (u32(ctl.use_vtx_viewport_idx) << 8);
}

static constexpr u64 PackProgramSettings(const AmdGpu::ShaderProgram& pgm) noexcept {
    const auto& s = pgm.settings;
    return (u64(s.num_user_regs) << 0) | (u64(s.vgpr_comp_cnt) << 6) | (u64(s.num_vgprs) << 8) |
           (u64(u32(s.fp_denorm_mode32)) << 16) | (u64(u32(s.fp_denorm_mode64)) << 18) |
           (u64(u32(s.fp_round_mode32)) << 20) | (u64(u32(s.fp_round_mode64)) << 22) |
           (u64(s.oc_lds_en) << 24);
}

void PipelineCache::InvalidateMemory(VAddr, u64) {
    AmdGpu::InvalidateBinaryInfoCache();
    Shader::Gcn::InvalidateFetchShaderCache();
    InvalidateLastGraphicsPipeline();
}

void PipelineCache::InvalidateLastGraphicsPipeline() noexcept {
    invalidate_epoch.fetch_add(1, std::memory_order_release);
    last_graphics.Invalidate();
}

const GraphicsPipeline* PipelineCache::TryGetLastGraphicsPipeline() {
    if (!last_graphics.valid) {
        return nullptr;
    }
    const u64 cur_epoch = invalidate_epoch.load(std::memory_order_acquire);
    if (last_graphics.epoch != cur_epoch) {
        return nullptr;
    }
    const auto& regs = liverpool->regs;
    const auto& s = last_graphics;

    if (regs.stage_enable.raw != s.stage_enable_raw) {
        return nullptr;
    }
    const bool db_depth_valid = regs.depth_buffer.DepthValid();
    const bool db_stencil_valid = regs.depth_buffer.StencilValid();
    if (db_depth_valid != s.db_depth_valid || db_stencil_valid != s.db_stencil_valid) {
        return nullptr;
    }
    if (db_depth_valid && regs.depth_buffer.z_info.format != s.z_format) {
        return nullptr;
    }
    if (db_stencil_valid && regs.depth_buffer.stencil_info.format != s.stencil_format) {
        return nullptr;
    }
    if ((db_depth_valid || db_stencil_valid) &&
        static_cast<u8>(regs.depth_buffer.NumSamples()) != s.depth_samples) {
        return nullptr;
    }
    if (static_cast<bool>(regs.depth_render_override.disable_viewport_clamp) !=
            s.disable_viewport_clamp ||
        regs.clipper_control.ZclipEnable() != s.depth_clip_enable ||
        regs.clipper_control.clip_space != s.clip_space ||
        regs.IsClipDisabled() != s.clip_disable ||
        regs.clipper_control.user_clip_plane_enable != s.user_clip_plane_enable ||
        regs.polygon_control.provoking_vtx_last != s.provoking_vtx_last ||
        regs.polygon_control.PolyMode() != s.polygon_mode ||
        regs.primitive_type != s.prim_type || regs.color_control.rop3 != s.logic_op ||
        regs.color_control.mode != s.color_mode ||
        regs.color_shader_mask.raw != s.cb_shader_mask_raw ||
        regs.color_target_mask.raw != s.color_target_mask_raw ||
        regs.color_export_format.raw != s.color_export_format_raw ||
        regs.vs_output_control.clip_distance_enable != s.vs_output_clip_dist_enable ||
        regs.vs_output_control.cull_distance_enable != s.vs_output_cull_dist_enable ||
        PackVsOutputMiscMask(regs.vs_output_control) != s.vs_output_misc_mask ||
        regs.vgt_instance_step_rate_0 != s.step_rate_0 ||
        regs.vgt_instance_step_rate_1 != s.step_rate_1) {
        return nullptr;
    }
    if (regs.stage_enable.hs_en) {
        if (regs.ls_hs_config.hs_input_control_points != s.hs_input_control_points ||
            regs.ls_hs_config.hs_output_control_points != s.hs_output_control_points ||
            regs.tess_config.type != s.tess_type ||
            regs.tess_config.topology != s.tess_topology ||
            regs.tess_config.partitioning != s.tess_partitioning) {
            return nullptr;
        }
    }
    if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::EsGs ||
        regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::LsHsEsGs) {
        if (std::bit_cast<u32>(regs.vgt_gs_mode) != s.gs_mode ||
            regs.vgt_strmout_config.raw != s.strmout_config_raw ||
            regs.vgt_esgs_ring_itemsize != s.esgs_ring_itemsize ||
            regs.vgt_gs_vert_itemsize[0] != s.gs_vert_itemsize0 ||
            std::bit_cast<u32>(regs.vgt_gs_out_prim_type) != s.gs_out_prim_type_raw ||
            static_cast<u32>(regs.vgt_gs_max_vert_out) != s.gs_max_vert_out ||
            std::bit_cast<u32>(regs.vgt_gs_instance_cnt) != s.gs_instance_cnt_raw) {
            return nullptr;
        }
        if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::EsGs) {
            const auto* vs_copy_code = regs.vs_program.Address<u32*>();
            if (!vs_copy_code || regs.vs_program.address != s.vs_copy_addr ||
                AmdGpu::SearchBinaryInfo(vs_copy_code).shader_hash != s.vs_copy_hash) {
                return nullptr;
            }
        }
    }
    if (s.color_mode != AmdGpu::ColorControl::OperationMode::Disable) {
        for (u32 cb = 0; cb < AmdGpu::NUM_COLOR_BUFFERS; ++cb) {
            const auto& col_buf = regs.color_buffers[cb];
            const auto& cached_cb = s.color_buffers[cb];
            const bool active = static_cast<bool>(col_buf);
            if (active != cached_cb.active) {
                return nullptr;
            }
            if (active) {
                if (col_buf.info.format != cached_cb.format ||
                    col_buf.info.number_type != cached_cb.number_type ||
                    static_cast<u32>(col_buf.info.comp_swap) != cached_cb.comp_swap ||
                    static_cast<bool>(col_buf.info.blend_bypass) != cached_cb.blend_bypass ||
                    static_cast<u8>(col_buf.attrib.num_fragments_log2) !=
                        cached_cb.num_fragments_log2 ||
                    !(regs.blend_control[cb] == cached_cb.blend_control)) {
                    return nullptr;
                }
            }
        }
    }
    if (s.stages[u32(LogicalStage::Fragment)].active) {
        const u8 mrtz_mask =
            regs.depth_shader_control.z_export_enable |
            ((regs.depth_shader_control.stencil_op_val_export_enable |
              regs.depth_shader_control.stencil_test_val_export_enable)
             << 1) |
            (regs.depth_shader_control.mask_export_enable << 2) |
            (regs.depth_shader_control.coverage_to_mask_enable << 3);
        if (!(regs.ps_input_ena == s.ps_input_ena) ||
            !(regs.ps_input_addr == s.ps_input_addr) ||
            regs.num_interp != s.num_interp ||
            regs.z_export_format != s.z_export_format ||
            mrtz_mask != s.mrtz_mask) {
            return nullptr;
        }
        for (u32 i = 0; i < regs.num_interp; ++i) {
            const auto& in = regs.ps_inputs[i];
            const auto& cin = s.ps_inputs[i];
            if (in.input_offset != cin.input_offset ||
                static_cast<bool>(in.use_default) != cin.use_default ||
                static_cast<bool>(in.flat_shade) != cin.flat_shade ||
                in.default_value != cin.default_value) {
                return nullptr;
            }
        }
    }

    // Validate all active shader stage programs before checking/refreshing specializations.
    bool any_user_data_changed = false;
    bool any_fetch_or_srt = false;
    for (size_t l = 0; l < MaxShaderStages; ++l) {
        const auto& st = s.stages[l];
        if (l == u32(LogicalStage::Fragment)) {
            const bool ps_en = regs.stage_enable.IsStageEnabled(u32(Stage::Fragment));
            const auto* ps_pgm = ps_en ? regs.ProgramForStage(u32(Stage::Fragment)) : nullptr;
            const bool ps_active = ps_pgm && ps_pgm->Address<u32*>();
            if (ps_active != st.active) {
                return nullptr;
            }
            if (!ps_active) {
                continue;
            }
        } else if (!st.active) {
            continue;
        }
        const auto* pgm = regs.ProgramForStage(u32(st.stage_in));
        const auto* code = pgm ? pgm->Address<u32*>() : nullptr;
        if (!code || pgm->address != st.pgm_addr || PackProgramSettings(*pgm) != st.settings_bits ||
            !st.program || st.perm_idx >= st.program->modules.size()) {
            return nullptr;
        }
        const auto& bininfo = AmdGpu::SearchBinaryInfo(code);
        if (bininfo.shader_hash != st.shader_hash) {
            return nullptr;
        }
        if (pgm->user_data != st.user_data) {
            any_user_data_changed = true;
        }
        if (st.program->info.has_fetch_shader || !st.program->info.srt_info.program.empty()) {
            any_fetch_or_srt = true;
        }
    }

    if (any_user_data_changed || any_fetch_or_srt || s.has_tess_constants) {
        for (size_t l = 0; l < MaxShaderStages; ++l) {
            auto& st = last_graphics.stages[l];
            if (!st.active) {
                continue;
            }
            const auto* pgm = regs.ProgramForStage(u32(st.stage_in));
            auto& info = st.program->info;
            info.pgm_base = VAddr(pgm->address) << 8;
            info.user_data = pgm->user_data;
            info.RefreshFlatBuf();
            if (!st.program->modules[st.perm_idx].spec.MatchesInfo(info)) {
                return nullptr;
            }
        }
        if (s.has_tess_constants) {
            const auto* hull_prog = s.stages[u32(LogicalStage::TessellationControl)].program;
            Shader::TessellationDataConstantBuffer cur_tess{};
            hull_prog->info.ReadTessConstantBuffer(cur_tess);
            if (std::memcmp(&cur_tess, &s.tess_constants, sizeof(cur_tess)) != 0) {
                return nullptr;
            }
        }
        if (s.has_vbuf_formats && !instance.IsVertexInputDynamicState()) {
            const auto& vs_stage = s.stages[u32(LogicalStage::Vertex)];
            const auto& spec = vs_stage.program->modules[vs_stage.perm_idx].spec;
            if (!spec.fetch_shader_data) {
                return nullptr;
            }
            u32 vertex_binding = 0;
            for (const auto& attrib : spec.fetch_shader_data->attributes) {
                const auto buffer = attrib.GetSharp(vs_stage.program->info);
                if (Vulkan::LiverpoolToVK::SurfaceFormat(buffer.GetDataFmt(),
                                                         buffer.GetNumberFmt()) !=
                    s.vbuf_formats[vertex_binding++]) {
                    return nullptr;
                }
            }
        }
        for (size_t l = 0; l < MaxShaderStages; ++l) {
            auto& st = last_graphics.stages[l];
            if (st.active) {
                st.user_data = regs.ProgramForStage(u32(st.stage_in))->user_data;
            }
        }
    }

    ++r11_stats.fast_path_hits;
#ifdef __SWITCH__
    t33_graphics(last_graphics.pipeline_hash);
#endif
    return last_graphics.pipeline;
}

void PipelineCache::UpdateLastGraphicsPipeline(const GraphicsPipeline* pipeline,
                                               u64 pipeline_hash) {
    const auto& regs = liverpool->regs;
    auto& s = last_graphics;
    s.valid = true;
    s.epoch = invalidate_epoch.load(std::memory_order_acquire);
    s.pipeline_hash = pipeline_hash;
    s.pipeline = pipeline;
    s.stage_enable_raw = regs.stage_enable.raw;
    s.db_depth_valid = regs.depth_buffer.DepthValid();
    s.db_stencil_valid = regs.depth_buffer.StencilValid();
    s.z_format = s.db_depth_valid ? regs.depth_buffer.z_info.format
                                  : AmdGpu::DepthBuffer::ZFormat::Invalid;
    s.stencil_format = s.db_stencil_valid ? regs.depth_buffer.stencil_info.format
                                          : AmdGpu::DepthBuffer::StencilFormat::Invalid;
    s.depth_samples =
        (s.db_depth_valid || s.db_stencil_valid) ? static_cast<u8>(regs.depth_buffer.NumSamples()) : 1;
    s.disable_viewport_clamp = static_cast<bool>(regs.depth_render_override.disable_viewport_clamp);
    s.depth_clip_enable = regs.clipper_control.ZclipEnable();
    s.clip_space = regs.clipper_control.clip_space;
    s.clip_disable = regs.IsClipDisabled();
    s.user_clip_plane_enable = regs.clipper_control.user_clip_plane_enable;
    s.provoking_vtx_last = regs.polygon_control.provoking_vtx_last;
    s.polygon_mode = regs.polygon_control.PolyMode();
    s.prim_type = regs.primitive_type;
    s.logic_op = regs.color_control.rop3;
    s.color_mode = regs.color_control.mode;
    s.cb_shader_mask_raw = regs.color_shader_mask.raw;
    s.color_target_mask_raw = regs.color_target_mask.raw;
    s.color_export_format_raw = regs.color_export_format.raw;
    s.vs_output_clip_dist_enable = regs.vs_output_control.clip_distance_enable;
    s.vs_output_cull_dist_enable = regs.vs_output_control.cull_distance_enable;
    s.vs_output_misc_mask = PackVsOutputMiscMask(regs.vs_output_control);
    s.step_rate_0 = regs.vgt_instance_step_rate_0;
    s.step_rate_1 = regs.vgt_instance_step_rate_1;
    s.hs_input_control_points = regs.ls_hs_config.hs_input_control_points;
    s.hs_output_control_points = regs.ls_hs_config.hs_output_control_points;
    s.tess_type = regs.tess_config.type;
    s.tess_topology = regs.tess_config.topology;
    s.tess_partitioning = regs.tess_config.partitioning;
    s.gs_mode = std::bit_cast<u32>(regs.vgt_gs_mode);
    s.strmout_config_raw = regs.vgt_strmout_config.raw;
    s.esgs_ring_itemsize = regs.vgt_esgs_ring_itemsize;
    s.gs_vert_itemsize0 = regs.vgt_gs_vert_itemsize[0];
    s.gs_out_prim_type_raw = std::bit_cast<u32>(regs.vgt_gs_out_prim_type);
    s.gs_max_vert_out = regs.vgt_gs_max_vert_out;
    s.gs_instance_cnt_raw = std::bit_cast<u32>(regs.vgt_gs_instance_cnt);
    if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::EsGs) {
        const auto* vs_copy_code = regs.vs_program.Address<u32*>();
        s.vs_copy_addr = regs.vs_program.address;
        s.vs_copy_hash = vs_copy_code ? AmdGpu::SearchBinaryInfo(vs_copy_code).shader_hash : 0;
    } else {
        s.vs_copy_addr = 0;
        s.vs_copy_hash = 0;
    }
    s.ps_input_ena = regs.ps_input_ena;
    s.ps_input_addr = regs.ps_input_addr;
    s.num_interp = regs.num_interp;
    s.z_export_format = regs.z_export_format;
    s.mrtz_mask =
        regs.depth_shader_control.z_export_enable |
        ((regs.depth_shader_control.stencil_op_val_export_enable |
          regs.depth_shader_control.stencil_test_val_export_enable)
         << 1) |
        (regs.depth_shader_control.mask_export_enable << 2) |
        (regs.depth_shader_control.coverage_to_mask_enable << 3);
    for (u32 i = 0; i < regs.num_interp; ++i) {
        const auto& in = regs.ps_inputs[i];
        s.ps_inputs[i] = {
            .input_offset = static_cast<u8>(in.input_offset),
            .use_default = static_cast<bool>(in.use_default),
            .flat_shade = static_cast<bool>(in.flat_shade),
            .default_value = static_cast<u8>(in.default_value),
        };
    }
    for (u32 cb = 0; cb < AmdGpu::NUM_COLOR_BUFFERS; ++cb) {
        const auto& col_buf = regs.color_buffers[cb];
        auto& dst = s.color_buffers[cb];
        dst.active = static_cast<bool>(col_buf);
        if (dst.active) {
            dst.format = col_buf.info.format;
            dst.number_type = col_buf.info.number_type;
            dst.comp_swap = static_cast<u32>(col_buf.info.comp_swap);
            dst.blend_bypass = static_cast<bool>(col_buf.info.blend_bypass);
            dst.num_fragments_log2 = static_cast<u8>(col_buf.attrib.num_fragments_log2);
            dst.blend_control = regs.blend_control[cb];
        }
    }
    for (size_t l = 0; l < MaxShaderStages; ++l) {
        auto& dst = s.stages[l];
        dst = {};
        Program* prog = last_bound_programs[l];
        if (!prog) {
            continue;
        }
        const auto stage_in = prog->info.stage;
        const auto* pgm = regs.ProgramForStage(u32(stage_in));
        if (!pgm || !pgm->Address<u32*>()) {
            s.Invalidate();
            return;
        }
        dst.active = true;
        dst.stage_in = stage_in;
        dst.program = prog;
        dst.perm_idx = last_bound_perms[l];
        dst.pgm_addr = pgm->address;
        dst.settings_bits = PackProgramSettings(*pgm);
        dst.shader_hash = prog->info.pgm_hash;
        dst.user_data = pgm->user_data;
    }
    s.has_tess_constants = regs.stage_enable.hs_en &&
                           s.stages[u32(LogicalStage::TessellationControl)].active;
    if (s.has_tess_constants) {
        s.stages[u32(LogicalStage::TessellationControl)].program->info.ReadTessConstantBuffer(
            s.tess_constants);
    }
    s.vbuf_formats = graphics_key.vertex_buffer_formats;
    const auto& vs_st = s.stages[u32(LogicalStage::Vertex)];
    s.has_vbuf_formats = vs_st.active && vs_st.program &&
                         vs_st.perm_idx < vs_st.program->modules.size() &&
                         vs_st.program->modules[vs_st.perm_idx].spec.fetch_shader_data.has_value();
}

const GraphicsPipeline* PipelineCache::GetGraphicsPipeline() {
    T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
    if (const auto* cached = TryGetLastGraphicsPipeline()) {
        return cached;
    }
    ++r11_stats.fast_path_misses;
    if (!RefreshGraphicsKey()) {
        last_graphics.Invalidate();
        return nullptr;
    }
    const auto pipeline_hash = std::hash<GraphicsPipelineKey>{}(graphics_key);
    ++r11_stats.graphics_xxh3_calls;
#ifdef __SWITCH__
    t33_graphics(pipeline_hash);
#endif
    auto it = graphics_pipelines.find(graphics_key, pipeline_hash);
    if (it == graphics_pipelines.end()) {
        ++r11_stats.graphics_cache_misses;
        LOG_INFO(Render_Vulkan, "Compiling graphics pipeline {:#x}", pipeline_hash);

        GraphicsPipeline::SerializationSupport sdata{};
        auto pipeline = std::make_unique<GraphicsPipeline>(
            instance, scheduler, desc_heap, profile, graphics_key, *pipeline_cache, infos,
            runtime_infos, fetch_shader, modules, sdata, false);
        it = graphics_pipelines.emplace(graphics_key, std::move(pipeline)).first;

        RegisterPipelineData(graphics_key, pipeline_hash, sdata);
        ++num_new_pipelines;
        T521::pipelines.fetch_add(1,std::memory_order_relaxed);

        if (EmulatorSettings.IsShaderCollect()) {
            for (auto stage = 0; stage < MaxShaderStages; ++stage) {
                if (infos[stage]) {
                    auto& m = modules[stage];
                    module_related_pipelines[m].emplace_back(graphics_key);
                }
            }
        }
        fetch_shader.reset();
    } else {
        ++r11_stats.graphics_cache_hits;
    }
    const GraphicsPipeline* result = it->second.get();
    UpdateLastGraphicsPipeline(result, pipeline_hash);
    return result;
}

const ComputePipeline* PipelineCache::GetComputePipeline() {
    T8_CP_PROF_SCOPE(PipelineCache_GetComputePipeline);
    if (!RefreshComputeKey()) {
        return nullptr;
    }
    const auto pipeline_hash = std::hash<ComputePipelineKey>{}(compute_key);
#ifdef __SWITCH__
    t33_compute(pipeline_hash);
#endif
    auto it = compute_pipelines.find(compute_key, pipeline_hash);
    if (it == compute_pipelines.end()) {
        LOG_INFO(Render_Vulkan, "Compiling compute pipeline {:#x}", pipeline_hash);

        ComputePipeline::SerializationSupport sdata{};
        auto pipeline = std::make_unique<ComputePipeline>(
            instance, scheduler, desc_heap, profile, *pipeline_cache, compute_key, *infos[0],
            modules[0], sdata, false);
        it = compute_pipelines.emplace(compute_key, std::move(pipeline)).first;
        RegisterPipelineData(compute_key, sdata);
        ++num_new_pipelines;
        T521::pipelines.fetch_add(1,std::memory_order_relaxed);

        if (EmulatorSettings.IsShaderCollect()) {
            auto& m = modules[0];
            module_related_pipelines[m].emplace_back(compute_key);
        }
    }
    return it->second.get();
}

bool PipelineCache::RefreshGraphicsKey() {
    T8_CP_PROF_SCOPE(PipelineCache_RefreshGraphicsKey);
    std::memset(&graphics_key, 0, sizeof(GraphicsPipelineKey));
    const auto& regs = liverpool->regs;
    auto& key = graphics_key;

    const bool db_enabled = regs.depth_buffer.DepthValid() || regs.depth_buffer.StencilValid();

    key.z_format = regs.depth_buffer.DepthValid() ? regs.depth_buffer.z_info.format
                                                  : AmdGpu::DepthBuffer::ZFormat::Invalid;
    key.stencil_format = regs.depth_buffer.StencilValid()
                             ? regs.depth_buffer.stencil_info.format
                             : AmdGpu::DepthBuffer::StencilFormat::Invalid;
    key.depth_clamp_enable = !regs.depth_render_override.disable_viewport_clamp;
    key.depth_clip_enable = regs.clipper_control.ZclipEnable();
    key.clip_space = regs.clipper_control.clip_space;
    key.provoking_vtx_last = regs.polygon_control.provoking_vtx_last;
    key.prim_type = regs.primitive_type;
    key.polygon_mode = regs.polygon_control.PolyMode();
    key.patch_control_points =
        regs.stage_enable.hs_en ? regs.ls_hs_config.hs_input_control_points : 0;
    key.logic_op = regs.color_control.rop3;
    key.depth_samples = db_enabled ? regs.depth_buffer.NumSamples() : 1;
    key.num_samples = key.depth_samples;
    key.cb_shader_mask = regs.color_shader_mask;

    const bool skip_cb_binding =
        regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Disable;

    // First pass to fill render target information needed by shader recompiler
    const auto mrt_remap = Shader::BuildMrtRemap(regs);
    for (u32 slot = 0; slot < 8 && !skip_cb_binding; ++slot) {
        const u32 cb = mrt_remap[slot];
        if (cb >= 8) continue;
        const auto& col_buf = regs.color_buffers[cb];
        if (!col_buf || !regs.color_target_mask.GetMask(cb)) {
            // No attachment bound or writing to it is disabled.
            continue;
        }

        // Fill color target information
        auto& color_buffer = key.color_buffers[cb];
        color_buffer.data_format = col_buf.GetDataFmt();
        color_buffer.num_format = col_buf.GetNumberFmt();
        color_buffer.num_conversion = col_buf.GetNumberConversion();
        color_buffer.export_format = regs.color_export_format.GetFormat(slot);
        color_buffer.swizzle = col_buf.Swizzle();
    }

    // Compile and bind shader stages
    if (!RefreshGraphicsStages()) {
        return false;
    }

    // Second pass to mask out render targets not written by shader and fill remaining info
    u8 color_samples = 0;
    bool all_color_samples_same = true;
    for (s32 cb = 0; cb < key.num_color_attachments && !skip_cb_binding; ++cb) {
        const auto& col_buf = regs.color_buffers[cb];
        const u32 target_mask = regs.color_target_mask.GetMask(cb);
        if (!col_buf || !target_mask) {
            continue;
        }
        if ((key.mrt_mask & (1u << cb)) == 0) {
            std::memset(&key.color_buffers[cb], 0, sizeof(Shader::PsColorBuffer));
            continue;
        }

        // Fill color blending information
        if (regs.blend_control[cb].enable && !col_buf.info.blend_bypass) {
            key.blend_controls[cb] = regs.blend_control[cb];
        }

        // Apply swizzle to target mask
        key.write_masks[cb] =
            vk::ColorComponentFlags{key.color_buffers[cb].swizzle.ApplyMask(target_mask)};

        // Fill color samples
        const u8 prev_color_samples = std::exchange(color_samples, col_buf.NumSamples());
        all_color_samples_same &= color_samples == prev_color_samples || prev_color_samples == 0;
        key.color_samples[cb] = color_samples;
        key.num_samples = std::max(key.num_samples, color_samples);
    }

    // Force all color samples to match depth samples to avoid unsupported MSAA configuration
    if (color_samples != 0) {
        const bool depth_mismatch = db_enabled && color_samples != key.depth_samples;
        if (!all_color_samples_same && !instance.IsMixedAnySamplesSupported() ||
            all_color_samples_same && depth_mismatch && !instance.IsMixedDepthSamplesSupported()) {
            key.color_samples.fill(key.depth_samples);
            key.num_samples = key.depth_samples;
        }
    }

    return true;
}

bool PipelineCache::RefreshGraphicsStages() {
    T8_CP_PROF_SCOPE(PipelineCache_RefreshGraphicsStages);
    const auto& regs = liverpool->regs;
    auto& key = graphics_key;
    fetch_shader = std::nullopt;

    Shader::Backend::Bindings binding{};
    const auto bind_stage = [&](Shader::Stage stage_in, Shader::LogicalStage stage_out) -> bool {
        const auto stage_in_idx = static_cast<u32>(stage_in);
        const auto stage_out_idx = static_cast<u32>(stage_out);
        if (!regs.stage_enable.IsStageEnabled(stage_in_idx)) {
            key.stage_hashes[stage_out_idx] = 0;
            infos[stage_out_idx] = nullptr;
            return false;
        }

        const auto* pgm = regs.ProgramForStage(stage_in_idx);
        if (!pgm || !pgm->Address<u32*>()) {
            key.stage_hashes[stage_out_idx] = 0;
            infos[stage_out_idx] = nullptr;
            return false;
        }

        const auto params = AmdGpu::GetParams(*pgm);
        std::optional<Shader::Gcn::FetchShaderData> fetch_shader_;
        std::tie(infos[stage_out_idx], modules[stage_out_idx], fetch_shader_,
                 key.stage_hashes[stage_out_idx]) =
            GetProgram(stage_in, stage_out, params, binding);
        if (fetch_shader_) {
            fetch_shader = fetch_shader_;
        }
        return true;
    };

    infos.fill(nullptr);
    modules.fill(nullptr);
    last_bound_programs.fill(nullptr);
    last_bound_perms.fill(0);

    bind_stage(Stage::Fragment, LogicalStage::Fragment);

    const auto* fs_info = infos[static_cast<u32>(LogicalStage::Fragment)];
    key.mrt_mask = fs_info ? fs_info->mrt_mask : 0u;
    key.num_color_attachments = std::bit_width(key.mrt_mask);

    switch (regs.stage_enable.raw) {
    case AmdGpu::ShaderStageEnable::VgtStages::EsGs:
        if (!instance.IsGeometryStageSupported()) {
            LOG_WARNING(Render_Vulkan, "Geometry shader stage unsupported, skipping");
            return false;
        }
        if (regs.vgt_gs_mode.onchip || regs.vgt_strmout_config.raw) {
            LOG_WARNING(Render_Vulkan, "Geometry shader features unsupported, skipping");
            return false;
        }
        if (!bind_stage(Stage::Export, LogicalStage::Vertex)) {
            return false;
        }
        if (!bind_stage(Stage::Geometry, LogicalStage::Geometry)) {
            return false;
        }
        break;
    case AmdGpu::ShaderStageEnable::VgtStages::LsHs:
        if (!instance.IsTessellationSupported()) {
            return false;
        }
        if (!bind_stage(Stage::Hull, LogicalStage::TessellationControl)) {
            return false;
        }
        if (!bind_stage(Stage::Vertex, LogicalStage::TessellationEval)) {
            return false;
        }
        if (!bind_stage(Stage::Local, LogicalStage::Vertex)) {
            return false;
        }
        break;
    case AmdGpu::ShaderStageEnable::VgtStages::LsHsEsGs:
        if (!instance.IsTessellationSupported()) {
            return false;
        }
        if (!instance.IsGeometryStageSupported()) {
            LOG_WARNING(Render_Vulkan, "Geometry shader stage unsupported, skipping");
            return false;
        }
        if (regs.vgt_gs_mode.onchip || regs.vgt_strmout_config.raw) {
            LOG_WARNING(Render_Vulkan, "Geometry shader features unsupported, skipping");
            return false;
        }
        if (!bind_stage(Stage::Hull, LogicalStage::TessellationControl)) {
            return false;
        }
        if (!bind_stage(Stage::Export, LogicalStage::TessellationEval)) {
            return false;
        }
        if (!bind_stage(Stage::Local, LogicalStage::Vertex)) {
            return false;
        }
        if (!bind_stage(Stage::Geometry, LogicalStage::Geometry)) {
            return false;
        }
        break;
    case AmdGpu::ShaderStageEnable::VgtStages::Vs:
        bind_stage(Stage::Vertex, LogicalStage::Vertex);
        break;
    default:
        UNREACHABLE_MSG("unhandled stage_en: {}", (u32)regs.stage_enable.raw);
    }

    const auto* vs_info = infos[static_cast<u32>(Shader::LogicalStage::Vertex)];
    if (vs_info && fetch_shader && !instance.IsVertexInputDynamicState()) {
        // Without vertex input dynamic state, the pipeline needs to specialize on format.
        // Stride will still be handled outside the pipeline using dynamic state.
        u32 vertex_binding = 0;
        for (const auto& attrib : fetch_shader->attributes) {
            const auto& buffer = attrib.GetSharp(*vs_info);
            ASSERT_MSG(vertex_binding < MaxVertexBufferCount,
                       "Vertex attribute binding count exceeded limit: {} >= {}", vertex_binding,
                       MaxVertexBufferCount);
            key.vertex_buffer_formats[vertex_binding++] =
                Vulkan::LiverpoolToVK::SurfaceFormat(buffer.GetDataFmt(), buffer.GetNumberFmt());
        }
    }

    return true;
}

bool PipelineCache::RefreshComputeKey() {
    T8_CP_PROF_SCOPE(PipelineCache_RefreshComputeKey);
    Shader::Backend::Bindings binding{};
    const auto& cs_pgm = liverpool->GetCsRegs();
    const auto cs_params = AmdGpu::GetParams(cs_pgm);
    std::tie(infos[0], modules[0], fetch_shader, compute_key.value) =
        GetProgram(Shader::Stage::Compute, LogicalStage::Compute, cs_params, binding);
    return true;
}

vk::ShaderModule PipelineCache::CompileModule(Shader::Info& info, Shader::RuntimeInfo& runtime_info,
                                              const std::span<const u32>& code, size_t perm_idx,
                                              Shader::Backend::Bindings& binding) {
    T8::Diag::Compiling compiling_scope;
    LOG_INFO(Render_Vulkan, "Compiling {} shader {:#x} {}", info.stage, info.pgm_hash,
             perm_idx != 0 ? "(permutation)" : "");
    DumpShader(code, info.pgm_hash, info.stage, perm_idx, "bin");

    std::fprintf(stderr,"T235_TRANSLATE hash=%016llx perm=%zu\n", (unsigned long long)info.pgm_hash, perm_idx);
    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);
    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);
    DumpShader(spv, info.pgm_hash, info.stage, perm_idx, "spv");

    vk::ShaderModule module;

    auto patch = GetShaderPatch(info.pgm_hash, info.stage, perm_idx, "spv");
    const bool is_patched = patch && EmulatorSettings.IsPatchShaders();
    if (is_patched) {
        LOG_INFO(Loader, "Loaded patch for {} shader {:#x}", info.stage, info.pgm_hash);
        module = CompileSPV(*patch, instance.GetDevice());
    } else {
        module = CompileSPV(spv, instance.GetDevice());
    }

    RegisterShaderBinary(std::move(spv), info.pgm_hash, perm_idx);

    const auto name = GetShaderName(info.stage, info.pgm_hash, perm_idx);
    Vulkan::SetObjectName(instance.GetDevice(), module, name);
    if (EmulatorSettings.IsShaderCollect()) {
        DebugState.CollectShader(name, info.l_stage, module, spv, code,
                                 patch ? *patch : std::span<const u32>{}, is_patched);
    }
    return module;
}

PipelineCache::Result PipelineCache::GetProgram(Stage stage, LogicalStage l_stage,
                                                const Shader::ShaderParams& params,
                                                Shader::Backend::Bindings& binding) {
    auto runtime_info = BuildRuntimeInfo(stage, l_stage);
    auto [it_pgm, new_program] = program_cache.try_emplace(params.hash);
    if (new_program) {
        it_pgm.value() = std::make_unique<Program>(stage, l_stage, params);
        auto& program = it_pgm.value();
        auto start = binding;
        const auto module = CompileModule(program->info, runtime_info, params.code, 0, binding);
        auto spec = Shader::StageSpecialization(program->info, runtime_info, profile, start);
        const auto perm_hash = HashCombine(params.hash, 0);

        RegisterShaderMeta(program->info, spec.fetch_shader_data, spec, perm_hash, 0);
        program->AddPermut(module, std::move(spec));
        last_bound_programs[u32(l_stage)] = program.get();
        last_bound_perms[u32(l_stage)] = 0;
        return std::make_tuple(&program->info, module, program->modules[0].spec.fetch_shader_data,
                               perm_hash);
    }

    auto& program = it_pgm.value();
    auto& info = program->info;
    info.pgm_base = params.Base(); // Needs to be actualized for inline cbuffer address fixup
    info.user_data = params.user_data;
    info.RefreshFlatBuf();

    if (info.l_stage != LogicalStage::TessellationControl &&
        info.l_stage != LogicalStage::TessellationEval) {
        for (size_t i = 0; i < program->modules.size(); ++i) {
            const auto& m = program->modules[i];
            if (m.spec.runtime_info == runtime_info &&
                (m.spec.bitset.none() || m.spec.start == binding) &&
                m.spec.MatchesInfo(info)) {
                last_bound_programs[u32(l_stage)] = program.get();
                last_bound_perms[u32(l_stage)] = static_cast<u32>(i);
                info.AddBindings(binding);
                const u64 perm_hash = HashCombine(params.hash, i);
                return std::make_tuple(&program->info, m.module, m.spec.fetch_shader_data,
                                       perm_hash);
            }
        }
    }

    auto spec = Shader::StageSpecialization(info, runtime_info, profile, binding);

    size_t perm_idx = program->modules.size();
    u64 perm_hash = HashCombine(params.hash, perm_idx);

    vk::ShaderModule module{};

    const auto it = std::ranges::find(program->modules, spec, &Program::Module::spec);
    if (it == program->modules.end()) {
        auto new_info = Shader::Info(stage, l_stage, params);
        module = CompileModule(new_info, runtime_info, params.code, perm_idx, binding);

        RegisterShaderMeta(info, spec.fetch_shader_data, spec, perm_hash, perm_idx);
        program->AddPermut(module, std::move(spec));
    } else {
        info.AddBindings(binding);
        module = it->module;
        perm_idx = std::distance(program->modules.begin(), it);
        perm_hash = HashCombine(params.hash, perm_idx);
    }
    last_bound_programs[u32(l_stage)] = program.get();
    last_bound_perms[u32(l_stage)] = static_cast<u32>(perm_idx);
    return std::make_tuple(&program->info, module,
                           program->modules[perm_idx].spec.fetch_shader_data, perm_hash);
}

std::optional<vk::ShaderModule> PipelineCache::ReplaceShader(vk::ShaderModule module,
                                                             std::span<const u32> spv_code) {
    std::optional<vk::ShaderModule> new_module{};
    for (const auto& [_, program] : program_cache) {
        for (auto& m : program->modules) {
            if (m.module == module) {
                const auto& d = instance.GetDevice();
                d.destroyShaderModule(m.module);
                m.module = CompileSPV(spv_code, d);
                new_module = m.module;
            }
        }
    }
    if (module_related_pipelines.contains(module)) {
        auto& pipeline_keys = module_related_pipelines[module];
        for (auto& key : pipeline_keys) {
            if (std::holds_alternative<GraphicsPipelineKey>(key)) {
                auto& graphics_key = std::get<GraphicsPipelineKey>(key);
                graphics_pipelines.erase(graphics_key);
            } else if (std::holds_alternative<ComputePipelineKey>(key)) {
                auto& compute_key = std::get<ComputePipelineKey>(key);
                compute_pipelines.erase(compute_key);
            }
        }
    }
    InvalidateLastGraphicsPipeline();
    return new_module;
}

std::string PipelineCache::GetShaderName(Shader::Stage stage, u64 hash,
                                         std::optional<size_t> perm) {
    if (perm) {
        return fmt::format("{}_{:#018x}_{}", stage, hash, *perm);
    }
    return fmt::format("{}_{:#018x}", stage, hash);
}

void PipelineCache::DumpShader(std::span<const u32> code, u64 hash, Shader::Stage stage,
                               size_t perm_idx, std::string_view ext) {
    if (!EmulatorSettings.IsDumpShaders()) {
        return;
    }

    using namespace Common::FS;
    const auto dump_dir = GetUserPath(PathType::ShaderDir) / "dumps";
    if (!std::filesystem::exists(dump_dir)) {
        std::filesystem::create_directories(dump_dir);
    }
    const auto filename = fmt::format("{}.{}", GetShaderName(stage, hash, perm_idx), ext);
    const auto file = IOFile{dump_dir / filename, FileAccessMode::Create};
    file.WriteSpan(code);
}

std::optional<std::vector<u32>> PipelineCache::GetShaderPatch(u64 hash, Shader::Stage stage,
                                                              size_t perm_idx,
                                                              std::string_view ext) {

    using namespace Common::FS;
    const auto patch_dir = GetUserPath(PathType::ShaderDir) / "patch";
    if (!std::filesystem::exists(patch_dir)) {
        std::filesystem::create_directories(patch_dir);
    }
    const auto filename = fmt::format("{}.{}", GetShaderName(stage, hash, perm_idx), ext);
    const auto filepath = patch_dir / filename;
    if (!std::filesystem::exists(filepath)) {
        return {};
    }
    const auto file = IOFile{patch_dir / filename, FileAccessMode::Read};
    std::vector<u32> code(file.GetSize() / sizeof(u32));
    file.Read(code);
    return code;
}
} // namespace Vulkan

#else
// SPDX-FileCopyrightText: Copyright 2024-2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include <ranges>

#include "common/hash.h"
#include "common/io_file.h"
#include "common/path_util.h"
#include "core/debug_state.h"
#include "core/emulator_settings.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/runtime_info.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/cache_storage.h"
#include "video_core/renderer_vulkan/liverpool_to_vk.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_pipeline_serialization.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

namespace Vulkan {

using Shader::LogicalStage;
using Shader::Output;
using Shader::Stage;

constexpr static auto SpirvVersion1_6 = 0x00010600U;

constexpr static std::array DescriptorHeapSizes = {
    vk::DescriptorPoolSize{vk::DescriptorType::eUniformBuffer, 512},
    vk::DescriptorPoolSize{vk::DescriptorType::eStorageBuffer, 8192},
    vk::DescriptorPoolSize{vk::DescriptorType::eSampledImage, 8192},
    vk::DescriptorPoolSize{vk::DescriptorType::eStorageImage, 1024},
    vk::DescriptorPoolSize{vk::DescriptorType::eSampler, 1024},
};

static u32 MapOutputs(std::span<Shader::OutputMap, 3> outputs, const AmdGpu::VsOutputControl& ctl) {
    u32 num_outputs = 0;

    if (ctl.vs_out_misc_enable) {
        auto& misc_vec = outputs[num_outputs++];
        misc_vec[0] = ctl.use_vtx_point_size ? Output::PointSize : Output::None;
        misc_vec[1] = ctl.use_vtx_edge_flag
                          ? Output::EdgeFlag
                          : (ctl.use_vtx_gs_cut_flag ? Output::GsCutFlag : Output::None);
        misc_vec[2] =
            ctl.use_vtx_kill_flag
                ? Output::KillFlag
                : (ctl.use_vtx_render_target_idx ? Output::RenderTargetIndex : Output::None);
        misc_vec[3] = ctl.use_vtx_viewport_idx ? Output::ViewportIndex : Output::None;
    }

    if (ctl.vs_out_ccdist0_enable) {
        auto& ccdist0 = outputs[num_outputs++];
        ccdist0[0] = ctl.IsClipDistEnabled(0)
                         ? Output::ClipDist0
                         : (ctl.IsCullDistEnabled(0) ? Output::CullDist0 : Output::None);
        ccdist0[1] = ctl.IsClipDistEnabled(1)
                         ? Output::ClipDist1
                         : (ctl.IsCullDistEnabled(1) ? Output::CullDist1 : Output::None);
        ccdist0[2] = ctl.IsClipDistEnabled(2)
                         ? Output::ClipDist2
                         : (ctl.IsCullDistEnabled(2) ? Output::CullDist2 : Output::None);
        ccdist0[3] = ctl.IsClipDistEnabled(3)
                         ? Output::ClipDist3
                         : (ctl.IsCullDistEnabled(3) ? Output::CullDist3 : Output::None);
    }

    if (ctl.vs_out_ccdist1_enable) {
        auto& ccdist1 = outputs[num_outputs++];
        ccdist1[0] = ctl.IsClipDistEnabled(4)
                         ? Output::ClipDist4
                         : (ctl.IsCullDistEnabled(4) ? Output::CullDist4 : Output::None);
        ccdist1[1] = ctl.IsClipDistEnabled(5)
                         ? Output::ClipDist5
                         : (ctl.IsCullDistEnabled(5) ? Output::CullDist5 : Output::None);
        ccdist1[2] = ctl.IsClipDistEnabled(6)
                         ? Output::ClipDist6
                         : (ctl.IsCullDistEnabled(6) ? Output::CullDist6 : Output::None);
        ccdist1[3] = ctl.IsClipDistEnabled(7)
                         ? Output::ClipDist7
                         : (ctl.IsCullDistEnabled(7) ? Output::CullDist7 : Output::None);
    }

    return num_outputs;
}

const Shader::RuntimeInfo& PipelineCache::BuildRuntimeInfo(Stage stage, LogicalStage l_stage) {
    auto& info = runtime_infos[u32(l_stage)];
    const auto& regs = liverpool->regs;
    const auto BuildCommon = [&](const auto& program) {
        info.num_user_data = program.settings.num_user_regs;
        info.num_input_vgprs = program.settings.vgpr_comp_cnt;
        info.num_allocated_vgprs = program.NumVgprs();
        info.fp_denorm_mode32 = program.settings.fp_denorm_mode32;
        info.fp_denorm_mode16_64 = program.settings.fp_denorm_mode64;
        info.fp_round_mode32 = program.settings.fp_round_mode32;
        info.fp_round_mode16_64 = program.settings.fp_round_mode64;
    };
    info.Initialize(stage);
    switch (stage) {
    case Stage::Local: {
        BuildCommon(regs.ls_program);
        Shader::TessellationDataConstantBuffer tess_constants{};
        const auto* hull_info = infos[u32(Shader::LogicalStage::TessellationControl)];
        hull_info->ReadTessConstantBuffer(tess_constants);
        info.ls_info.ls_stride = tess_constants.ls_stride;
        break;
    }
    case Stage::Hull: {
        BuildCommon(regs.hs_program);
        info.hs_info.num_input_control_points = regs.ls_hs_config.hs_input_control_points;
        info.hs_info.num_threads = regs.ls_hs_config.hs_output_control_points;
        info.hs_info.tess_type = regs.tess_config.type;
        info.hs_info.offchip_lds_enable = regs.hs_program.settings.oc_lds_en;

        // We need to initialize most hs_info fields after finding the V# with tess constants
        break;
    }
    case Stage::Export: {
        BuildCommon(regs.es_program);
        info.es_info.vertex_data_size = regs.vgt_esgs_ring_itemsize;
        if (l_stage == LogicalStage::TessellationEval) {
            info.es_vs_info.tess_type = regs.tess_config.type;
            info.es_vs_info.tess_topology = regs.tess_config.topology;
            info.es_vs_info.tess_partitioning = regs.tess_config.partitioning;
        }
        break;
    }
    case Stage::Vertex: {
        BuildCommon(regs.vs_program);
        info.vs_info.user_clip_plane_mask = regs.clipper_control.user_clip_plane_enable;
        info.vs_info.step_rate_0 = regs.vgt_instance_step_rate_0;
        info.vs_info.step_rate_1 = regs.vgt_instance_step_rate_1;
        info.vs_info.num_outputs = MapOutputs(info.vs_info.outputs, regs.vs_output_control);
        info.vs_info.emulate_depth_negative_one_to_one =
            !instance.IsDepthClipControlSupported() &&
            regs.clipper_control.clip_space == AmdGpu::ClipSpace::MinusWToW;
        info.vs_info.tess_emulated_primitive =
            regs.primitive_type == AmdGpu::PrimitiveType::RectList ||
            regs.primitive_type == AmdGpu::PrimitiveType::QuadList;
        info.vs_info.clip_disable = regs.IsClipDisabled();
        if (l_stage == LogicalStage::TessellationEval) {
            info.es_vs_info.tess_type = regs.tess_config.type;
            info.es_vs_info.tess_topology = regs.tess_config.topology;
            info.es_vs_info.tess_partitioning = regs.tess_config.partitioning;
        }
        break;
    }
    case Stage::Geometry: {
        BuildCommon(regs.gs_program);
        auto& gs_info = info.gs_info;
        gs_info.num_outputs = MapOutputs(gs_info.outputs, regs.vs_output_control);
        gs_info.output_vertices = regs.vgt_gs_max_vert_out;
        gs_info.num_invocations =
            regs.vgt_gs_instance_cnt.IsEnabled() ? regs.vgt_gs_instance_cnt.count : 1;
        if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::LsHsEsGs) {
            gs_info.in_primitive = [&]() {
                switch (regs.tess_config.topology) {
                case AmdGpu::TessellationTopology::Point:
                    return AmdGpu::PrimitiveType::PointList;
                case AmdGpu::TessellationTopology::Line:
                    return AmdGpu::PrimitiveType::LineList;
                case AmdGpu::TessellationTopology::TriangleCw:
                case AmdGpu::TessellationTopology::TriangleCcw:
                    return AmdGpu::PrimitiveType::TriangleList;
                default:
                    UNREACHABLE();
                }
            }();
        } else {
            gs_info.in_primitive = regs.primitive_type;
        }
        for (u32 stream_id = 0; stream_id < Shader::GsMaxOutputStreams; ++stream_id) {
            gs_info.out_primitive[stream_id] =
                regs.vgt_gs_out_prim_type.GetPrimitiveType(stream_id);
        }
        gs_info.in_vertex_data_size = regs.vgt_esgs_ring_itemsize;
        gs_info.out_vertex_data_size = regs.vgt_gs_vert_itemsize[0];
        gs_info.mode = regs.vgt_gs_mode.mode;
        const auto params_vc = AmdGpu::GetParams(regs.vs_program);
        gs_info.vs_copy = params_vc.code;
        gs_info.vs_copy_hash = params_vc.hash;
        DumpShader(gs_info.vs_copy, gs_info.vs_copy_hash, Shader::Stage::Vertex, 0, "copy.bin");
        break;
    }
    case Stage::Fragment: {
        BuildCommon(regs.ps_program);
        info.fs_info.en_flags = regs.ps_input_ena;
        info.fs_info.addr_flags = regs.ps_input_addr;
        info.fs_info.num_inputs = regs.num_interp;
        info.fs_info.z_export_format = regs.z_export_format;
        u8 stencil_ref_export_enable = regs.depth_shader_control.stencil_op_val_export_enable |
                                       regs.depth_shader_control.stencil_test_val_export_enable;
        info.fs_info.mrtz_mask = regs.depth_shader_control.z_export_enable |
                                 (stencil_ref_export_enable << 1) |
                                 (regs.depth_shader_control.mask_export_enable << 2) |
                                 (regs.depth_shader_control.coverage_to_mask_enable << 3);
        const auto& cb0_blend = regs.blend_control[0];
        if (cb0_blend.enable) {
            info.fs_info.dual_source_blending =
                LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.color_dst_factor) ||
                LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.color_src_factor);
            if (cb0_blend.separate_alpha_blend) {
                info.fs_info.dual_source_blending |=
                    LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.alpha_dst_factor) ||
                    LiverpoolToVK::IsDualSourceBlendFactor(cb0_blend.alpha_src_factor);
            }
        } else {
            info.fs_info.dual_source_blending = false;
        }
        const auto& ps_inputs = regs.ps_inputs;
        for (u32 i = 0; i < regs.num_interp; i++) {
            info.fs_info.inputs[i] = {
                .param_index = u8(ps_inputs[i].input_offset),
                .is_default = bool(ps_inputs[i].use_default),
                .is_flat = bool(ps_inputs[i].flat_shade),
                .default_value = u8(ps_inputs[i].default_value),
            };
        }
        info.fs_info.mrt_remap = Shader::BuildMrtRemap(regs);
        for (u32 i = 0; i < Shader::MaxColorBuffers; i++) {
            info.fs_info.color_buffers[i] = graphics_key.color_buffers[i];
        }
        // Lowered user clip planes ride the same emulation path as guest-exported distances, so
        // the fragment side arms whenever the hardware vertex stage lowers them, keeping its input
        // locations in sync with the shifted vertex outputs.
        const bool lowers_user_clip_planes =
            regs.clipper_control.user_clip_plane_enable &&
            !regs.stage_enable.IsStageEnabled(static_cast<u32>(Stage::Geometry));
        info.fs_info.clip_distance_emulation =
            ((regs.vs_output_control.clip_distance_enable &&
              !regs.stage_enable.IsStageEnabled(static_cast<u32>(Stage::Local))) ||
             lowers_user_clip_planes) &&
            profile.needs_clip_distance_emulation;
        break;
    }
    case Stage::Compute: {
        const auto& cs_pgm = liverpool->GetCsRegs();
        info.num_user_data = cs_pgm.settings.num_user_regs;
        info.num_allocated_vgprs = cs_pgm.settings.num_vgprs * 4;
        info.cs_info.workgroup_size = {cs_pgm.num_thread_x.full, cs_pgm.num_thread_y.full,
                                       cs_pgm.num_thread_z.full};
        info.cs_info.tgid_enable = {cs_pgm.IsTgidEnabled(0), cs_pgm.IsTgidEnabled(1),
                                    cs_pgm.IsTgidEnabled(2)};
        info.cs_info.shared_memory_size = cs_pgm.SharedMemSize();
        break;
    }
    default:
        break;
    }
    return info;
}

PipelineCache::PipelineCache(const Instance& instance_, Scheduler& scheduler_,
                             AmdGpu::Liverpool* liverpool_)
    : instance{instance_}, scheduler{scheduler_}, liverpool{liverpool_},
      desc_heap{instance, scheduler.GetMasterSemaphore(), DescriptorHeapSizes} {
    const auto& vk12_props = instance.GetVk12Properties();
    profile = Shader::Profile{
        .max_viewport_width = instance.GetMaxViewportWidth(),
        .max_viewport_height = instance.GetMaxViewportHeight(),
        .max_shared_memory_size = instance.MaxComputeSharedMemorySize(),
        .supported_spirv = SpirvVersion1_6,
        .subgroup_size = instance.SubgroupSize(),
        .support_int8 = instance.IsShaderInt8Supported(),
        .support_int16 = instance.IsShaderInt16Supported(),
        .support_int64 = instance.IsShaderInt64Supported(),
        .support_float16 = instance.IsShaderFloat16Supported(),
        .support_float64 = instance.IsShaderFloat64Supported(),
        .supports_denorm_behavior_independence =
            vk12_props.denormBehaviorIndependence != vk::ShaderFloatControlsIndependence::eNone,
        .supports_rounding_mode_independence =
            vk12_props.roundingModeIndependence != vk::ShaderFloatControlsIndependence::eNone,
        .support_fp16_denorm_preserve = bool(vk12_props.shaderDenormPreserveFloat16),
        .support_fp16_denorm_flush = bool(vk12_props.shaderDenormFlushToZeroFloat16),
        .support_fp16_round_to_zero = bool(vk12_props.shaderRoundingModeRTZFloat16),
        .support_fp32_denorm_preserve = bool(vk12_props.shaderDenormPreserveFloat32),
        .support_fp32_denorm_flush = bool(vk12_props.shaderDenormFlushToZeroFloat32),
        .support_fp32_round_to_zero = bool(vk12_props.shaderRoundingModeRTZFloat32),
        .support_fp64_denorm_preserve = bool(vk12_props.shaderDenormPreserveFloat64),
        .support_fp64_denorm_flush = bool(vk12_props.shaderDenormFlushToZeroFloat64),
        .support_fp64_round_to_zero = bool(vk12_props.shaderRoundingModeRTZFloat64),
        .support_fp16_signed_zero_inf_nan_preserve =
            bool(vk12_props.shaderSignedZeroInfNanPreserveFloat16),
        .support_fp32_signed_zero_inf_nan_preserve =
            bool(vk12_props.shaderSignedZeroInfNanPreserveFloat32),
        .support_fp64_signed_zero_inf_nan_preserve =
            bool(vk12_props.shaderSignedZeroInfNanPreserveFloat64),
        .supports_image_load_store_lod = instance_.IsImageLoadStoreLodSupported(),
        .supports_native_cube_calc = instance_.IsAmdGcnShaderSupported(),
        .supports_trinary_minmax = instance_.IsAmdShaderTrinaryMinMaxSupported(),
        .supports_buffer_fp32_atomic_min_max =
            instance_.IsShaderAtomicFloatBuffer32MinMaxSupported(),
        .supports_image_fp32_atomic_min_max = instance_.IsShaderAtomicFloatImage32MinMaxSupported(),
        .supports_buffer_int64_atomics = instance_.IsBufferInt64AtomicsSupported(),
        .supports_shared_int64_atomics = instance_.IsSharedInt64AtomicsSupported(),
        .supports_workgroup_explicit_memory_layout =
            instance_.IsWorkgroupMemoryExplicitLayoutSupported(),
        .supports_amd_shader_explicit_vertex_parameter =
            instance_.IsAmdShaderExplicitVertexParameterSupported(),
        .supports_fragment_shader_barycentric = instance_.IsFragmentShaderBarycentricSupported(),
        .needs_manual_interpolation = instance.IsFragmentShaderBarycentricSupported() &&
                                      instance.GetDriverID() == vk::DriverId::eNvidiaProprietary,
        .needs_lds_barriers = !instance.IsSubgroupSize64Supported(),
        .needs_buffer_offsets = instance.StorageMinAlignment() > 4,
        .needs_unorm_fixup = instance.GetDriverID() == vk::DriverId::eMesaKosmickrisp,
        .needs_clip_distance_emulation = instance.GetDriverID() == vk::DriverId::eNvidiaProprietary,
        .supports_shader_stencil_export = instance_.IsShaderStencilExportSupported(),
    };
    WarmUp();

    #ifdef __SWITCH__
    (void)lift_session_phase("vk_pipeline_cache","createPipelineCacheUnique");
    #endif
    auto [cache_result, cache] = instance.GetDevice().createPipelineCacheUnique({});
    #ifdef __SWITCH__
    if (cache_result != vk::Result::eSuccess) (void)lift_session_failure("vk_pipeline_cache","createPipelineCacheUnique",static_cast<int32_t>(cache_result),0,-1,0);
    #endif
    ASSERT_MSG(cache_result == vk::Result::eSuccess, "Failed to create pipeline cache: {}",
               vk::to_string(cache_result));
    pipeline_cache = std::move(cache);
}

PipelineCache::~PipelineCache() = default;

static constexpr u32 PackVsOutputMiscMask(const AmdGpu::VsOutputControl& ctl) noexcept {
    return (u32(ctl.vs_out_misc_enable) << 0) | (u32(ctl.vs_out_ccdist0_enable) << 1) |
           (u32(ctl.vs_out_ccdist1_enable) << 2) | (u32(ctl.use_vtx_point_size) << 3) |
           (u32(ctl.use_vtx_edge_flag) << 4) | (u32(ctl.use_vtx_gs_cut_flag) << 5) |
           (u32(ctl.use_vtx_kill_flag) << 6) | (u32(ctl.use_vtx_render_target_idx) << 7) |
           (u32(ctl.use_vtx_viewport_idx) << 8);
}

static constexpr u64 PackProgramSettings(const AmdGpu::ShaderProgram& pgm) noexcept {
    const auto& s = pgm.settings;
    return (u64(s.num_user_regs) << 0) | (u64(s.vgpr_comp_cnt) << 6) | (u64(s.num_vgprs) << 8) |
           (u64(u32(s.fp_denorm_mode32)) << 16) | (u64(u32(s.fp_denorm_mode64)) << 18) |
           (u64(u32(s.fp_round_mode32)) << 20) | (u64(u32(s.fp_round_mode64)) << 22) |
           (u64(s.oc_lds_en) << 24);
}

void PipelineCache::InvalidateMemory(VAddr, u64) {
    AmdGpu::InvalidateBinaryInfoCache();
    Shader::Gcn::InvalidateFetchShaderCache();
    InvalidateLastGraphicsPipeline();
}

void PipelineCache::InvalidateLastGraphicsPipeline() noexcept {
    invalidate_epoch.fetch_add(1, std::memory_order_release);
    last_graphics.Invalidate();
}

const GraphicsPipeline* PipelineCache::TryGetLastGraphicsPipeline() {
    if (!last_graphics.valid) {
        return nullptr;
    }
    const u64 cur_epoch = invalidate_epoch.load(std::memory_order_acquire);
    if (last_graphics.epoch != cur_epoch) {
        return nullptr;
    }
    const auto& regs = liverpool->regs;
    const auto& s = last_graphics;

    if (regs.stage_enable.raw != s.stage_enable_raw) {
        return nullptr;
    }
    const bool db_depth_valid = regs.depth_buffer.DepthValid();
    const bool db_stencil_valid = regs.depth_buffer.StencilValid();
    if (db_depth_valid != s.db_depth_valid || db_stencil_valid != s.db_stencil_valid) {
        return nullptr;
    }
    if (db_depth_valid && regs.depth_buffer.z_info.format != s.z_format) {
        return nullptr;
    }
    if (db_stencil_valid && regs.depth_buffer.stencil_info.format != s.stencil_format) {
        return nullptr;
    }
    if ((db_depth_valid || db_stencil_valid) &&
        static_cast<u8>(regs.depth_buffer.NumSamples()) != s.depth_samples) {
        return nullptr;
    }
    if (static_cast<bool>(regs.depth_render_override.disable_viewport_clamp) !=
            s.disable_viewport_clamp ||
        regs.clipper_control.ZclipEnable() != s.depth_clip_enable ||
        regs.clipper_control.clip_space != s.clip_space ||
        regs.IsClipDisabled() != s.clip_disable ||
        regs.clipper_control.user_clip_plane_enable != s.user_clip_plane_enable ||
        regs.polygon_control.provoking_vtx_last != s.provoking_vtx_last ||
        regs.polygon_control.PolyMode() != s.polygon_mode ||
        regs.primitive_type != s.prim_type || regs.color_control.rop3 != s.logic_op ||
        regs.color_control.mode != s.color_mode ||
        regs.color_shader_mask.raw != s.cb_shader_mask_raw ||
        regs.color_target_mask.raw != s.color_target_mask_raw ||
        regs.color_export_format.raw != s.color_export_format_raw ||
        regs.vs_output_control.clip_distance_enable != s.vs_output_clip_dist_enable ||
        regs.vs_output_control.cull_distance_enable != s.vs_output_cull_dist_enable ||
        PackVsOutputMiscMask(regs.vs_output_control) != s.vs_output_misc_mask ||
        regs.vgt_instance_step_rate_0 != s.step_rate_0 ||
        regs.vgt_instance_step_rate_1 != s.step_rate_1) {
        return nullptr;
    }
    if (regs.stage_enable.hs_en) {
        if (regs.ls_hs_config.hs_input_control_points != s.hs_input_control_points ||
            regs.ls_hs_config.hs_output_control_points != s.hs_output_control_points ||
            regs.tess_config.type != s.tess_type ||
            regs.tess_config.topology != s.tess_topology ||
            regs.tess_config.partitioning != s.tess_partitioning) {
            return nullptr;
        }
    }
    if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::EsGs ||
        regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::LsHsEsGs) {
        if (std::bit_cast<u32>(regs.vgt_gs_mode) != s.gs_mode ||
            regs.vgt_strmout_config.raw != s.strmout_config_raw ||
            regs.vgt_esgs_ring_itemsize != s.esgs_ring_itemsize ||
            regs.vgt_gs_vert_itemsize[0] != s.gs_vert_itemsize0 ||
            std::bit_cast<u32>(regs.vgt_gs_out_prim_type) != s.gs_out_prim_type_raw ||
            static_cast<u32>(regs.vgt_gs_max_vert_out) != s.gs_max_vert_out ||
            std::bit_cast<u32>(regs.vgt_gs_instance_cnt) != s.gs_instance_cnt_raw) {
            return nullptr;
        }
        if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::EsGs) {
            const auto* vs_copy_code = regs.vs_program.Address<u32*>();
            if (!vs_copy_code || regs.vs_program.address != s.vs_copy_addr ||
                AmdGpu::SearchBinaryInfo(vs_copy_code).shader_hash != s.vs_copy_hash) {
                return nullptr;
            }
        }
    }
    if (s.color_mode != AmdGpu::ColorControl::OperationMode::Disable) {
        for (u32 cb = 0; cb < AmdGpu::NUM_COLOR_BUFFERS; ++cb) {
            const auto& col_buf = regs.color_buffers[cb];
            const auto& cached_cb = s.color_buffers[cb];
            const bool active = static_cast<bool>(col_buf);
            if (active != cached_cb.active) {
                return nullptr;
            }
            if (active) {
                if (col_buf.info.format != cached_cb.format ||
                    col_buf.info.number_type != cached_cb.number_type ||
                    static_cast<u32>(col_buf.info.comp_swap) != cached_cb.comp_swap ||
                    static_cast<bool>(col_buf.info.blend_bypass) != cached_cb.blend_bypass ||
                    static_cast<u8>(col_buf.attrib.num_fragments_log2) !=
                        cached_cb.num_fragments_log2 ||
                    !(regs.blend_control[cb] == cached_cb.blend_control)) {
                    return nullptr;
                }
            }
        }
    }
    if (s.stages[u32(LogicalStage::Fragment)].active) {
        const u8 mrtz_mask =
            regs.depth_shader_control.z_export_enable |
            ((regs.depth_shader_control.stencil_op_val_export_enable |
              regs.depth_shader_control.stencil_test_val_export_enable)
             << 1) |
            (regs.depth_shader_control.mask_export_enable << 2) |
            (regs.depth_shader_control.coverage_to_mask_enable << 3);
        if (!(regs.ps_input_ena == s.ps_input_ena) ||
            !(regs.ps_input_addr == s.ps_input_addr) ||
            regs.num_interp != s.num_interp ||
            regs.z_export_format != s.z_export_format ||
            mrtz_mask != s.mrtz_mask) {
            return nullptr;
        }
        for (u32 i = 0; i < regs.num_interp; ++i) {
            const auto& in = regs.ps_inputs[i];
            const auto& cin = s.ps_inputs[i];
            if (in.input_offset != cin.input_offset ||
                static_cast<bool>(in.use_default) != cin.use_default ||
                static_cast<bool>(in.flat_shade) != cin.flat_shade ||
                in.default_value != cin.default_value) {
                return nullptr;
            }
        }
    }

    // Validate all active shader stage programs before checking/refreshing specializations.
    bool any_user_data_changed = false;
    bool any_fetch_or_srt = false;
    for (size_t l = 0; l < MaxShaderStages; ++l) {
        const auto& st = s.stages[l];
        if (l == u32(LogicalStage::Fragment)) {
            const bool ps_en = regs.stage_enable.IsStageEnabled(u32(Stage::Fragment));
            const auto* ps_pgm = ps_en ? regs.ProgramForStage(u32(Stage::Fragment)) : nullptr;
            const bool ps_active = ps_pgm && ps_pgm->Address<u32*>();
            if (ps_active != st.active) {
                return nullptr;
            }
            if (!ps_active) {
                continue;
            }
        } else if (!st.active) {
            continue;
        }
        const auto* pgm = regs.ProgramForStage(u32(st.stage_in));
        const auto* code = pgm ? pgm->Address<u32*>() : nullptr;
        if (!code || pgm->address != st.pgm_addr || PackProgramSettings(*pgm) != st.settings_bits ||
            !st.program || st.perm_idx >= st.program->modules.size()) {
            return nullptr;
        }
        const auto& bininfo = AmdGpu::SearchBinaryInfo(code);
        if (bininfo.shader_hash != st.shader_hash) {
            return nullptr;
        }
        if (pgm->user_data != st.user_data) {
            any_user_data_changed = true;
        }
        if (st.program->info.has_fetch_shader || !st.program->info.srt_info.program.empty()) {
            any_fetch_or_srt = true;
        }
    }

    if (any_user_data_changed || any_fetch_or_srt || s.has_tess_constants) {
        for (size_t l = 0; l < MaxShaderStages; ++l) {
            auto& st = last_graphics.stages[l];
            if (!st.active) {
                continue;
            }
            const auto* pgm = regs.ProgramForStage(u32(st.stage_in));
            auto& info = st.program->info;
            info.pgm_base = VAddr(pgm->address) << 8;
            info.user_data = pgm->user_data;
            info.RefreshFlatBuf();
            if (!st.program->modules[st.perm_idx].spec.MatchesInfo(info)) {
                return nullptr;
            }
        }
        if (s.has_tess_constants) {
            const auto* hull_prog = s.stages[u32(LogicalStage::TessellationControl)].program;
            Shader::TessellationDataConstantBuffer cur_tess{};
            hull_prog->info.ReadTessConstantBuffer(cur_tess);
            if (std::memcmp(&cur_tess, &s.tess_constants, sizeof(cur_tess)) != 0) {
                return nullptr;
            }
        }
        if (s.has_vbuf_formats && !instance.IsVertexInputDynamicState()) {
            const auto& vs_stage = s.stages[u32(LogicalStage::Vertex)];
            const auto& spec = vs_stage.program->modules[vs_stage.perm_idx].spec;
            if (!spec.fetch_shader_data) {
                return nullptr;
            }
            u32 vertex_binding = 0;
            for (const auto& attrib : spec.fetch_shader_data->attributes) {
                const auto buffer = attrib.GetSharp(vs_stage.program->info);
                if (Vulkan::LiverpoolToVK::SurfaceFormat(buffer.GetDataFmt(),
                                                         buffer.GetNumberFmt()) !=
                    s.vbuf_formats[vertex_binding++]) {
                    return nullptr;
                }
            }
        }
        for (size_t l = 0; l < MaxShaderStages; ++l) {
            auto& st = last_graphics.stages[l];
            if (st.active) {
                st.user_data = regs.ProgramForStage(u32(st.stage_in))->user_data;
            }
        }
    }

    ++r11_stats.fast_path_hits;
#ifdef __SWITCH__
    t33_graphics(last_graphics.pipeline_hash);
#endif
    return last_graphics.pipeline;
}

void PipelineCache::UpdateLastGraphicsPipeline(const GraphicsPipeline* pipeline,
                                               u64 pipeline_hash) {
    const auto& regs = liverpool->regs;
    auto& s = last_graphics;
    s.valid = true;
    s.epoch = invalidate_epoch.load(std::memory_order_acquire);
    s.pipeline_hash = pipeline_hash;
    s.pipeline = pipeline;
    s.stage_enable_raw = regs.stage_enable.raw;
    s.db_depth_valid = regs.depth_buffer.DepthValid();
    s.db_stencil_valid = regs.depth_buffer.StencilValid();
    s.z_format = s.db_depth_valid ? regs.depth_buffer.z_info.format
                                  : AmdGpu::DepthBuffer::ZFormat::Invalid;
    s.stencil_format = s.db_stencil_valid ? regs.depth_buffer.stencil_info.format
                                          : AmdGpu::DepthBuffer::StencilFormat::Invalid;
    s.depth_samples =
        (s.db_depth_valid || s.db_stencil_valid) ? static_cast<u8>(regs.depth_buffer.NumSamples()) : 1;
    s.disable_viewport_clamp = static_cast<bool>(regs.depth_render_override.disable_viewport_clamp);
    s.depth_clip_enable = regs.clipper_control.ZclipEnable();
    s.clip_space = regs.clipper_control.clip_space;
    s.clip_disable = regs.IsClipDisabled();
    s.user_clip_plane_enable = regs.clipper_control.user_clip_plane_enable;
    s.provoking_vtx_last = regs.polygon_control.provoking_vtx_last;
    s.polygon_mode = regs.polygon_control.PolyMode();
    s.prim_type = regs.primitive_type;
    s.logic_op = regs.color_control.rop3;
    s.color_mode = regs.color_control.mode;
    s.cb_shader_mask_raw = regs.color_shader_mask.raw;
    s.color_target_mask_raw = regs.color_target_mask.raw;
    s.color_export_format_raw = regs.color_export_format.raw;
    s.vs_output_clip_dist_enable = regs.vs_output_control.clip_distance_enable;
    s.vs_output_cull_dist_enable = regs.vs_output_control.cull_distance_enable;
    s.vs_output_misc_mask = PackVsOutputMiscMask(regs.vs_output_control);
    s.step_rate_0 = regs.vgt_instance_step_rate_0;
    s.step_rate_1 = regs.vgt_instance_step_rate_1;
    s.hs_input_control_points = regs.ls_hs_config.hs_input_control_points;
    s.hs_output_control_points = regs.ls_hs_config.hs_output_control_points;
    s.tess_type = regs.tess_config.type;
    s.tess_topology = regs.tess_config.topology;
    s.tess_partitioning = regs.tess_config.partitioning;
    s.gs_mode = std::bit_cast<u32>(regs.vgt_gs_mode);
    s.strmout_config_raw = regs.vgt_strmout_config.raw;
    s.esgs_ring_itemsize = regs.vgt_esgs_ring_itemsize;
    s.gs_vert_itemsize0 = regs.vgt_gs_vert_itemsize[0];
    s.gs_out_prim_type_raw = std::bit_cast<u32>(regs.vgt_gs_out_prim_type);
    s.gs_max_vert_out = regs.vgt_gs_max_vert_out;
    s.gs_instance_cnt_raw = std::bit_cast<u32>(regs.vgt_gs_instance_cnt);
    if (regs.stage_enable.raw == AmdGpu::ShaderStageEnable::VgtStages::EsGs) {
        const auto* vs_copy_code = regs.vs_program.Address<u32*>();
        s.vs_copy_addr = regs.vs_program.address;
        s.vs_copy_hash = vs_copy_code ? AmdGpu::SearchBinaryInfo(vs_copy_code).shader_hash : 0;
    } else {
        s.vs_copy_addr = 0;
        s.vs_copy_hash = 0;
    }
    s.ps_input_ena = regs.ps_input_ena;
    s.ps_input_addr = regs.ps_input_addr;
    s.num_interp = regs.num_interp;
    s.z_export_format = regs.z_export_format;
    s.mrtz_mask =
        regs.depth_shader_control.z_export_enable |
        ((regs.depth_shader_control.stencil_op_val_export_enable |
          regs.depth_shader_control.stencil_test_val_export_enable)
         << 1) |
        (regs.depth_shader_control.mask_export_enable << 2) |
        (regs.depth_shader_control.coverage_to_mask_enable << 3);
    for (u32 i = 0; i < regs.num_interp; ++i) {
        const auto& in = regs.ps_inputs[i];
        s.ps_inputs[i] = {
            .input_offset = static_cast<u8>(in.input_offset),
            .use_default = static_cast<bool>(in.use_default),
            .flat_shade = static_cast<bool>(in.flat_shade),
            .default_value = static_cast<u8>(in.default_value),
        };
    }
    for (u32 cb = 0; cb < AmdGpu::NUM_COLOR_BUFFERS; ++cb) {
        const auto& col_buf = regs.color_buffers[cb];
        auto& dst = s.color_buffers[cb];
        dst.active = static_cast<bool>(col_buf);
        if (dst.active) {
            dst.format = col_buf.info.format;
            dst.number_type = col_buf.info.number_type;
            dst.comp_swap = static_cast<u32>(col_buf.info.comp_swap);
            dst.blend_bypass = static_cast<bool>(col_buf.info.blend_bypass);
            dst.num_fragments_log2 = static_cast<u8>(col_buf.attrib.num_fragments_log2);
            dst.blend_control = regs.blend_control[cb];
        }
    }
    for (size_t l = 0; l < MaxShaderStages; ++l) {
        auto& dst = s.stages[l];
        dst = {};
        Program* prog = last_bound_programs[l];
        if (!prog) {
            continue;
        }
        const auto stage_in = prog->info.stage;
        const auto* pgm = regs.ProgramForStage(u32(stage_in));
        if (!pgm || !pgm->Address<u32*>()) {
            s.Invalidate();
            return;
        }
        dst.active = true;
        dst.stage_in = stage_in;
        dst.program = prog;
        dst.perm_idx = last_bound_perms[l];
        dst.pgm_addr = pgm->address;
        dst.settings_bits = PackProgramSettings(*pgm);
        dst.shader_hash = prog->info.pgm_hash;
        dst.user_data = pgm->user_data;
    }
    s.has_tess_constants = regs.stage_enable.hs_en &&
                           s.stages[u32(LogicalStage::TessellationControl)].active;
    if (s.has_tess_constants) {
        s.stages[u32(LogicalStage::TessellationControl)].program->info.ReadTessConstantBuffer(
            s.tess_constants);
    }
    s.vbuf_formats = graphics_key.vertex_buffer_formats;
    const auto& vs_st = s.stages[u32(LogicalStage::Vertex)];
    s.has_vbuf_formats = vs_st.active && vs_st.program &&
                         vs_st.perm_idx < vs_st.program->modules.size() &&
                         vs_st.program->modules[vs_st.perm_idx].spec.fetch_shader_data.has_value();
}

const GraphicsPipeline* PipelineCache::GetGraphicsPipeline() {
    T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
    if (const auto* cached = TryGetLastGraphicsPipeline()) {
        return cached;
    }
    ++r11_stats.fast_path_misses;
    if (!RefreshGraphicsKey()) {
        last_graphics.Invalidate();
        return nullptr;
    }
    const auto pipeline_hash = std::hash<GraphicsPipelineKey>{}(graphics_key);
    ++r11_stats.graphics_xxh3_calls;
#ifdef __SWITCH__
    t33_graphics(pipeline_hash);
#endif
    auto it = graphics_pipelines.find(graphics_key, pipeline_hash);
    if (it == graphics_pipelines.end()) {
        ++r11_stats.graphics_cache_misses;
        LOG_INFO(Render_Vulkan, "Compiling graphics pipeline {:#x}", pipeline_hash);

        GraphicsPipeline::SerializationSupport sdata{};
        auto pipeline = std::make_unique<GraphicsPipeline>(
            instance, scheduler, desc_heap, profile, graphics_key, *pipeline_cache, infos,
            runtime_infos, fetch_shader, modules, sdata, false);
        it = graphics_pipelines.emplace(graphics_key, std::move(pipeline)).first;

        RegisterPipelineData(graphics_key, pipeline_hash, sdata);
        ++num_new_pipelines;
        T521::pipelines.fetch_add(1,std::memory_order_relaxed);

        if (EmulatorSettings.IsShaderCollect()) {
            for (auto stage = 0; stage < MaxShaderStages; ++stage) {
                if (infos[stage]) {
                    auto& m = modules[stage];
                    module_related_pipelines[m].emplace_back(graphics_key);
                }
            }
        }
        fetch_shader.reset();
    } else {
        ++r11_stats.graphics_cache_hits;
    }
    const GraphicsPipeline* result = it->second.get();
    UpdateLastGraphicsPipeline(result, pipeline_hash);
    return result;
}

const ComputePipeline* PipelineCache::GetComputePipeline() {
    T8_CP_PROF_SCOPE(PipelineCache_GetComputePipeline);
    if (!RefreshComputeKey()) {
        return nullptr;
    }
    const auto pipeline_hash = std::hash<ComputePipelineKey>{}(compute_key);
#ifdef __SWITCH__
    t33_compute(pipeline_hash);
#endif
    auto it = compute_pipelines.find(compute_key, pipeline_hash);
    if (it == compute_pipelines.end()) {
        LOG_INFO(Render_Vulkan, "Compiling compute pipeline {:#x}", pipeline_hash);

        ComputePipeline::SerializationSupport sdata{};
        auto pipeline = std::make_unique<ComputePipeline>(
            instance, scheduler, desc_heap, profile, *pipeline_cache, compute_key, *infos[0],
            modules[0], sdata, false);
        it = compute_pipelines.emplace(compute_key, std::move(pipeline)).first;
        RegisterPipelineData(compute_key, sdata);
        ++num_new_pipelines;
        T521::pipelines.fetch_add(1,std::memory_order_relaxed);

        if (EmulatorSettings.IsShaderCollect()) {
            auto& m = modules[0];
            module_related_pipelines[m].emplace_back(compute_key);
        }
    }
    return it->second.get();
}

bool PipelineCache::RefreshGraphicsKey() {
    T8_CP_PROF_SCOPE(PipelineCache_RefreshGraphicsKey);
    std::memset(&graphics_key, 0, sizeof(GraphicsPipelineKey));
    const auto& regs = liverpool->regs;
    auto& key = graphics_key;

    const bool db_enabled = regs.depth_buffer.DepthValid() || regs.depth_buffer.StencilValid();

    key.z_format = regs.depth_buffer.DepthValid() ? regs.depth_buffer.z_info.format
                                                  : AmdGpu::DepthBuffer::ZFormat::Invalid;
    key.stencil_format = regs.depth_buffer.StencilValid()
                             ? regs.depth_buffer.stencil_info.format
                             : AmdGpu::DepthBuffer::StencilFormat::Invalid;
    key.depth_clamp_enable = !regs.depth_render_override.disable_viewport_clamp;
    key.depth_clip_enable = regs.clipper_control.ZclipEnable();
    key.clip_space = regs.clipper_control.clip_space;
    key.provoking_vtx_last = regs.polygon_control.provoking_vtx_last;
    key.prim_type = regs.primitive_type;
    key.polygon_mode = regs.polygon_control.PolyMode();
    key.patch_control_points =
        regs.stage_enable.hs_en ? regs.ls_hs_config.hs_input_control_points : 0;
    key.logic_op = regs.color_control.rop3;
    key.depth_samples = db_enabled ? regs.depth_buffer.NumSamples() : 1;
    key.num_samples = key.depth_samples;
    key.cb_shader_mask = regs.color_shader_mask;

    const bool skip_cb_binding =
        regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Disable;

    // First pass to fill render target information needed by shader recompiler
    const auto mrt_remap = Shader::BuildMrtRemap(regs);
    for (u32 slot = 0; slot < 8 && !skip_cb_binding; ++slot) {
        const u32 cb = mrt_remap[slot];
        if (cb >= 8) continue;
        const auto& col_buf = regs.color_buffers[cb];
        if (!col_buf || !regs.color_target_mask.GetMask(cb)) {
            // No attachment bound or writing to it is disabled.
            continue;
        }

        // Fill color target information
        auto& color_buffer = key.color_buffers[cb];
        color_buffer.data_format = col_buf.GetDataFmt();
        color_buffer.num_format = col_buf.GetNumberFmt();
        color_buffer.num_conversion = col_buf.GetNumberConversion();
        color_buffer.export_format = regs.color_export_format.GetFormat(slot);
        color_buffer.swizzle = col_buf.Swizzle();
    }

    // Compile and bind shader stages
    if (!RefreshGraphicsStages()) {
        return false;
    }

    // Second pass to mask out render targets not written by shader and fill remaining info
    u8 color_samples = 0;
    bool all_color_samples_same = true;
    for (s32 cb = 0; cb < key.num_color_attachments && !skip_cb_binding; ++cb) {
        const auto& col_buf = regs.color_buffers[cb];
        const u32 target_mask = regs.color_target_mask.GetMask(cb);
        if (!col_buf || !target_mask) {
            continue;
        }
        if ((key.mrt_mask & (1u << cb)) == 0) {
            std::memset(&key.color_buffers[cb], 0, sizeof(Shader::PsColorBuffer));
            continue;
        }

        // Fill color blending information
        if (regs.blend_control[cb].enable && !col_buf.info.blend_bypass) {
            key.blend_controls[cb] = regs.blend_control[cb];
        }

        // Apply swizzle to target mask
        key.write_masks[cb] =
            vk::ColorComponentFlags{key.color_buffers[cb].swizzle.ApplyMask(target_mask)};

        // Fill color samples
        const u8 prev_color_samples = std::exchange(color_samples, col_buf.NumSamples());
        all_color_samples_same &= color_samples == prev_color_samples || prev_color_samples == 0;
        key.color_samples[cb] = color_samples;
        key.num_samples = std::max(key.num_samples, color_samples);
    }

    // Force all color samples to match depth samples to avoid unsupported MSAA configuration
    if (color_samples != 0) {
        const bool depth_mismatch = db_enabled && color_samples != key.depth_samples;
        if (!all_color_samples_same && !instance.IsMixedAnySamplesSupported() ||
            all_color_samples_same && depth_mismatch && !instance.IsMixedDepthSamplesSupported()) {
            key.color_samples.fill(key.depth_samples);
            key.num_samples = key.depth_samples;
        }
    }

    return true;
}

bool PipelineCache::RefreshGraphicsStages() {
    T8_CP_PROF_SCOPE(PipelineCache_RefreshGraphicsStages);
    const auto& regs = liverpool->regs;
    auto& key = graphics_key;
    fetch_shader = std::nullopt;

    Shader::Backend::Bindings binding{};
    const auto bind_stage = [&](Shader::Stage stage_in, Shader::LogicalStage stage_out) -> bool {
        const auto stage_in_idx = static_cast<u32>(stage_in);
        const auto stage_out_idx = static_cast<u32>(stage_out);
        if (!regs.stage_enable.IsStageEnabled(stage_in_idx)) {
            key.stage_hashes[stage_out_idx] = 0;
            infos[stage_out_idx] = nullptr;
            return false;
        }

        const auto* pgm = regs.ProgramForStage(stage_in_idx);
        if (!pgm || !pgm->Address<u32*>()) {
            key.stage_hashes[stage_out_idx] = 0;
            infos[stage_out_idx] = nullptr;
            return false;
        }

        const auto params = AmdGpu::GetParams(*pgm);
        std::optional<Shader::Gcn::FetchShaderData> fetch_shader_;
        std::tie(infos[stage_out_idx], modules[stage_out_idx], fetch_shader_,
                 key.stage_hashes[stage_out_idx]) =
            GetProgram(stage_in, stage_out, params, binding);
        if (fetch_shader_) {
            fetch_shader = fetch_shader_;
        }
        return true;
    };

    infos.fill(nullptr);
    modules.fill(nullptr);
    last_bound_programs.fill(nullptr);
    last_bound_perms.fill(0);

    bind_stage(Stage::Fragment, LogicalStage::Fragment);

    const auto* fs_info = infos[static_cast<u32>(LogicalStage::Fragment)];
    key.mrt_mask = fs_info ? fs_info->mrt_mask : 0u;
    key.num_color_attachments = std::bit_width(key.mrt_mask);

    switch (regs.stage_enable.raw) {
    case AmdGpu::ShaderStageEnable::VgtStages::EsGs:
        if (!instance.IsGeometryStageSupported()) {
            LOG_WARNING(Render_Vulkan, "Geometry shader stage unsupported, skipping");
            return false;
        }
        if (regs.vgt_gs_mode.onchip || regs.vgt_strmout_config.raw) {
            LOG_WARNING(Render_Vulkan, "Geometry shader features unsupported, skipping");
            return false;
        }
        if (!bind_stage(Stage::Export, LogicalStage::Vertex)) {
            return false;
        }
        if (!bind_stage(Stage::Geometry, LogicalStage::Geometry)) {
            return false;
        }
        break;
    case AmdGpu::ShaderStageEnable::VgtStages::LsHs:
        if (!instance.IsTessellationSupported()) {
            return false;
        }
        if (!bind_stage(Stage::Hull, LogicalStage::TessellationControl)) {
            return false;
        }
        if (!bind_stage(Stage::Vertex, LogicalStage::TessellationEval)) {
            return false;
        }
        if (!bind_stage(Stage::Local, LogicalStage::Vertex)) {
            return false;
        }
        break;
    case AmdGpu::ShaderStageEnable::VgtStages::LsHsEsGs:
        if (!instance.IsTessellationSupported()) {
            return false;
        }
        if (!instance.IsGeometryStageSupported()) {
            LOG_WARNING(Render_Vulkan, "Geometry shader stage unsupported, skipping");
            return false;
        }
        if (regs.vgt_gs_mode.onchip || regs.vgt_strmout_config.raw) {
            LOG_WARNING(Render_Vulkan, "Geometry shader features unsupported, skipping");
            return false;
        }
        if (!bind_stage(Stage::Hull, LogicalStage::TessellationControl)) {
            return false;
        }
        if (!bind_stage(Stage::Export, LogicalStage::TessellationEval)) {
            return false;
        }
        if (!bind_stage(Stage::Local, LogicalStage::Vertex)) {
            return false;
        }
        if (!bind_stage(Stage::Geometry, LogicalStage::Geometry)) {
            return false;
        }
        break;
    case AmdGpu::ShaderStageEnable::VgtStages::Vs:
        bind_stage(Stage::Vertex, LogicalStage::Vertex);
        break;
    default:
        UNREACHABLE_MSG("unhandled stage_en: {}", (u32)regs.stage_enable.raw);
    }

    const auto* vs_info = infos[static_cast<u32>(Shader::LogicalStage::Vertex)];
    if (vs_info && fetch_shader && !instance.IsVertexInputDynamicState()) {
        // Without vertex input dynamic state, the pipeline needs to specialize on format.
        // Stride will still be handled outside the pipeline using dynamic state.
        u32 vertex_binding = 0;
        for (const auto& attrib : fetch_shader->attributes) {
            const auto& buffer = attrib.GetSharp(*vs_info);
            ASSERT_MSG(vertex_binding < MaxVertexBufferCount,
                       "Vertex attribute binding count exceeded limit: {} >= {}", vertex_binding,
                       MaxVertexBufferCount);
            key.vertex_buffer_formats[vertex_binding++] =
                Vulkan::LiverpoolToVK::SurfaceFormat(buffer.GetDataFmt(), buffer.GetNumberFmt());
        }
    }

    return true;
}

bool PipelineCache::RefreshComputeKey() {
    T8_CP_PROF_SCOPE(PipelineCache_RefreshComputeKey);
    Shader::Backend::Bindings binding{};
    const auto& cs_pgm = liverpool->GetCsRegs();
    const auto cs_params = AmdGpu::GetParams(cs_pgm);
    std::tie(infos[0], modules[0], fetch_shader, compute_key.value) =
        GetProgram(Shader::Stage::Compute, LogicalStage::Compute, cs_params, binding);
    return true;
}

vk::ShaderModule PipelineCache::CompileModule(Shader::Info& info, Shader::RuntimeInfo& runtime_info,
                                              const std::span<const u32>& code, size_t perm_idx,
                                              Shader::Backend::Bindings& binding) {
    T8::Diag::Compiling compiling_scope;
    LOG_INFO(Render_Vulkan, "Compiling {} shader {:#x} {}", info.stage, info.pgm_hash,
             perm_idx != 0 ? "(permutation)" : "");
    DumpShader(code, info.pgm_hash, info.stage, perm_idx, "bin");

    std::fprintf(stderr,"T235_TRANSLATE hash=%016llx perm=%zu\n", (unsigned long long)info.pgm_hash, perm_idx);
    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);
    auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, runtime_info, ir_program, binding);
    DumpShader(spv, info.pgm_hash, info.stage, perm_idx, "spv");

    vk::ShaderModule module;

    auto patch = GetShaderPatch(info.pgm_hash, info.stage, perm_idx, "spv");
    const bool is_patched = patch && EmulatorSettings.IsPatchShaders();
    if (is_patched) {
        LOG_INFO(Loader, "Loaded patch for {} shader {:#x}", info.stage, info.pgm_hash);
        module = CompileSPV(*patch, instance.GetDevice());
    } else {
        module = CompileSPV(spv, instance.GetDevice());
    }

    RegisterShaderBinary(std::move(spv), info.pgm_hash, perm_idx);

    const auto name = GetShaderName(info.stage, info.pgm_hash, perm_idx);
    Vulkan::SetObjectName(instance.GetDevice(), module, name);
    if (EmulatorSettings.IsShaderCollect()) {
        DebugState.CollectShader(name, info.l_stage, module, spv, code,
                                 patch ? *patch : std::span<const u32>{}, is_patched);
    }
    return module;
}

PipelineCache::Result PipelineCache::GetProgram(Stage stage, LogicalStage l_stage,
                                                const Shader::ShaderParams& params,
                                                Shader::Backend::Bindings& binding) {
    auto runtime_info = BuildRuntimeInfo(stage, l_stage);
    auto [it_pgm, new_program] = program_cache.try_emplace(params.hash);
    if (new_program) {
        it_pgm.value() = std::make_unique<Program>(stage, l_stage, params);
        auto& program = it_pgm.value();
        auto start = binding;
        const auto module = CompileModule(program->info, runtime_info, params.code, 0, binding);
        auto spec = Shader::StageSpecialization(program->info, runtime_info, profile, start);
        const auto perm_hash = HashCombine(params.hash, 0);

        RegisterShaderMeta(program->info, spec.fetch_shader_data, spec, perm_hash, 0);
        program->AddPermut(module, std::move(spec));
        last_bound_programs[u32(l_stage)] = program.get();
        last_bound_perms[u32(l_stage)] = 0;
        return std::make_tuple(&program->info, module, program->modules[0].spec.fetch_shader_data,
                               perm_hash);
    }

    auto& program = it_pgm.value();
    auto& info = program->info;
    info.pgm_base = params.Base(); // Needs to be actualized for inline cbuffer address fixup
    info.user_data = params.user_data;
    info.RefreshFlatBuf();

    if (info.l_stage != LogicalStage::TessellationControl &&
        info.l_stage != LogicalStage::TessellationEval) {
        for (size_t i = 0; i < program->modules.size(); ++i) {
            const auto& m = program->modules[i];
            if (m.spec.runtime_info == runtime_info &&
                (m.spec.bitset.none() || m.spec.start == binding) &&
                m.spec.MatchesInfo(info)) {
                last_bound_programs[u32(l_stage)] = program.get();
                last_bound_perms[u32(l_stage)] = static_cast<u32>(i);
                info.AddBindings(binding);
                const u64 perm_hash = HashCombine(params.hash, i);
                return std::make_tuple(&program->info, m.module, m.spec.fetch_shader_data,
                                       perm_hash);
            }
        }
    }

    auto spec = Shader::StageSpecialization(info, runtime_info, profile, binding);

    size_t perm_idx = program->modules.size();
    u64 perm_hash = HashCombine(params.hash, perm_idx);

    vk::ShaderModule module{};

    const auto it = std::ranges::find(program->modules, spec, &Program::Module::spec);
    if (it == program->modules.end()) {
        auto new_info = Shader::Info(stage, l_stage, params);
        module = CompileModule(new_info, runtime_info, params.code, perm_idx, binding);

        RegisterShaderMeta(info, spec.fetch_shader_data, spec, perm_hash, perm_idx);
        program->AddPermut(module, std::move(spec));
    } else {
        info.AddBindings(binding);
        module = it->module;
        perm_idx = std::distance(program->modules.begin(), it);
        perm_hash = HashCombine(params.hash, perm_idx);
    }
    last_bound_programs[u32(l_stage)] = program.get();
    last_bound_perms[u32(l_stage)] = static_cast<u32>(perm_idx);
    return std::make_tuple(&program->info, module,
                           program->modules[perm_idx].spec.fetch_shader_data, perm_hash);
}

std::optional<vk::ShaderModule> PipelineCache::ReplaceShader(vk::ShaderModule module,
                                                             std::span<const u32> spv_code) {
    std::optional<vk::ShaderModule> new_module{};
    for (const auto& [_, program] : program_cache) {
        for (auto& m : program->modules) {
            if (m.module == module) {
                const auto& d = instance.GetDevice();
                d.destroyShaderModule(m.module);
                m.module = CompileSPV(spv_code, d);
                new_module = m.module;
            }
        }
    }
    if (module_related_pipelines.contains(module)) {
        auto& pipeline_keys = module_related_pipelines[module];
        for (auto& key : pipeline_keys) {
            if (std::holds_alternative<GraphicsPipelineKey>(key)) {
                auto& graphics_key = std::get<GraphicsPipelineKey>(key);
                graphics_pipelines.erase(graphics_key);
            } else if (std::holds_alternative<ComputePipelineKey>(key)) {
                auto& compute_key = std::get<ComputePipelineKey>(key);
                compute_pipelines.erase(compute_key);
            }
        }
    }
    InvalidateLastGraphicsPipeline();
    return new_module;
}

std::string PipelineCache::GetShaderName(Shader::Stage stage, u64 hash,
                                         std::optional<size_t> perm) {
    if (perm) {
        return fmt::format("{}_{:#018x}_{}", stage, hash, *perm);
    }
    return fmt::format("{}_{:#018x}", stage, hash);
}

void PipelineCache::DumpShader(std::span<const u32> code, u64 hash, Shader::Stage stage,
                               size_t perm_idx, std::string_view ext) {
    if (!EmulatorSettings.IsDumpShaders()) {
        return;
    }

    using namespace Common::FS;
    const auto dump_dir = GetUserPath(PathType::ShaderDir) / "dumps";
    if (!std::filesystem::exists(dump_dir)) {
        std::filesystem::create_directories(dump_dir);
    }
    const auto filename = fmt::format("{}.{}", GetShaderName(stage, hash, perm_idx), ext);
    const auto file = IOFile{dump_dir / filename, FileAccessMode::Create};
    file.WriteSpan(code);
}

std::optional<std::vector<u32>> PipelineCache::GetShaderPatch(u64 hash, Shader::Stage stage,
                                                              size_t perm_idx,
                                                              std::string_view ext) {

    using namespace Common::FS;
    const auto patch_dir = GetUserPath(PathType::ShaderDir) / "patch";
    if (!std::filesystem::exists(patch_dir)) {
        std::filesystem::create_directories(patch_dir);
    }
    const auto filename = fmt::format("{}.{}", GetShaderName(stage, hash, perm_idx), ext);
    const auto filepath = patch_dir / filename;
    if (!std::filesystem::exists(filepath)) {
        return {};
    }
    const auto file = IOFile{patch_dir / filename, FileAccessMode::Read};
    std::vector<u32> code(file.GetSize() / sizeof(u32));
    file.Read(code);
    return code;
}
} // namespace Vulkan

#endif

#include <cstddef>
#include "shader_recompiler/runtime_info.h"
extern "C" {
extern const unsigned long long t462_abi_pipeline_cache[] = {offsetof(Shader::FragmentRuntimeInfo, color_buffers), sizeof(Shader::RuntimeInfo)};
}

extern "C" const unsigned long long runtime_info_abi_sentinel[2] __attribute__((weak, alias("t462_abi_pipeline_cache")));
