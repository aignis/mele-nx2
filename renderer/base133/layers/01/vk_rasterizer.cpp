#include "t3018_profile.h"
#include "video_core/renderer_vulkan/renderer_object_diagnostics.h"
#include "common/elf_info.h"
#include "video_core/renderer_vulkan/submit_draw_config.h"
#include "candidate115.h"
#include "t1285_snapshot.h"
#include "t633_resolution_measure.h"
#include <cstdint>
#include "barrier115.h"
#include "capture116.h"
#include "commands116.h"
namespace Vulkan { class Scheduler; void T577Mark(Scheduler&, uint64_t, uint64_t); void T577Draw(Scheduler&,uint64_t); }
#include "t8_diag_switches.h"
extern "C" void t537_work(int);
#include "t487_gpu_passes.h"
#include "t8_frame_profile.h"
#include "t8_cp_scope_prof.h"
#include <atomic>
#ifdef T8_OCCLUSION_QUERY
#include "../10/t8_occlusion_query.h"
#endif

namespace {
std::atomic<u64> g_t8_draws{0};
} // namespace

#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
#include <memory>
#include "video_core/renderer_vulkan/vk_occlusion.h"
namespace Vulkan {
static std::unique_ptr<OcclusionCounter> s_occlusion;
} // namespace Vulkan
namespace {
constexpr u32 DbCountControl = 0xA001;
} // namespace
#endif

extern "C" u64 t8_take_draw_count(void) {
    return g_t8_draws.exchange(0, std::memory_order_relaxed);
}
#ifdef T8_DRAW_PIPE
#include <cstring>
#define T8_REGS() (Regs())
#define T8_LAST_CB_EXTENT(cb) (LastCbExtent(cb))
#define T8_LAST_DB_EXTENT() (LastDbExtent())
#define T8_RT_GEN() (RenderTargetGen())
#define T8_DRAIN_DRAW_PIPE(...) DrainDrawPipe(__VA_ARGS__)
#else
#define T8_REGS() (liverpool->regs)
#define T8_LAST_CB_EXTENT(cb) (liverpool->last_cb_extent[cb])
#define T8_LAST_DB_EXTENT() (liverpool->last_db_extent)
#define T8_RT_GEN() (liverpool->GetRenderTargetGen())
#define T8_DRAIN_DRAW_PIPE(...) ((void)0)
#endif
#ifdef __SWITCH__
// SPDX-FileCopyrightText: Copyright 2024-2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include "common/debug.h"
#include "core/debug_state.h"
#include "core/emulator_settings.h"
#include "core/memory.h"
#include "shader_recompiler/runtime_info.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/liverpool_to_vk.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include <vk_mem_alloc.h>
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_hle.h"
#include "video_core/texture_cache/image_view.h"
#include "video_core/texture_cache/texture_cache.h"

#ifdef MemoryBarrier
#undef MemoryBarrier
#endif

#include "barrier115.h"
#include "capture116.h"
namespace Vulkan {

bool DetectUniformStencilFill(const Shader::Info& info, const AmdGpu::ComputeProgram& cs_program,
                              VAddr& out_addr, u64& out_size, u8& out_byte);

static Shader::PushData MakeUserData(const AmdGpu::Regs& regs) {
    // TODO(roamic): Add support for multiple viewports and geometry shaders when ViewportIndex
    // is encountered and implemented in the recompiler.
    Shader::PushData push_data{};
    push_data.xoffset = regs.viewport_control.xoffset_enable ? regs.viewports[0].xoffset : 0.f;
    push_data.xscale = regs.viewport_control.xscale_enable ? regs.viewports[0].xscale : 1.f;
    push_data.yoffset = regs.viewport_control.yoffset_enable ? regs.viewports[0].yoffset : 0.f;
    push_data.yscale = regs.viewport_control.yscale_enable ? regs.viewports[0].yscale : 1.f;
    return push_data;
}

Rasterizer::Rasterizer(const Instance& instance_, Scheduler& scheduler_,
                       AmdGpu::Liverpool* liverpool_)
    : instance{instance_}, scheduler{scheduler_}, page_manager{this},
      buffer_cache{instance, scheduler, liverpool_, texture_cache, page_manager},
      texture_cache{instance, scheduler, liverpool_, buffer_cache, page_manager},
      liverpool{liverpool_}, memory{Core::Memory::Instance()},
      pipeline_cache{instance, scheduler, liverpool},
      submit_draw_interval{SubmitDrawConfig::Load(Common::ElfInfo::Instance().GameSerial())} {
    dirty_scanner.Bind(
        this,
        [](Rasterizer* r, VAddr a, u64 n) { return r->InvalidateMemory(a, n); },
        [](Rasterizer* r, VAddr a, u64 n) {
            return r->GetBufferCache().IsRegionGpuModified(a, n) ||
                   r->GetTextureCache().HasGpuModifiedImageInRegion(a, n);
        },
        liverpool_,
        [](const void* ctx) {
#ifdef T8_DRAW_PIPE
            if (DrawPipe::OnStageB()) {
                return true;
            }
#endif
            return static_cast<const AmdGpu::Liverpool*>(ctx)->IsOnGpuThread();
        },
        [](Rasterizer* r, VAddr a, u64 n) {
            return r->GetTextureCache().HasGpuModifiedImageInRegion(a, n);
        });
    buffer_cache.SetDirtyScanner(&dirty_scanner);
    texture_cache.SetDirtyScanner(&dirty_scanner);
    if (!EmulatorSettings.IsNullGPU()) {
        liverpool->BindRasterizer(this);
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
        s_occlusion = std::make_unique<OcclusionCounter>(instance, scheduler, 8u);
        scheduler.SetEndRenderingCallback([] {
            if (s_occlusion) {
                s_occlusion->OnEndRendering();
            }
        });
        scheduler.SetSubmitCallback([](u64 tick) {
            if (s_occlusion) {
                s_occlusion->OnSubmit(tick);
            }
        });
#endif
#ifdef T8_DRAW_PIPE
        pipe_regs = liverpool->regs;
        pipe_rt_gen = liverpool->GetRenderTargetGen();
        pipe_last_cb_extent = liverpool->last_cb_extent;
        pipe_last_db_extent = liverpool->last_db_extent;
        liverpool->PipeDirty().Clear();
        draw_pipe = std::make_unique<DrawPipe>(&Rasterizer::RunDrawPacket, this);
#endif
    }
    memory->SetRasterizer(this);
}

Rasterizer::~Rasterizer() {
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    s_occlusion.reset();
#endif
#ifdef T8_DRAW_PIPE
    draw_pipe.reset();
#endif
}

void Rasterizer::CpSync() {
#if defined(T8_DRAW_PIPE) && defined(T8_DRAW_PIPE_COHERENCE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        struct CpSyncArgs {
            Rasterizer* self;
        };
        const CpSyncArgs args{this};
        if (RunInOrder(
                [](void* raw) {
                    static_cast<const CpSyncArgs*>(raw)->self->CpSync();
                },
                &args, sizeof(args)) != 0) {
            return;
        }
    }
#endif
    scheduler.EndRendering();
    auto cmdbuf = scheduler.CommandBuffer();

    const vk::MemoryBarrier ib_barrier{
        .srcAccessMask = vk::AccessFlagBits::eShaderWrite,
        .dstAccessMask = vk::AccessFlagBits::eIndirectCommandRead,
    };
    cmdbuf.pipelineBarrier(vk::PipelineStageFlagBits::eComputeShader,
                           vk::PipelineStageFlagBits::eDrawIndirect,
                           vk::DependencyFlagBits::eByRegion, ib_barrier, {}, {});
}

bool Rasterizer::FilterDraw() {
    T8_CP_PROF_SCOPE(Rasterizer_FilterDraw);
    const auto& regs = T8_REGS();
    if (regs.color_control.mode == AmdGpu::ColorControl::OperationMode::EliminateFastClear) {
        // Clears the render target if FCE is launched before any draws
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        EliminateFastClear();
        return false;
    }
    if (regs.color_control.mode == AmdGpu::ColorControl::OperationMode::FmaskDecompress) {
        // TODO: check for a valid MRT1 to promote the draw to the resolve pass.
        LOG_TRACE(Render_Vulkan, "FMask decompression pass skipped");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        ScopedMarkerInsert("FmaskDecompress");
        return false;
    }
    if (regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Resolve) {
        LOG_TRACE(Render_Vulkan, "Resolve pass");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        Resolve();
        return false;
    }
    if (regs.primitive_type == AmdGpu::PrimitiveType::None) {
        LOG_TRACE(Render_Vulkan, "Primitive type 'None' skipped");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        ScopedMarkerInsert("PrimitiveTypeNone");
        return false;
    }

    const bool cb_disabled =
        regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Disable;
    const auto depth_copy =
        regs.depth_render_override.force_z_dirty && regs.depth_render_override.force_z_valid &&
        regs.depth_buffer.DepthValid() && regs.depth_buffer.DepthWriteValid() &&
        regs.depth_buffer.DepthAddress() != regs.depth_buffer.DepthWriteAddress();
    const auto stencil_copy =
        regs.depth_render_override.force_stencil_dirty &&
        regs.depth_render_override.force_stencil_valid && regs.depth_buffer.StencilValid() &&
        regs.depth_buffer.StencilWriteValid() &&
        regs.depth_buffer.StencilAddress() != regs.depth_buffer.StencilWriteAddress();
    if (cb_disabled && (depth_copy || stencil_copy)) {
        // Games may disable color buffer and enable force depth/stencil dirty and valid to
        // do a copy from one depth-stencil surface to another, without a pixel shader.
        // We need to detect this case and perform the copy, otherwise it will have no effect.
        LOG_TRACE(Render_Vulkan, "Performing depth-stencil override copy");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        DepthStencilCopy(depth_copy, stencil_copy);
        return false;
    }

    return true;
}

void Rasterizer::PrepareRenderState(const GraphicsPipeline* pipeline) {
    T8_CP_PROF_SCOPE(Rasterizer_PrepareRenderState);
    // Prefetch render targets to handle overlaps with bound textures (e.g. mipgen)
    const auto& key = pipeline->GetGraphicsKey();
    const u64 rt_gen = T8_RT_GEN();
    const u64 tc_epoch = texture_cache.GetEpoch();
    const u64 rp_gen = scheduler.GetRenderPassGen();
    const u32 num_cbs = std::bit_width(key.mrt_mask);
    if (rs_cache.valid && rs_cache.rt_gen == rt_gen && rs_cache.tc_epoch == tc_epoch &&
        rs_cache.rp_gen == rp_gen && rs_cache.mrt_mask == key.mrt_mask &&
        rs_cache.color_samples == key.color_samples) {
        bool rebind = false;
        for (u32 cb = 0; cb < num_cbs; ++cb) {
            const auto image_id = rs_cache.cb_ids[cb];
            cb_descs[cb].first = image_id;
            if (image_id) {
                auto& image = texture_cache.GetImage(image_id);
                if (image.binding.needs_rebind) {
                    rebind = true;
                    break;
                }
                bound_images.emplace_back(image_id);
                image.binding.is_target = 1u;
                T1285::Written(image.info.guest_address,image.info.guest_size);
            }
        }
        if (!rebind) {
            db_desc.first = rs_cache.db_id;
            if (rs_cache.db_id) {
                auto& image = texture_cache.GetImage(rs_cache.db_id);
                if (image.binding.needs_rebind) {
                    rebind = true;
                } else {
                    bound_images.emplace_back(rs_cache.db_id);
                    image.binding.is_target = 1u;
                    T1285::Written(image.info.guest_address,image.info.guest_size);
                }
            }
        }
        if (!rebind) {
            return;
        }
        InvalidateRenderStateCache();
        ResetBindings();
    }

    const auto& regs = T8_REGS();
    if (regs.color_control.degamma_enable) {
        LOG_WARNING(Render_Vulkan, "Color buffers require gamma correction");
    }

    const bool skip_cb_binding =
        regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Disable;
    for (s32 cb = 0; cb < std::bit_width(key.mrt_mask); ++cb) {
        auto& [image_id, desc] = cb_descs[cb];
        const auto& col_buf = regs.color_buffers[cb];
        const u32 target_mask = regs.color_target_mask.GetMask(cb);
        if (skip_cb_binding || !col_buf || !target_mask || (key.mrt_mask & (1 << cb)) == 0) {
            image_id = {};
            continue;
        }
        const auto& hint = T8_LAST_CB_EXTENT(cb);
        std::construct_at(&desc, col_buf, hint);
        image_id = bound_images.emplace_back(texture_cache.FindImage(desc));
        auto& image = texture_cache.GetImage(image_id);
        image.binding.is_target = 1u;
        T1285::Written(image.info.guest_address,image.info.guest_size);
    }

    if ((regs.depth_control.depth_enable && regs.depth_buffer.DepthValid()) ||
        (regs.depth_control.stencil_enable && regs.depth_buffer.StencilValid())) {
        const auto htile_address = regs.depth_htile_data_base.GetAddress();
        const auto& hint = T8_LAST_DB_EXTENT();
        auto& [image_id, desc] = db_desc;
        std::construct_at(&desc, regs.depth_buffer, regs.depth_view, regs.depth_control,
                          htile_address, hint);
        image_id = bound_images.emplace_back(texture_cache.FindImage(desc));
        auto& image = texture_cache.GetImage(image_id);
        image.binding.is_target = 1u;
        T1285::Written(image.info.guest_address,image.info.guest_size);
    } else {
        db_desc.first = {};
    }
}

static std::pair<u32, u32> GetDrawOffsets(
    const AmdGpu::Regs& regs, const Shader::Info& info,
    const std::optional<Shader::Gcn::FetchShaderData>& fetch_shader) {
    u32 vertex_offset = regs.index_offset;
    u32 instance_offset = 0;
    if (fetch_shader) {
        if (vertex_offset == 0 && fetch_shader->vertex_offset_sgpr != -1) {
            vertex_offset = info.UserData()[fetch_shader->vertex_offset_sgpr];
        }
        if (fetch_shader->instance_offset_sgpr != -1) {
            instance_offset = info.UserData()[fetch_shader->instance_offset_sgpr];
        }
    }
    return {vertex_offset, instance_offset};
}

void Rasterizer::EliminateFastClear() {
    T8_CP_PROF_SCOPE(Rasterizer_EliminateFastClear);
    Candidate115::Preparation preparation115{scheduler};
    InvalidateRenderStateCache();
    const auto& col_buf = T8_REGS().color_buffers[0];
    if (!col_buf || !col_buf.info.fast_clear) {
        return;
    }
    VideoCore::TextureCache::ImageDesc desc(col_buf, T8_LAST_CB_EXTENT(0));
    const auto image_id = texture_cache.FindImage(desc);
    const auto& image_view = texture_cache.FindRenderTarget(image_id, desc);
    if (!texture_cache.IsMetaCleared(col_buf.CmaskAddress(), col_buf.view.slice_start)) {
        return;
    }
    for (u32 slice = col_buf.view.slice_start; slice <= col_buf.view.slice_max; ++slice) {
        texture_cache.TouchMeta(col_buf.CmaskAddress(), slice, false);
    }
    auto& image = texture_cache.GetImage(image_id);
    const auto clear_value = LiverpoolToVK::ColorBufferClearValue(col_buf);

    ScopeMarkerBegin(fmt::format("EliminateFastClear:MRT={:#x}:M={:#x}", col_buf.Address(),
                                 col_buf.CmaskAddress()));
    image.Clear(clear_value, desc.view_info.range);
    ScopeMarkerEnd();
}

#ifdef T8_DRAW_PIPE
void Rasterizer::RecordDraw(bool is_indexed, u32 index_offset, const GraphicsPipeline* pipeline) {
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    const auto& regs = T8_REGS();
    PrepareRenderState(pipeline);
    if (!BindResources(pipeline)) {
        return;
    }
    const auto state = BeginRendering(pipeline);

    buffer_cache.BindVertexBuffers(*pipeline, buffer_barriers);
    if (is_indexed) {
        buffer_cache.BindIndexBuffer(index_offset, buffer_barriers);
    }

    pipeline->BindResources(set_writes, buffer_barriers, push_data);
    UpdateDynamicState(pipeline, is_indexed);
    scheduler.BeginRendering(state);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(scheduler);
#endif
    if (rs_cache.valid) {
        rs_cache.rp_gen = scheduler.GetRenderPassGen();
    }
    if (T487::Active()) {
        const auto* ps = pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)];
        T487::Draw(ps ? ps->pgm_hash : 0);
    }

    const auto& vs_info = pipeline->GetStage(Shader::LogicalStage::Vertex);
    const auto& fetch_shader = pipeline->GetFetchShader();
    const auto [vertex_offset, instance_offset] = GetDrawOffsets(regs, vs_info, fetch_shader);

    const auto cmdbuf = scheduler.CommandBuffer();
    scheduler.BindGraphicsPipeline(pipeline->Handle());
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->BeforeDraw(liverpool->regs.reg_array[DbCountControl]);
    }
#endif

    if (is_indexed) {
        cmdbuf.drawIndexed(regs.num_indices, regs.num_instances.NumInstances(), 0,
                           s32(vertex_offset), instance_offset);
        preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    } else {
        cmdbuf.draw(regs.num_indices, regs.num_instances.NumInstances(), vertex_offset,
                    instance_offset);
        preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    }
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) T577Draw(scheduler,(pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)] ? pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)]->pgm_hash : 0));
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
    r0p_count(1,1); DebugState.IncDrawCall();
    T8::CpProf::RecordDraw();

    ResetBindings();
}
#endif

void Rasterizer::Draw(bool is_indexed, u32 index_offset) {
    T8_CP_PROF_SCOPE(Rasterizer_Draw);
    g_t8_draws.fetch_add(1, std::memory_order_relaxed);
#ifdef T8_DRAW_PIPE
    if (draw_pipe) {
        T8::Profile::CpScope pm4_timer{T8::Profile::cp_pm4_ns};
        if (!FilterDraw()) {
            return;
        }
        const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();
        if (!pipeline) {
            return;
        }
        if (PostDraw(is_indexed, index_offset, pipeline)) {
            return;
        }
        DrainDrawPipe(DrawPipe::ReasonDraw);
        RecordDraw(is_indexed, index_offset, pipeline);
        return;
    }
#endif
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    T8::Profile::CpScope pm4_timer{T8::Profile::cp_pm4_ns};
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    if (!FilterDraw()) {
        return;
    }

    const auto& regs = T8_REGS();
    const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();
    if (!pipeline) {
        return;
    }

    PrepareRenderState(pipeline);
    if (!BindResources(pipeline)) {
        return;
    }
    const auto state = BeginRendering(pipeline);

    buffer_cache.BindVertexBuffers(*pipeline, buffer_barriers);
    if (is_indexed) {
        buffer_cache.BindIndexBuffer(index_offset, buffer_barriers);
    }

    pipeline->BindResources(set_writes, buffer_barriers, push_data);
    UpdateDynamicState(pipeline, is_indexed);
    scheduler.BeginRendering(state);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(scheduler);
#endif
    if (rs_cache.valid) {
        rs_cache.rp_gen = scheduler.GetRenderPassGen();
    }
    if (T487::Active()) {
        const auto* ps = pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)];
        T487::Draw(ps ? ps->pgm_hash : 0);
    }

    const auto& vs_info = pipeline->GetStage(Shader::LogicalStage::Vertex);
    const auto& fetch_shader = pipeline->GetFetchShader();
    const auto [vertex_offset, instance_offset] = GetDrawOffsets(regs, vs_info, fetch_shader);

    const auto cmdbuf = scheduler.CommandBuffer();
    scheduler.BindGraphicsPipeline(pipeline->Handle());
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->BeforeDraw(liverpool->regs.reg_array[DbCountControl]);
    }
#endif

    if (is_indexed) {
        cmdbuf.drawIndexed(regs.num_indices, regs.num_instances.NumInstances(), 0,
                           s32(vertex_offset), instance_offset);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    } else {
        cmdbuf.draw(regs.num_indices, regs.num_instances.NumInstances(), vertex_offset,
                    instance_offset);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    }
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) T577Draw(scheduler,(pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)] ? pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)]->pgm_hash : 0));
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
    r0p_count(1,1); DebugState.IncDrawCall();
    T8::CpProf::RecordDraw();

    ResetBindings();
}

void Rasterizer::DrawIndirect(bool is_indexed, VAddr arg_address, u32 offset, u32 stride,
                              u32 max_count, VAddr count_address) {
    T8_CP_PROF_SCOPE(Rasterizer_DrawIndirect);
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    T8::Profile::CpScope pm4_timer{T8::Profile::cp_pm4_ns};
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    if (!FilterDraw()) {
        return;
    }

    const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();
    if (!pipeline) {
        return;
    }

    PrepareRenderState(pipeline);
    if (!BindResources(pipeline)) {
        return;
    }
    const auto state = BeginRendering(pipeline);

    buffer_cache.BindVertexBuffers(*pipeline, buffer_barriers);
    if (is_indexed) {
        buffer_cache.BindIndexBuffer(0, buffer_barriers);
    }

    const auto& [buffer, base] =
        buffer_cache.ObtainBuffer(arg_address + offset, stride * max_count, false);

    VideoCore::Buffer* count_buffer{};
    u32 count_base{};
    if (count_address != 0) {
        std::tie(count_buffer, count_base) = buffer_cache.ObtainBuffer(count_address, 4, false);
    }

    if (auto barrier = buffer->GetBarrier(vk::AccessFlagBits2::eIndirectCommandRead,
                                          vk::PipelineStageFlagBits2::eDrawIndirect)) {
        buffer_barriers.emplace_back(*barrier);
    }
    if (count_buffer) {
        if (auto barrier = count_buffer->GetBarrier(vk::AccessFlagBits2::eIndirectCommandRead,
                                                    vk::PipelineStageFlagBits2::eDrawIndirect)) {
            buffer_barriers.emplace_back(*barrier);
        }
    }

    pipeline->BindResources(set_writes, buffer_barriers, push_data);
    UpdateDynamicState(pipeline, is_indexed);
    scheduler.BeginRendering(state);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(scheduler);
#endif
    if (rs_cache.valid) {
        rs_cache.rp_gen = scheduler.GetRenderPassGen();
    }
    if (T487::Active()) {
        const auto* ps = pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)];
        T487::Draw(ps ? ps->pgm_hash : 0);
    }

    // We can safely ignore both SGPR UD indices and results of fetch shader parsing, as vertex and
    // instance offsets will be automatically applied by Vulkan from indirect args buffer.

    const auto cmdbuf = scheduler.CommandBuffer();
    scheduler.BindGraphicsPipeline(pipeline->Handle());
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->BeforeDraw(liverpool->regs.reg_array[DbCountControl]);
    }
#endif

    if (is_indexed) {
        ASSERT(sizeof(VkDrawIndexedIndirectCommand) == stride);

        if (count_address != 0) {
            cmdbuf.drawIndexedIndirectCount(buffer->Handle(), base, count_buffer->Handle(),
                                            count_base, max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        } else {
            cmdbuf.drawIndexedIndirect(buffer->Handle(), base, max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        }
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) T577Draw(scheduler,(pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)] ? pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)]->pgm_hash : 0));
        if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
        r0p_count(1,1); DebugState.IncDrawCall();
    } else {
        ASSERT(sizeof(VkDrawIndirectCommand) == stride);

        if (count_address != 0) {
            cmdbuf.drawIndirectCount(buffer->Handle(), base, count_buffer->Handle(), count_base,
                                     max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        } else {
            cmdbuf.drawIndirect(buffer->Handle(), base, max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        }
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) T577Draw(scheduler,(pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)] ? pipeline->GetStages()[u32(Shader::LogicalStage::Fragment)]->pgm_hash : 0));
        if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
        r0p_count(1,1); DebugState.IncDrawCall();
        T8::CpProf::RecordDraw();
    }

    ResetBindings();
}

void Rasterizer::DispatchDirect() {
    T8_CP_PROF_SCOPE(Rasterizer_DispatchDirect);
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonCompute);
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    T8::Profile::CpScope pm4_timer{T8::Profile::cp_pm4_ns};
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    const auto& cs_program = liverpool->GetCsRegs();
    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();
    if (!pipeline) {
        return;
    }

    const auto& cs = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (ExecuteShaderHLE(cs, T8_REGS(), cs_program, *this)) {
        return;
    }

    if (!BindResources(pipeline)) {
        return;
    }

    scheduler.EndRendering();
    pipeline->BindResources(set_writes, buffer_barriers, push_data);

    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());
    if (T487::Active()) T487::BeginCompute(scheduler,cs.pgm_hash,-1);
    Blackbox116::Capture(scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick(),pipeline->Handle(),pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,set_writes,push_data,false,cs_program.dim_x,cs_program.dim_y,cs_program.dim_z,vk::Buffer{},0,0,std::ranges::any_of(pipeline->GetStage(Shader::LogicalStage::Compute).buffers,[](const auto& d){return d.buffer_type==Shader::BufferType::BdaPagetable;}));
    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);
    {
        VAddr fill_addr = 0;
        u64 fill_size = 0;
        u8 fill_byte = 0;
        if (DetectUniformStencilFill(cs, cs_program, fill_addr, fill_size, fill_byte)) {
            const u64 clamped_size = memory->ClampRangeSize(fill_addr, fill_size);
            if (clamped_size > 0) {
                texture_cache.MarkUniformStencilFill(fill_addr, clamped_size, fill_byte);
            }
        }
    }
    Candidate115::AfterDispatch(cmdbuf);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    if (T487::Active()) T487::EndCompute(scheduler);
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) T577Mark(scheduler,0,pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash);
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(1);
    DebugState.IncDispatch();
    T8::CpProf::RecordDispatch();

    ResetBindings();
}

void Rasterizer::DispatchIndirect(VAddr address, u32 offset, u32 size) {
    T8_CP_PROF_SCOPE(Rasterizer_DispatchIndirect);
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonCompute);
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    T8::Profile::CpScope pm4_timer{T8::Profile::cp_pm4_ns};
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    const auto& cs_program = liverpool->GetCsRegs();
    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();
    if (!pipeline) {
        return;
    }

    if (!BindResources(pipeline)) {
        return;
    }

    const auto [buffer, base] = buffer_cache.ObtainBuffer(address + offset, size, false);

    if (auto barrier = buffer->GetBarrier(vk::AccessFlagBits2::eIndirectCommandRead,
                                          vk::PipelineStageFlagBits2::eDrawIndirect)) {
        buffer_barriers.emplace_back(*barrier);
    }

    scheduler.EndRendering();
    pipeline->BindResources(set_writes, buffer_barriers, push_data);

    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());
    if (T487::Active()) T487::BeginCompute(scheduler,pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,-1);
    Blackbox116::Capture(scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick(),pipeline->Handle(),pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,set_writes,push_data,true,0,0,0,buffer->Handle(),base,size,std::ranges::any_of(pipeline->GetStage(Shader::LogicalStage::Compute).buffers,[](const auto& d){return d.buffer_type==Shader::BufferType::BdaPagetable;}));
    cmdbuf.dispatchIndirect(buffer->Handle(), base);
    Candidate115::AfterDispatch(cmdbuf);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    if (T487::Active()) T487::EndCompute(scheduler);
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) T577Mark(scheduler,0,pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash);
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(1);
    DebugState.IncDispatch();
    T8::CpProf::RecordDispatch();

    ResetBindings();
}

void Rasterizer::FlushPeriodically() {
    if (submit_draw_interval == 0) {
        return;
    }
    if (const u64 tick = scheduler.CurrentTick(); tick != last_submit_tick) {
        last_submit_tick = tick;
        draws_since_submit = 0;
    }
    if (++draws_since_submit >= submit_draw_interval) {
        Flush();
    }
}

u64 Rasterizer::Flush() {
    T8_CP_PROF_SCOPE(Rasterizer_Flush);
    T8_DRAIN_DRAW_PIPE();
    const u64 current_tick = scheduler.CurrentTick();
    SubmitInfo info{};
    scheduler.Flush(info);
    return current_tick;
}

void Rasterizer::Finish() {
    T8_DRAIN_DRAW_PIPE();
    scheduler.Finish();
}

void Rasterizer::OnSubmit() {
    T8_CP_PROF_SCOPE(Rasterizer_OnSubmit);
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->OnFrameBoundary();
    }
#endif
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonSubmissionEnd);
    const auto& journal_counts115=T1285::counts;
    Journal115::Publish({uint64_t(Candidate115::a),uint64_t(Candidate115::b),uint64_t(T1285::enabled),
        Candidate115::preparations.load(),Candidate115::kept_retirements.load(),Candidate115::rotations.load(),
        Candidate115::barriers.load(),Candidate115::invalid_destinations.load(),journal_counts115.considered,
        journal_counts115.copied,journal_counts115.bytes,journal_counts115.excluded,journal_counts115.dirty,
        journal_counts115.image,journal_counts115.pressure,uint64_t(T1285::uncertain)});
    static uint64_t coverage_submits115{};
    if((++coverage_submits115 % 1024)==0) Candidate115::Evidence(
        "115 coverage submits=%llu A=%u B=%u preparations=%llu kept_retirements=%llu arena_rotations=%llu barriers=%llu invalid_destinations=%llu\n",
        (unsigned long long)coverage_submits115,Candidate115::a,Candidate115::b,
        (unsigned long long)Candidate115::preparations.load(),(unsigned long long)Candidate115::kept_retirements.load(),
        (unsigned long long)Candidate115::rotations.load(),(unsigned long long)Candidate115::barriers.load(),
        (unsigned long long)Candidate115::invalid_destinations.load());
    if(T1285::enabled && (++T1285::counts.submits % 1024)==0) {
        const auto& c=T1285::counts;
        LOG_INFO(Render_Vulkan,"T1285 aggregate submits={} considered={} copied={} bytes={} excluded={} dirty={} image={} pressure={} high_offset={} max_copy={} history_bytes={} uncertain={} pool_bytes=4194304 extra_pool_bytes=4194304",
            c.submits,c.considered,c.copied,c.bytes,c.excluded,c.dirty,c.image,c.pressure,
            c.high_offset,c.max_copy,T1285::writes.capacity()*sizeof(T1285::Range),T1285::uncertain);
    }
    if (fault_process_pending) {
        fault_process_pending = false;
        buffer_cache.ProcessFaultBuffer();
    }
    texture_cache.ProcessDownloadImages();
    texture_cache.RunGarbageCollector();
    buffer_cache.RunGarbageCollector();
}

#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
#if defined(T8_DRAW_PIPE)
static u64 OcclRunInOrder(DrawPipe* draw_pipe, void (*fn)(void*), const void* arg, u32 arg_bytes) {
    if (!draw_pipe || DrawPipe::OnStageB()) {
        if (fn) {
            fn(const_cast<void*>(arg));
        }
        return 0;
    }
    ASSERT(arg_bytes == 0 || arg != nullptr);
    constexpr size_t base_off = sizeof(DrawPacketHeader) + sizeof(DrawCallbackHeader);
    constexpr size_t align = 16;
    const size_t max_payload = base_off + (align - 1) + size_t{arg_bytes};
    ASSERT(max_payload <= (4u << 20) - 64u);

    const u64 pkt = draw_pipe->NextPacket();
    u8* base = draw_pipe->Begin(static_cast<u32>(max_payload));
    auto* hdr = reinterpret_cast<DrawPacketHeader*>(base);
    *hdr = {};
    hdr->kind = 1;

    const uintptr_t raw_addr = reinterpret_cast<uintptr_t>(base + base_off);
    const size_t arg_pad = (align - (raw_addr & (align - 1))) & (align - 1);
    const size_t arg_off = base_off + arg_pad;
    const u32 payload_bytes = static_cast<u32>(arg_off + arg_bytes);

    auto* cb = reinterpret_cast<DrawCallbackHeader*>(base + sizeof(DrawPacketHeader));
    cb->fn = fn;
    cb->arg_bytes = arg_bytes;
    cb->arg_offset = static_cast<u32>(arg_off);

    if (arg_bytes > 0) {
        std::memcpy(base + arg_off, arg, arg_bytes);
    }

    draw_pipe->Commit(payload_bytes);
    return pkt;
}
#endif

bool Rasterizer::OcclusionDump(VAddr address, u32 num_dbs, u32 stride) {
#if defined(T8_DRAW_PIPE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        struct OcclusionDumpArgs {
            Rasterizer* self;
            VAddr address;
            u32 num_dbs;
            u32 stride;
        };
        const OcclusionDumpArgs args{this, address, num_dbs, stride};
        if (OcclRunInOrder(
                draw_pipe.get(),
                [](void* raw) {
                    const auto* a = static_cast<const OcclusionDumpArgs*>(raw);
                    a->self->OcclusionDump(a->address, a->num_dbs, a->stride);
                },
                &args, sizeof(args)) != 0) {
            return true;
        }
    }
#endif
    return s_occlusion ? s_occlusion->Dump(address, num_dbs, stride) : false;
}

void Rasterizer::OnFence() {
#if defined(T8_DRAW_PIPE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        struct OnFenceArgs {
            Rasterizer* self;
        };
        const OnFenceArgs args{this};
        if (OcclRunInOrder(
                draw_pipe.get(),
                [](void* raw) {
                    static_cast<const OnFenceArgs*>(raw)->self->OnFence();
                },
                &args, sizeof(args)) != 0) {
            return;
        }
    }
#endif
    if (s_occlusion) {
        s_occlusion->OnFence();
    }
}

OcclusionCounter::Stats Rasterizer::TakeOcclusionStats() {
    return s_occlusion ? s_occlusion->TakeStats() : OcclusionCounter::Stats{};
}
#endif

bool Rasterizer::BindResources(const Pipeline* pipeline) {
    T8_CP_PROF_SCOPE(Rasterizer_BindResources);
    T1285::consumer=false;
    if (IsComputeImageCopy(pipeline) || IsComputeMetaClear(pipeline) ||
        IsComputeImageClear(pipeline)) {
        return false;
    }

    // Recompute before every draw/dispatch across ALL stages. With any writable
    // binding we conservatively exclude the whole consumer, including disjoint ones.
    T1285::consumer=false;
    if (T1285::enabled) {
        bool safe=true;
        for (const auto* info : pipeline->GetStages()) {
            if (!info) continue;
            if (info->uses_dma) T1285::uncertain=true; // unbounded writes, sticky
            if (info->uses_dma || !info->images.empty()) safe=false;
            for (const auto& desc : info->buffers)
                if (desc.IsSpecial() || desc.is_written || desc.is_formatted) safe=false;
        }
        T1285::consumer=safe && !T1285::uncertain;
        if (!T1285::consumer) ++T1285::counts.excluded;
    }
    const bool snapshot_consumer=T1285::consumer;
    T1285::consumer=false;
    set_write_index = 0;
    set_writes.clear();
    buffer_barriers.clear();
    buffer_infos.clear();
    image_infos.clear();

    bool uses_dma = false;

    // Texture uploads can merge cached buffers. Resolve every stage's textures
    // before taking the buffer handles that the draw/dispatch will consume.
    Shader::Backend::Bindings binding{};
    boost::container::static_vector<std::pair<const Shader::Info*, Shader::Backend::Bindings>, 6>
        buffer_stages;
    push_data = MakeUserData(T8_REGS());
    for (const auto* stage : pipeline->GetStages()) {
        if (!stage) {
            continue;
        }
        set_writes.resize(set_writes.size() + stage->buffers.size() + stage->images.size() +
                          stage->samplers.size());
        stage->PushUd(binding, push_data);
        buffer_stages.emplace_back(stage, binding);
        binding.unified += stage->buffers.size();
        binding.buffer += stage->buffers.size();
        BindTextures(*stage, binding);
        uses_dma |= stage->uses_dma;
    }
    for (auto& [stage, buffer_binding] : buffer_stages) {
        T1285::consumer=snapshot_consumer;
        BindBuffers(*stage, buffer_binding, push_data);
        T1285::consumer=false;
    }

    if (uses_dma) {
        // We only use fault buffer for DMA right now.
        Common::RecursiveSharedLock lock{mapped_ranges_mutex};
        for (auto& range : mapped_ranges) {
            buffer_cache.SynchronizeBuffersInRange(range.lower(), range.upper() - range.lower());
        }
        fault_process_pending = true;
    }

    return true;
}

bool Rasterizer::IsComputeMetaClear(const Pipeline* pipeline) {
    if (!pipeline->IsCompute()) {
        return false;
    }

    // Most of the time when a metadata is updated with a shader it gets cleared. It means
    // we can skip the whole dispatch and update the tracked state instead. Also, it is not
    // intended to be consumed and in such rare cases (e.g. HTile introspection, CRAA) we
    // will need its full emulation anyways.
    const auto& info = pipeline->GetStage(Shader::LogicalStage::Compute);

    // Assume if a shader reads metadata, it is a copy shader.
    for (const auto& desc : info.buffers) {
        const VAddr address = desc.GetSharp(info).base_address;
        if (!desc.IsSpecial() && !desc.is_written && texture_cache.IsMeta(address)) {
            return false;
        }
    }

    // Metadata surfaces are tiled and thus need address calculation to be written properly.
    // If a shader wants to encode HTILE, for example, from a depth image it will have to compute
    // proper tile address from dispatch invocation id. This address calculation contains an xor
    // operation so use it as a heuristic for metadata writes that are probably not clears.
    if (!info.has_bitwise_xor) {
        // Assume if a shader writes metadata without address calculation, it is a clear shader.
        for (const auto& desc : info.buffers) {
            const VAddr address = desc.GetSharp(info).base_address;
            if (!desc.IsSpecial() && desc.is_written && texture_cache.ClearMeta(address)) {
                // Assume all slices were updates
                LOG_TRACE(Render_Vulkan, "Metadata update skipped");
                return true;
            }
        }
    }
    return false;
}

bool Rasterizer::IsComputeImageCopy(const Pipeline* pipeline) {
    if (!pipeline->IsCompute()) {
        return false;
    }

    // Ensure shader only has 2 bound buffers
    const auto& cs_pgm = liverpool->GetCsRegs();
    const auto& info = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (cs_pgm.num_thread_x.full != 64 || info.buffers.size() != 2 || !info.images.empty()) {
        return false;
    }

    // Those 2 buffers must both be formatted. One must be source and another destination.
    const auto& desc0 = info.buffers[0];
    const auto& desc1 = info.buffers[1];
    if (!desc0.is_formatted || !desc1.is_formatted || desc0.is_written == desc1.is_written) {
        return false;
    }

    // Buffers must have the same size and each thread of the dispatch must copy 1 dword of data
    const AmdGpu::Buffer buf0 = desc0.GetSharp(info);
    const AmdGpu::Buffer buf1 = desc1.GetSharp(info);
    if (buf0.GetSize() != buf1.GetSize() || cs_pgm.dim_x != (buf0.GetSize() / 256)) {
        return false;
    }

    // Find images the buffer alias
    const auto image0_id = texture_cache.FindImageFromRange(buf0.base_address, buf0.GetSize());
    if (!image0_id) {
        return false;
    }
    const auto image1_id =
        texture_cache.FindImageFromRange(buf1.base_address, buf1.GetSize(), false);
    if (!image1_id) {
        return false;
    }

    // Image copy must be valid
    VideoCore::Image& image0 = texture_cache.GetImage(image0_id);
    VideoCore::Image& image1 = texture_cache.GetImage(image1_id);
    if (image0.info.guest_size != image1.info.guest_size ||
        image0.info.pitch != image1.info.pitch || image0.info.guest_size != buf0.GetSize() ||
        image0.info.num_bits != image1.info.num_bits) {
        return false;
    }

    // Perform image copy
    VideoCore::Image& src_image = desc0.is_written ? image1 : image0;
    VideoCore::Image& dst_image = desc0.is_written ? image0 : image1;
    if (instance.IsMaintenance8Supported() ||
        src_image.info.props.is_depth == dst_image.info.props.is_depth) {
        dst_image.CopyImage(src_image);
    } else {
        const auto& copy_buffer =
            buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::DeviceLocal);
        dst_image.CopyImageWithBuffer(src_image, copy_buffer.Handle(), 0);
    }
    T1285::Written(dst_image.info.guest_address,dst_image.info.guest_size);
    dst_image.flags |= VideoCore::ImageFlagBits::GpuModified;
    dst_image.flags &= ~VideoCore::ImageFlagBits::Dirty;
    return true;
}

bool Rasterizer::IsComputeImageClear(const Pipeline* pipeline) {
    if (!pipeline->IsCompute()) {
        return false;
    }

    // Ensure shader only has 2 bound buffers
    const auto& cs_pgm = liverpool->GetCsRegs();
    const auto& info = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (cs_pgm.num_thread_x.full != 64 || info.buffers.size() != 2 || !info.images.empty()) {
        return false;
    }

    // From those 2 buffers, first must hold the clear vector and second the image being cleared
    const auto& desc0 = info.buffers[0];
    const auto& desc1 = info.buffers[1];
    if (desc0.is_formatted || !desc1.is_formatted || desc0.is_written || !desc1.is_written) {
        return false;
    }

    // First buffer must have size of vec4 and second the size of a single layer
    const AmdGpu::Buffer buf0 = desc0.GetSharp(info);
    const AmdGpu::Buffer buf1 = desc1.GetSharp(info);
    const u32 buf1_bpp = AmdGpu::NumBitsPerBlock(buf1.GetDataFmt());
    if (buf0.GetSize() != 16 || (cs_pgm.dim_x * 128ULL * (buf1_bpp / 8)) != buf1.GetSize()) {
        return false;
    }

    // Find image the buffer alias
    const auto image1_id =
        texture_cache.FindImageFromRange(buf1.base_address, buf1.GetSize(), false);
    if (!image1_id) {
        return false;
    }

    // Image clear must be valid
    VideoCore::Image& image1 = texture_cache.GetImage(image1_id);
    if (image1.info.guest_size != buf1.GetSize() || image1.info.num_bits != buf1_bpp ||
        image1.info.props.is_depth) {
        return false;
    }

    // Perform image clear
    const float* values = T8::GuestCast<float*>(buf0.base_address);
    const vk::ClearValue clear = {
        .color = {.float32 = std::array<float, 4>{values[0], values[1], values[2], values[3]}},
    };
    const VideoCore::SubresourceRange range = {
        .base =
            {
                .level = 0,
                .layer = 0,
            },
        .extent = image1.info.resources,
    };
    image1.Clear(clear, range);
    T1285::Written(image1.info.guest_address,image1.info.guest_size);
    image1.flags |= VideoCore::ImageFlagBits::GpuModified;
    image1.flags &= ~VideoCore::ImageFlagBits::Dirty;
    return true;
}

void Rasterizer::BindBuffers(const Shader::Info& stage, Shader::Backend::Bindings& binding,
                             Shader::PushData& push_data) {
    T8_CP_PROF_SCOPE(Rasterizer_BindBuffers);
    buffer_bindings.clear();

    for (const auto& desc : stage.buffers) {
        const auto vsharp = desc.GetSharp(stage);
        if (!desc.IsSpecial() && vsharp.base_address != 0 && vsharp.GetSize() > 0) {
            const u64 size = memory->ClampRangeSize(vsharp.base_address, vsharp.GetSize());
            const auto buffer_id = buffer_cache.FindBuffer(vsharp.base_address, size);
            buffer_bindings.emplace_back(buffer_id, vsharp, size);
        } else {
            buffer_bindings.emplace_back(VideoCore::BufferId{}, vsharp, 0);
        }
    }

    // Second pass to re-bind buffers that were updated after binding
    for (u32 i = 0; i < buffer_bindings.size(); i++) {
        const auto& [buffer_id, vsharp, size] = buffer_bindings[i];
        const auto& desc = stage.buffers[i];
        const u32 alignment = instance.StorageMinAlignment();
        // Buffer is not from the cache, either a special buffer or unbound.
        if (!buffer_id) {
            if (desc.buffer_type == Shader::BufferType::GdsBuffer) {
                const auto* gds_buf = buffer_cache.GetGdsBuffer();
                buffer_infos.emplace_back(gds_buf->Handle(), 0, gds_buf->SizeBytes());
            } else if (desc.buffer_type == Shader::BufferType::Flatbuf) {
                auto& vk_buffer = buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
                const u32 ubo_size = stage.FlatUserData().size() * sizeof(u32);
                const u64 offset =
                    vk_buffer.Copy(stage.FlatUserData().data(), ubo_size, alignment);
                buffer_infos.emplace_back(vk_buffer.Handle(), offset, ubo_size);
            } else if (desc.buffer_type == Shader::BufferType::ClipPlanes) {
                // Permutations compiled without enabled planes never read the buffer, so the
                // declared binding is satisfied with a null descriptor instead of a copy.
                if (T8_REGS().clipper_control.user_clip_plane_enable == 0) {
                    buffer_infos.emplace_back(VK_NULL_HANDLE, 0, VK_WHOLE_SIZE);
                } else {
                    auto& vk_buffer = buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
                    std::array<float, AmdGpu::NUM_CLIP_PLANES * 4> planes{};
                    for (u32 i = 0; i < AmdGpu::NUM_CLIP_PLANES; ++i) {
                        const auto& plane = T8_REGS().clip_user_data[i];
                        planes[i * 4 + 0] = std::bit_cast<float>(plane.data_x);
                        planes[i * 4 + 1] = std::bit_cast<float>(plane.data_y);
                        planes[i * 4 + 2] = std::bit_cast<float>(plane.data_z);
                        planes[i * 4 + 3] = std::bit_cast<float>(plane.data_w);
                    }
                    const u32 ubo_size = static_cast<u32>(sizeof(planes));
                    const u64 offset = vk_buffer.Copy(planes.data(), ubo_size, alignment);
                    buffer_infos.emplace_back(vk_buffer.Handle(), offset, ubo_size);
                }
            } else if (desc.buffer_type == Shader::BufferType::BdaPagetable) {
                const auto* bda_buffer = buffer_cache.GetBdaPageTableBuffer();
                buffer_infos.emplace_back(bda_buffer->Handle(), 0, bda_buffer->SizeBytes());
            } else if (desc.buffer_type == Shader::BufferType::FaultBuffer) {
                const auto* fault_buffer = buffer_cache.GetFaultBuffer();
                buffer_infos.emplace_back(fault_buffer->Handle(), 0, fault_buffer->SizeBytes());
            } else if (desc.buffer_type == Shader::BufferType::SharedMemory) {
                auto& lds_buffer = buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
                const auto& cs_program = liverpool->GetCsRegs();
                const auto lds_size = cs_program.SharedMemSize() * cs_program.NumWorkgroups();
                const auto [data, offset] = lds_buffer.Map(lds_size, alignment);
                std::memset(data, 0, lds_size);
                if(Candidate115::a) lds_buffer.Commit();
                buffer_infos.emplace_back(lds_buffer.Handle(), offset, lds_size);
            } else {
                buffer_infos.emplace_back(VK_NULL_HANDLE, 0, VK_WHOLE_SIZE);
            }
        } else {
            const auto [vk_buffer, offset] = buffer_cache.ObtainBuffer(
                vsharp.base_address, size, desc.is_written, desc.is_formatted, buffer_id);
            const u32 offset_aligned = Common::AlignDown(offset, alignment);
            const u32 adjust = offset - offset_aligned;
            if (adjust % 4 != 0) {
                LOG_WARNING(Render_Vulkan, "Buffer binding {} in shader {:#x} isn't dword aligned",
                            i, stage.pgm_hash);
            }
            push_data.AddOffset(binding.buffer, adjust);
            buffer_infos.emplace_back(vk_buffer->Handle(), offset_aligned, size + adjust);
            if (auto barrier =
                    vk_buffer->GetBarrier(desc.is_written ? vk::AccessFlagBits2::eShaderWrite
                                                          : vk::AccessFlagBits2::eShaderRead,
                                          vk::PipelineStageFlagBits2::eAllCommands)) {
                buffer_barriers.emplace_back(*barrier);
            }
            if (desc.is_written) {
                texture_cache.InvalidateMemoryFromGPU(vsharp.base_address, size);
            }
        }

        auto& set_write = set_writes[set_write_index++];
        set_write.dstSet = VK_NULL_HANDLE;
        set_write.dstBinding = binding.unified++;
        set_write.dstArrayElement = 0;
        set_write.descriptorCount = 1;
        set_write.descriptorType = vk::DescriptorType::eStorageBuffer;
        set_write.pBufferInfo = &buffer_infos.back();
        ++binding.buffer;
    }
}

namespace {

static_assert(sizeof(AmdGpu::Image) == 32);
static_assert(sizeof(AmdGpu::Sampler) == 16);

[[nodiscard]] inline u64 HashTexL1Key(const std::array<u64, 4>& tsharp_words,
                                      const VideoCore::ImageViewInfo& view_info) noexcept {
    u64 h = tsharp_words[0] ^ (tsharp_words[1] * 0x9e3779b97f4a7c15ULL) ^
            (tsharp_words[2] * 0xbf58476d1ce4e5b9ULL) ^
            (tsharp_words[3] * 0x94d049bb133111ebULL);
    h ^= static_cast<u64>(view_info.type) << 1;
    h ^= static_cast<u64>(view_info.format) << 9;
    h ^= static_cast<u64>(view_info.range.base.level) << 21;
    h ^= static_cast<u64>(view_info.range.extent.levels) << 27;
    h ^= static_cast<u64>(view_info.range.base.layer) << 33;
    h ^= static_cast<u64>(view_info.range.extent.layers) << 45;
    h ^= static_cast<u64>(view_info.is_storage) << 63;
    h ^= h >> 30;
    h *= 0xbf58476d1ce4e5b9ULL;
    h ^= h >> 27;
    return h;
}

[[nodiscard]] inline u64 HashSamplerL1Key(const std::array<u64, 2>& ssharp_words,
                                          VAddr ta_bc_addr) noexcept {
    u64 h = ssharp_words[0] ^ (ssharp_words[1] * 0x9e3779b97f4a7c15ULL) ^
            (ta_bc_addr * 0xbf58476d1ce4e5b9ULL);
    h ^= h >> 33;
    h *= 0xff51afd7ed558ccdULL;
    h ^= h >> 33;
    return h;
}

} // namespace

void Rasterizer::BindTextures(const Shader::Info& stage, Shader::Backend::Bindings& binding) {
    T8_CP_PROF_SCOPE(Rasterizer_BindTextures);
    image_bindings.clear();
    const u32 first_image_idx = image_infos.size();
    const u64 tc_epoch = texture_cache.GetEpoch();
    const auto hash_mode = T8::Diag::Get(T8_DIAG_HASH);
    const bool allow_tex_l1_mode = (hash_mode == T8_HASH_OFF || hash_mode == T8_HASH_TRACKED);
    // For loading/storing to explicit mip levels, when no native instruction support, bind an array
    // of descriptors consecutively, 1 for each mip level. The shader can index this with LOD
    // operand.
    // This array holds the size of each consecutive array with the number of bindings consumed.
    // This is currently always 1 for anything other than mip fallback arrays.
    boost::container::small_vector<u32, 8> image_descriptor_array_sizes;

    for (const auto& image_desc : stage.images) {
        const auto tsharp = image_desc.GetSharp(stage);

        const auto data_fmt = tsharp.GetDataFmt();
        const auto num_fmt = tsharp.GetNumberFmt();
        if (tsharp.Address() == 0 || data_fmt == AmdGpu::DataFormat::FormatInvalid) {
            image_bindings.emplace_back();
            image_descriptor_array_sizes.push_back(1);
            continue;
        }

        if (!memory->IsValidGpuMapping(tsharp.Address(), 0) || tsharp.pitch < tsharp.width ||
            !magic_enum::enum_contains(data_fmt) || !magic_enum::enum_contains(num_fmt)) {
            LOG_WARNING(Render_Vulkan,
                        "Rejecting invalid T# address={:#x}, pitch={}, width={}, "
                        "data_format={}, num_format={}",
                        tsharp.Address(), tsharp.pitch, tsharp.width, static_cast<u32>(data_fmt),
                        static_cast<u32>(num_fmt));
            image_bindings.emplace_back();
            image_descriptor_array_sizes.push_back(1);
            continue;
        }

        const Shader::MipStorageFallbackMode mip_fallback_mode = image_desc.mip_fallback_mode;
        const u32 num_bindings = image_desc.NumBindings(stage);
        const auto tsharp_words = std::bit_cast<std::array<u64, 4>>(tsharp);
        const VideoCore::ImageViewInfo base_view_info{tsharp, image_desc};

        for (auto i = 0; i < num_bindings; i++) {
            auto& entry_binding = image_bindings.emplace_back();
            entry_binding.is_storage = image_desc.is_written;
            entry_binding.tsharp_words = tsharp_words;
            entry_binding.tsharp = tsharp;
            entry_binding.image_desc = image_desc;

            VideoCore::ImageViewInfo view_info = base_view_info;
            if (mip_fallback_mode == Shader::MipStorageFallbackMode::ConstantIndex) {
                ASSERT(num_bindings == 1);
                view_info.range.base.level += image_desc.constant_mip_index;
                view_info.range.extent.levels = 1;
            } else if (mip_fallback_mode == Shader::MipStorageFallbackMode::DynamicIndex) {
                view_info.range.base.level += i;
                view_info.range.extent.levels = 1;
            }
            entry_binding.range = view_info.range;

            const bool allow_tex_l1 = !image_desc.is_written && allow_tex_l1_mode;
            if (allow_tex_l1) {
                const size_t set_idx = HashTexL1Key(tsharp_words, view_info) & (TEX_L1_SETS - 1);
                const auto& set = tex_l1_cache[set_idx];
                bool l1_hit = false;
                for (size_t w = 0; w < TEX_L1_WAYS; ++w) {
                    const auto& l1 = set[w];
                    if (l1.epoch == tc_epoch && l1.tsharp_words == tsharp_words &&
                        l1.view_info == view_info) {
                        texture_cache.UpdateImage(l1.image_id);
                        auto& image = texture_cache.GetImage(l1.image_id);
                        if (!image.binding.needs_rebind && texture_cache.GetEpoch() == tc_epoch) {
                            if (image.binding.is_bound) {
                                image.binding.force_general |= image_desc.is_written;
                            }
                            image.binding.is_bound = 1u;
                            T1285::Written(image.info.guest_address, image.info.guest_size);
                            entry_binding.image_id = l1.image_id;
                            entry_binding.vk_view = l1.vk_image_view;
                            l1_hit = true;
                        }
                        break;
                    }
                }
                if (l1_hit) {
                    continue;
                }
            }

            std::construct_at(&entry_binding.desc, tsharp, image_desc);
            entry_binding.desc.view_info = view_info;
            entry_binding.has_desc = true;

            auto image_id = texture_cache.FindImage(entry_binding.desc);
            entry_binding.range = entry_binding.desc.view_info.range;
            entry_binding.view_info_mutated = !(entry_binding.desc.view_info == view_info);
            auto* image = &texture_cache.GetImage(image_id);
            if (auto depth_image_id = texture_cache.GetAssociatedDepth(*image)) {
                // If this image has an associated depth image, it's a stencil attachment.
                // Redirect the access to the actual depth-stencil buffer.
                image_id = depth_image_id;
                image = &texture_cache.GetImage(image_id);
            }
            if (image->binding.is_bound) {
                // The image is already bound. In case if it is about to be used as storage we
                // need to force general layout on it.
                image->binding.force_general |= image_desc.is_written;
            }
            image->binding.is_bound = 1u;
            T1285::Written(image->info.guest_address,image->info.guest_size);
            entry_binding.image_id = image_id;
        }

        image_descriptor_array_sizes.push_back(num_bindings);
    }

    // Second pass to re-bind images that were updated after binding
    for (auto& b : image_bindings) {
        if (!b.image_id) {
            image_infos.emplace_back(VK_NULL_HANDLE, VK_NULL_HANDLE, vk::ImageLayout::eGeneral);
        } else {
            if (auto& old_image = texture_cache.GetImage(b.image_id);
                old_image.binding.needs_rebind) {
                old_image.binding = {};
                if (!b.has_desc) {
                    std::construct_at(&b.desc, b.tsharp, b.image_desc);
                    b.desc.view_info.range = b.range;
                    b.has_desc = true;
                }
                b.image_id = texture_cache.FindImage(b.desc);
                b.range = b.desc.view_info.range;
                b.view_info_mutated = true;
                b.vk_view = VK_NULL_HANDLE;
            }

            bound_images.emplace_back(b.image_id);

            auto& image = texture_cache.GetImage(b.image_id);
            vk::ImageView vk_view = b.vk_view;
            if (!vk_view) {
                if (!b.has_desc) {
                    std::construct_at(&b.desc, b.tsharp, b.image_desc);
                    b.desc.view_info.range = b.range;
                    b.has_desc = true;
                }
                auto& image_view = texture_cache.FindTexture(b.image_id, b.desc);
                vk_view = *image_view.image_view;

                if (!b.is_storage && !b.view_info_mutated && allow_tex_l1_mode) {
                    const size_t set_idx =
                        HashTexL1Key(b.tsharp_words, b.desc.view_info) & (TEX_L1_SETS - 1);
                    const u8 way = tex_l1_next_way[set_idx];
                    tex_l1_next_way[set_idx] = (way + 1) & (TEX_L1_WAYS - 1);
                    tex_l1_cache[set_idx][way] = {
                        .epoch = texture_cache.GetEpoch(),
                        .tsharp_words = b.tsharp_words,
                        .view_info = b.desc.view_info,
                        .image_id = b.image_id,
                        .vk_image_view = vk_view,
                    };
                }
            }

            // The image is either bound as storage in a separate descriptor or bound as render
            // target in feedback loop. Depth images are excluded because they can't be bound as
            // storage and feedback loop doesn't make sense for them
            if ((image.binding.force_general || image.binding.is_target) &&
                !image.info.props.is_depth) {
                image.Transit(instance.IsAttachmentFeedbackLoopLayoutSupported() &&
                                      image.binding.is_target
                                  ? vk::ImageLayout::eAttachmentFeedbackLoopOptimalEXT
                                  : vk::ImageLayout::eGeneral,
                              SelectForceGeneralAccessMask(image.binding.is_target),
                              {});
            } else {
                if (b.is_storage) {
                    image.Transit(vk::ImageLayout::eGeneral,
                                  vk::AccessFlagBits2::eShaderRead |
                                      vk::AccessFlagBits2::eShaderWrite,
                                  b.range);
                } else {
                    const auto new_layout = image.info.props.is_depth
                                                ? vk::ImageLayout::eDepthStencilReadOnlyOptimal
                                                : vk::ImageLayout::eShaderReadOnlyOptimal;
                    image.Transit(new_layout, vk::AccessFlagBits2::eShaderRead, b.range);
                }
            }
            image.usage.storage |= b.is_storage;
            image.usage.texture |= !b.is_storage;

            image_infos.emplace_back(VK_NULL_HANDLE, vk_view, image.backing->state.layout);
        }
    }

    u32 image_info_idx = first_image_idx;
    u32 image_binding_idx = 0;
    for (u32 array_size : image_descriptor_array_sizes) {
        const auto& b = image_bindings[image_binding_idx];
        auto& set_write = set_writes[set_write_index++];
        set_write.dstSet = VK_NULL_HANDLE;
        set_write.dstBinding = binding.unified;
        set_write.dstArrayElement = 0;
        set_write.descriptorCount = array_size;
        set_write.descriptorType =
            b.is_storage ? vk::DescriptorType::eStorageImage : vk::DescriptorType::eSampledImage;
        set_write.pImageInfo = &image_infos[image_info_idx];

        image_info_idx += array_size;
        image_binding_idx += array_size;
        binding.unified += array_size;
    }

    const VAddr ta_bc_addr = T8_REGS().ta_bc_base.Address();
    const u64 sampler_epoch = texture_cache.GetEpoch();
    for (const auto& sampler : stage.samplers) {
        auto ssharp = sampler.GetSharp(stage);
        const auto sampled_image = stage.images[sampler.associated_image].GetSharp(stage);
        const auto sampled_format = sampled_image.GetNumberFmt();
        // Integer image formats cannot be filtered linearly in Vulkan. GCN
        // gather/load operations still consume integer texels from these images.
        if (sampled_format == AmdGpu::NumberFormat::Uint ||
            sampled_format == AmdGpu::NumberFormat::Sint) {
            ssharp.xy_mag_filter.Assign(AmdGpu::Filter::Point);
            ssharp.xy_min_filter.Assign(AmdGpu::Filter::Point);
            ssharp.mip_filter.Assign(AmdGpu::MipFilter::Point);
            ssharp.max_aniso.Assign(AmdGpu::AnisoRatio::One);
        }
        if (sampler.disable_aniso) {
            const auto& tsharp = stage.images[sampler.associated_image].GetSharp(stage);
            if (tsharp.base_level == 0 && tsharp.last_level == 0) {
                ssharp.max_aniso.Assign(AmdGpu::AnisoRatio::One);
            }
        }
        const auto ssharp_words = std::bit_cast<std::array<u64, 2>>(ssharp);
        const size_t set_idx = HashSamplerL1Key(ssharp_words, ta_bc_addr) & (SAMPLER_L1_SETS - 1);
        const auto& set = sampler_l1_cache[set_idx];
        vk::Sampler vk_sampler = VK_NULL_HANDLE;
        for (size_t w = 0; w < SAMPLER_L1_WAYS; ++w) {
            const auto& l1 = set[w];
            if (l1.epoch == sampler_epoch && l1.ssharp_words == ssharp_words &&
                l1.ta_bc_addr == ta_bc_addr) {
                vk_sampler = l1.vk_sampler;
                break;
            }
        }
        if (!vk_sampler) {
            vk_sampler = texture_cache.GetSampler(ssharp, T8_REGS().ta_bc_base);
            const u8 way = sampler_l1_next_way[set_idx];
            sampler_l1_next_way[set_idx] = (way + 1) & (SAMPLER_L1_WAYS - 1);
            sampler_l1_cache[set_idx][way] = {
                .epoch = texture_cache.GetEpoch(),
                .ssharp_words = ssharp_words,
                .ta_bc_addr = ta_bc_addr,
                .vk_sampler = vk_sampler,
            };
        }
        image_infos.emplace_back(vk_sampler, VK_NULL_HANDLE, vk::ImageLayout::eGeneral);
        auto& set_write = set_writes[set_write_index++];
        set_write.dstSet = VK_NULL_HANDLE;
        set_write.dstBinding = binding.unified++;
        set_write.dstArrayElement = 0;
        set_write.descriptorCount = 1;
        set_write.descriptorType = vk::DescriptorType::eSampler;
        set_write.pImageInfo = &image_infos.back();
    }
}

RenderState Rasterizer::BeginRendering(const GraphicsPipeline* pipeline) {
    T8_CP_PROF_SCOPE(Rasterizer_BeginRendering);
    attachment_feedback_loop = false;
    const auto& regs = T8_REGS();
    const auto& key = pipeline->GetGraphicsKey();
    const bool resolution_sample = T633::Begin();
    const u64 rt_gen = T8_RT_GEN();
    const u64 tc_epoch = texture_cache.GetEpoch();
    const u64 rp_gen = scheduler.GetRenderPassGen();
    const u32 num_cbs = std::bit_width(key.mrt_mask);
    if (!resolution_sample && rs_cache.valid && rs_cache.rt_gen == rt_gen &&
        rs_cache.tc_epoch == tc_epoch && rs_cache.rp_gen == rp_gen &&
        rs_cache.mrt_mask == key.mrt_mask && rs_cache.color_samples == key.color_samples) {
        bool can_reuse = true;
        for (u32 cb = 0; cb < num_cbs; ++cb) {
            const auto image_id = cb_descs[cb].first;
            if (image_id) {
                auto& image = texture_cache.GetImage(image_id);
                if (image.binding.is_bound || image.binding.needs_rebind) {
                    can_reuse = false;
                    break;
                }
            }
        }
        if (can_reuse && db_desc.first) {
            auto& image = texture_cache.GetImage(db_desc.first);
            if (image.binding.is_bound || image.binding.needs_rebind) {
                can_reuse = false;
            }
        }
        if (can_reuse) {
            return rs_cache.state;
        }
    }
    RenderState state;
    state.width = instance.GetMaxFramebufferWidth();
    state.height = instance.GetMaxFramebufferHeight();
    state.num_layers = std::numeric_limits<u16>::max();
    state.num_color_attachments = std::bit_width(key.mrt_mask);
    for (auto cb = 0u; cb < state.num_color_attachments; ++cb) {
        auto& [image_id, desc] = cb_descs[cb];
        if (!image_id) {
            state.color_attachments[cb] = {};
            continue;
        }
        auto* image = &texture_cache.GetImage(image_id);
        if (image->binding.needs_rebind) {
            image_id = bound_images.emplace_back(texture_cache.FindImage(desc));
            image = &texture_cache.GetImage(image_id);
        }
        texture_cache.UpdateImage(image_id);
        image->SetBackingSamples(key.color_samples[cb]);
        const auto& image_view = texture_cache.FindRenderTarget(image_id, desc);
        const auto slice = image_view.info.range.base.layer;
        const auto mip = image_view.info.range.base.level;

        if (resolution_sample) {
            auto& sample = T633::collector.pending;
            const auto& guest = regs.color_buffers[cb];
            const auto hint = T8_LAST_CB_EXTENT(cb);
            sample.attachments[cb] = {cb, guest.Pitch(), guest.Height(), hint.width, hint.height,
                desc.info.size.width, desc.info.size.height,
                image->info.size.width, image->info.size.height, mip,
                image_view.info.range.extent.layers, guest.Address()};
        }
        const auto& col_buf = regs.color_buffers[cb];
        const bool is_clear = texture_cache.IsMetaCleared(col_buf.CmaskAddress(), slice);
        texture_cache.TouchMeta(col_buf.CmaskAddress(), slice, false);

        if (image->binding.is_bound) {
            ASSERT_MSG(!image->binding.force_general,
                       "Having image both as storage and render target is unsupported");
            image->Transit(instance.IsAttachmentFeedbackLoopLayoutSupported()
                               ? vk::ImageLayout::eAttachmentFeedbackLoopOptimalEXT
                               : vk::ImageLayout::eGeneral,
                           vk::AccessFlagBits2::eColorAttachmentWrite, {});
            attachment_feedback_loop = true;
        } else {
            image->Transit(vk::ImageLayout::eColorAttachmentOptimal,
                           vk::AccessFlagBits2::eColorAttachmentWrite |
                               vk::AccessFlagBits2::eColorAttachmentRead,
                           desc.view_info.range);
        }

        state.width = std::min<u32>(state.width, std::max(image->info.size.width >> mip, 1u));
        state.height = std::min<u32>(state.height, std::max(image->info.size.height >> mip, 1u));
        state.num_layers = std::min<u32>(state.num_layers, image_view.info.range.extent.layers);

        const auto clear_value =
            is_clear ? LiverpoolToVK::ColorBufferClearValue(col_buf) : vk::ClearValue{};
        auto& attachment = state.color_attachments[cb];
        attachment.image_view = *image_view.image_view;
        attachment.image_layout = image->backing->state.layout;
        attachment.clear_value = clear_value.color.uint32;
        attachment.is_clear = is_clear;

        image->usage.render_target = 1u;
    }
    for (u32 cb = state.num_color_attachments; cb < state.color_attachments.size(); ++cb) {
        state.color_attachments[cb] = {};
    }

    if (auto image_id = db_desc.first; image_id) {
        auto& desc = db_desc.second;
        const auto htile_address = regs.depth_htile_data_base.GetAddress();
        const auto& image_view = texture_cache.FindDepthTarget(image_id, desc);
        auto& image = texture_cache.GetImage(image_id);

        if (resolution_sample) {
            const auto& guest = regs.depth_buffer;
            const auto hint = T8_LAST_DB_EXTENT();
            T633::collector.pending.attachments[8] = {0, guest.Pitch(), guest.Height(), hint.width, hint.height,
                desc.info.size.width, desc.info.size.height,
                image.info.size.width, image.info.size.height, image_view.info.range.base.level,
                image_view.info.range.extent.layers, guest.DepthAddress()};
        }
        const auto slice = image_view.info.range.base.layer;
        const bool is_depth_clear =
            (regs.depth_render_control.depth_clear_enable && regs.depth_control.depth_enable &&
             regs.depth_control.depth_write_enable) ||
            texture_cache.IsMetaCleared(htile_address, slice);
        const bool is_stencil_clear = regs.depth_render_control.stencil_clear_enable;
        texture_cache.TouchMeta(htile_address, slice, false);
        ASSERT(desc.view_info.range.extent.levels == 1 && !image.binding.needs_rebind);

        const bool has_stencil = image.info.props.has_stencil;
        // Stencil writes can be enabled while depth writes are off.
        const bool stencil_write =
            has_stencil && regs.depth_control.stencil_enable && !desc.view_info.is_storage;
        const auto new_layout = desc.view_info.is_storage
                                    ? has_stencil ? vk::ImageLayout::eDepthStencilAttachmentOptimal
                                                  : vk::ImageLayout::eDepthAttachmentOptimal
                                : stencil_write
                                    ? vk::ImageLayout::eDepthReadOnlyStencilAttachmentOptimal
                                : has_stencil ? vk::ImageLayout::eDepthStencilReadOnlyOptimal
                                              : vk::ImageLayout::eDepthReadOnlyOptimal;
        image.Transit(new_layout,
                      vk::AccessFlagBits2::eDepthStencilAttachmentWrite |
                          vk::AccessFlagBits2::eDepthStencilAttachmentRead,
                      desc.view_info.range);

        state.width = std::min<u32>(state.width, image.info.size.width);
        state.height = std::min<u32>(state.height, image.info.size.height);
        state.num_layers = std::min<u32>(state.num_layers, image_view.info.range.extent.layers);

        auto& attachment = state.depth_stencil_attachment;
        attachment.image_view = *image_view.image_view;
        attachment.image_layout = image.backing->state.layout;
        attachment.clear_value = {};

        if (regs.depth_buffer.DepthValid()) {
            attachment.clear_value[0] = is_depth_clear ? std::bit_cast<u32>(regs.depth_clear) : 0u;
            attachment.has_depth = true;
            attachment.depth_clear = is_depth_clear;
        }
        if (regs.depth_buffer.StencilValid()) {
            attachment.clear_value[1] = is_stencil_clear ? regs.stencil_clear : 0u;
            attachment.has_stencil = true;
            attachment.stencil_clear = is_stencil_clear;
        }

        image.usage.depth_target = true;
    } else {
        state.depth_stencil_attachment = {};
    }

    if (state.num_layers == std::numeric_limits<u16>::max()) {
        state.num_layers = 1;
    }

    if (resolution_sample) {
        auto& sample = T633::collector.pending;
        sample.width=state.width; sample.height=state.height; sample.layers=state.num_layers;
        sample.colors=state.num_color_attachments;
    }
    bool any_clear = state.depth_stencil_attachment.depth_clear ||
                     state.depth_stencil_attachment.stencil_clear;
    for (u32 cb = 0; cb < state.num_color_attachments; ++cb) {
        any_clear |= (state.color_attachments[cb].is_clear != 0);
    }
    if (!resolution_sample && !any_clear && !attachment_feedback_loop) {
        rs_cache.valid = true;
        rs_cache.rt_gen = rt_gen;
        rs_cache.tc_epoch = texture_cache.GetEpoch();
        rs_cache.rp_gen = rp_gen;
        rs_cache.mrt_mask = key.mrt_mask;
        rs_cache.color_samples = key.color_samples;
        for (u32 cb = 0; cb < AmdGpu::NUM_COLOR_BUFFERS; ++cb) {
            rs_cache.cb_ids[cb] =
                cb < state.num_color_attachments ? cb_descs[cb].first : VideoCore::ImageId{};
        }
        rs_cache.db_id = db_desc.first;
        rs_cache.state = state;
    } else {
        rs_cache.valid = false;
    }
    return state;
}

void Rasterizer::Resolve() {
    T8_CP_PROF_SCOPE(Rasterizer_Resolve);
    Candidate115::Preparation preparation115{scheduler};
    const auto& mrt0_hint = T8_LAST_CB_EXTENT(0);
    const auto& mrt1_hint = T8_LAST_CB_EXTENT(1);
    VideoCore::TextureCache::ImageDesc mrt0_desc{T8_REGS().color_buffers[0], mrt0_hint};
    VideoCore::TextureCache::ImageDesc mrt1_desc{T8_REGS().color_buffers[1], mrt1_hint};
    auto& mrt0_image = texture_cache.GetImage(texture_cache.FindImage(mrt0_desc, true));
    auto& mrt1_image = texture_cache.GetImage(texture_cache.FindImage(mrt1_desc, true));

    ScopeMarkerBegin(fmt::format("Resolve:MRT0={:#x}:MRT1={:#x}",
                                 T8_REGS().color_buffers[0].Address(),
                                 T8_REGS().color_buffers[1].Address()));
    mrt1_image.Resolve(mrt0_image, mrt0_desc.view_info.range, mrt1_desc.view_info.range);
    ScopeMarkerEnd();
}

void Rasterizer::DepthStencilCopy(bool is_depth, bool is_stencil) {
    T8_CP_PROF_SCOPE(Rasterizer_DepthStencilCopy);
    Candidate115::Preparation preparation115{scheduler};
    auto& regs = T8_REGS();

    auto read_desc = VideoCore::TextureCache::ImageDesc(
        regs.depth_buffer, regs.depth_view, regs.depth_control,
        regs.depth_htile_data_base.GetAddress(), T8_LAST_DB_EXTENT(), false);
    auto write_desc = VideoCore::TextureCache::ImageDesc(
        regs.depth_buffer, regs.depth_view, regs.depth_control,
        regs.depth_htile_data_base.GetAddress(), T8_LAST_DB_EXTENT(), true);

    auto& read_image = texture_cache.GetImage(texture_cache.FindImage(read_desc));
    auto& write_image = texture_cache.GetImage(texture_cache.FindImage(write_desc));

    VideoCore::SubresourceRange sub_range;
    sub_range.base.layer = T8_REGS().depth_view.slice_start;
    sub_range.extent.layers = T8_REGS().depth_view.NumSlices() - sub_range.base.layer;

    ScopeMarkerBegin(fmt::format(
        "DepthStencilCopy:DR={:#x}:SR={:#x}:DW={:#x}:SW={:#x}", regs.depth_buffer.DepthAddress(),
        regs.depth_buffer.StencilAddress(), regs.depth_buffer.DepthWriteAddress(),
        regs.depth_buffer.StencilWriteAddress()));

    read_image.Transit(vk::ImageLayout::eTransferSrcOptimal, vk::AccessFlagBits2::eTransferRead,
                       sub_range);
    write_image.Transit(vk::ImageLayout::eTransferDstOptimal, vk::AccessFlagBits2::eTransferWrite,
                        sub_range);

    auto aspect_mask = vk::ImageAspectFlags(0);
    if (is_depth) {
        aspect_mask |= vk::ImageAspectFlagBits::eDepth;
    }
    if (is_stencil) {
        aspect_mask |= vk::ImageAspectFlagBits::eStencil;
    }

    vk::ImageCopy region = {
        .srcSubresource =
            {
                .aspectMask = aspect_mask,
                .mipLevel = 0,
                .baseArrayLayer = sub_range.base.layer,
                .layerCount = sub_range.extent.layers,
            },
        .srcOffset = {0, 0, 0},
        .dstSubresource =
            {
                .aspectMask = aspect_mask,
                .mipLevel = 0,
                .baseArrayLayer = sub_range.base.layer,
                .layerCount = sub_range.extent.layers,
            },
        .dstOffset = {0, 0, 0},
        .extent = {write_image.info.size.width, write_image.info.size.height, 1},
    };
    Blackbox116::Command(scheduler.CommandBuffer()).copyImage(read_image.GetImage(), vk::ImageLayout::eTransferSrcOptimal,
                                        write_image.GetImage(),
                                        vk::ImageLayout::eTransferDstOptimal, region);
    T1285::Written(write_image.info.guest_address,write_image.info.guest_size);
    write_image.flags |= VideoCore::ImageFlagBits::GpuModified | VideoCore::ImageFlagBits::GpuContentWritten;

    ScopeMarkerEnd();
}

void Rasterizer::FillBuffer(VAddr address, u32 num_bytes, u32 value, bool is_gds) {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    buffer_cache.FillBuffer(address, num_bytes, value, is_gds);
}

void Rasterizer::CopyBuffer(VAddr dst, VAddr src, u32 num_bytes, bool dst_gds, bool src_gds) {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    buffer_cache.CopyBuffer(dst, src, num_bytes, dst_gds, src_gds);
}

u32 Rasterizer::ReadDataFromGds(u32 gds_offset) {
    T8_DRAIN_DRAW_PIPE();
    const auto* gds = buffer_cache.GetGdsBuffer();
    ASSERT_MSG(gds_offset <= gds->SizeBytes() - sizeof(u32), "GDS read out of bounds");
    const u32 aligned_offset = gds_offset & ~3u;
    const u32 copy_size = (gds_offset & 3u) ? 8u : 4u;
    // EOS is synchronous. Keep the small staging allocation alive until the
    // copy finishes, then invalidate noncoherent memory before touching it.
    VideoCore::Buffer staging{instance, scheduler, VideoCore::MemoryUsage::Download,
                              0, vk::BufferUsageFlagBits::eTransferDst, copy_size};
    scheduler.EndRendering();
    const auto cmdbuf = scheduler.CommandBuffer();
    const vk::BufferMemoryBarrier2 before{
        .srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
        .srcAccessMask = vk::AccessFlagBits2::eMemoryWrite,
        .dstStageMask = vk::PipelineStageFlagBits2::eTransfer,
        .dstAccessMask = vk::AccessFlagBits2::eTransferRead,
        .buffer = gds->Handle(), .offset = aligned_offset, .size = copy_size};
    Blackbox116::Command(cmdbuf).pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,
                                              .pBufferMemoryBarriers=&before});
    Blackbox116::Command(cmdbuf).copyBuffer(gds->Handle(), staging.Handle(),
                     vk::BufferCopy{.srcOffset=aligned_offset, .dstOffset=0, .size=copy_size});
    const vk::BufferMemoryBarrier2 after{
        .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,
        .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,
        .dstStageMask = vk::PipelineStageFlagBits2::eHost,
        .dstAccessMask = vk::AccessFlagBits2::eHostRead,
        .buffer = staging.Handle(), .offset=0, .size=copy_size};
    Blackbox116::Command(cmdbuf).pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,
                                              .pBufferMemoryBarriers=&after});
    { T8::Profile::FinishScope site{T8::Profile::FinishSite::Buffer}; scheduler.Finish(); }
    ASSERT(vmaInvalidateAllocation(instance.GetAllocator(), staging.buffer.allocation,
                                   0, VK_WHOLE_SIZE) == VK_SUCCESS);
    u32 value;
    std::memcpy(&value, staging.mapped_data.data() + (gds_offset & 3u), sizeof(value));
    return value;
}

bool Rasterizer::InvalidateMemory(VAddr addr, u64 size) {
#if defined(T8_DRAW_PIPE) && defined(T8_DRAW_PIPE_COHERENCE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        if (!IsMapped(addr, size)) {
            dirty_scanner.NotifyWrite(addr, size);
            return false;
        }
        struct InvalPipeArgs {
            Rasterizer* self;
            VAddr addr;
            u64 size;
        };
        const InvalPipeArgs args{this, addr, size};
        if (RunInOrder(
                [](void* raw) {
                    const auto* a = static_cast<const InvalPipeArgs*>(raw);
                    a->self->InvalidateMemory(a->addr, a->size);
                },
                &args, sizeof(args)) != 0) {
            return true;
        }
    }
#endif
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    dirty_scanner.NotifyWrite(addr, size);
    if (!IsMapped(addr, size)) {
        // Not GPU mapped memory, can skip invalidation logic entirely.
        return false;
    }
    buffer_cache.InvalidateMemory(addr, size);
    texture_cache.InvalidateMemory(addr, size);
    return true;
}

bool Rasterizer::ReadMemory(VAddr addr, u64 size) {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    if (!IsMapped(addr, size)) {
        // Not GPU mapped memory, can skip invalidation logic entirely.
        return false;
    }
    buffer_cache.ReadMemory(addr, size);
    return true;
}

void Rasterizer::ProcessDownloadImages() {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    texture_cache.ProcessDownloadImages();
}

bool Rasterizer::IsMapped(VAddr addr, u64 size) {
    if (size == 0) {
        // There is no memory, so not mapped.
        return false;
    }
    if (static_cast<u64>(addr) > std::numeric_limits<u64>::max() - size) {
        // Memory range wrapped the address space, cannot be mapped.
        return false;
    }
    const auto range = decltype(mapped_ranges)::interval_type::right_open(addr, addr + size);

    Common::RecursiveSharedLock lock{mapped_ranges_mutex};
    return boost::icl::contains(mapped_ranges, range);
}

void Rasterizer::MapMemory(VAddr addr, u64 size) {
    {
        std::scoped_lock lock{mapped_ranges_mutex};
        mapped_ranges += decltype(mapped_ranges)::interval_type::right_open(addr, addr + size);
    }
    page_manager.OnGpuMap(addr, size);
}

void Rasterizer::UnmapMemory(VAddr addr, u64 size) {
    T8_DRAIN_DRAW_PIPE();
    dirty_scanner.OnUnmap(addr, size);
    buffer_cache.InvalidateMemory(addr, size);
    texture_cache.UnmapMemory(addr, size);
    pipeline_cache.InvalidateGraphicsCache();
    page_manager.OnGpuUnmap(addr, size);
    {
        std::scoped_lock lock{mapped_ranges_mutex};
        mapped_ranges -= decltype(mapped_ranges)::interval_type::right_open(addr, addr + size);
    }
}

void Rasterizer::UpdateDynamicState(const GraphicsPipeline* pipeline, const bool is_indexed) const {
    UpdateViewportScissorState();
    UpdateDepthStencilState();
    UpdatePrimitiveState(is_indexed);
    UpdateRasterizationState();
    UpdateColorBlendingState(pipeline);

    auto& dynamic_state = scheduler.GetDynamicState();
    dynamic_state.Commit(instance, scheduler.CommandBuffer());
}

void Rasterizer::UpdateViewportScissorState() const {
    const auto& regs = T8_REGS();

    const auto combined_scissor_value_tl = [](s16 scr, s16 win, s16 gen, s16 win_offset) {
        return std::max({scr, s16(win + win_offset), s16(gen + win_offset)});
    };
    const auto combined_scissor_value_br = [](s16 scr, s16 win, s16 gen, s16 win_offset) {
        return std::min({scr, s16(win + win_offset), s16(gen + win_offset)});
    };
    const bool enable_offset = !regs.window_scissor.window_offset_disable;

    AmdGpu::Scissor scsr{};
    scsr.top_left_x = combined_scissor_value_tl(
        regs.screen_scissor.top_left_x, s16(regs.window_scissor.top_left_x),
        s16(regs.generic_scissor.top_left_x),
        enable_offset ? regs.window_offset.window_x_offset : 0);
    scsr.top_left_y = combined_scissor_value_tl(
        regs.screen_scissor.top_left_y, s16(regs.window_scissor.top_left_y),
        s16(regs.generic_scissor.top_left_y),
        enable_offset ? regs.window_offset.window_y_offset : 0);
    scsr.bottom_right_x = combined_scissor_value_br(
        regs.screen_scissor.bottom_right_x, regs.window_scissor.bottom_right_x,
        regs.generic_scissor.bottom_right_x,
        enable_offset ? regs.window_offset.window_x_offset : 0);
    scsr.bottom_right_y = combined_scissor_value_br(
        regs.screen_scissor.bottom_right_y, regs.window_scissor.bottom_right_y,
        regs.generic_scissor.bottom_right_y,
        enable_offset ? regs.window_offset.window_y_offset : 0);

    boost::container::static_vector<vk::Viewport, AmdGpu::NUM_VIEWPORTS> viewports;
    boost::container::static_vector<vk::Rect2D, AmdGpu::NUM_VIEWPORTS> scissors;

    if (regs.polygon_control.enable_window_offset &&
        (regs.window_offset.window_x_offset != 0 || regs.window_offset.window_y_offset != 0)) {
        LOG_ERROR(Render_Vulkan,
                  "PA_SU_SC_MODE_CNTL.VTX_WINDOW_OFFSET_ENABLE support is not yet implemented.");
    }

    const auto& vp_ctl = regs.viewport_control;
    for (u32 i = 0; i < AmdGpu::NUM_VIEWPORTS; i++) {
        const auto& vp = regs.viewports[i];
        const auto& vp_d = regs.viewport_depths[i];
        if (vp.xscale == 0) {
            continue;
        }

        const auto zoffset = vp_ctl.zoffset_enable ? vp.zoffset : 0.f;
        const auto zscale = vp_ctl.zscale_enable ? vp.zscale : 1.f;

        vk::Viewport viewport{};

        // https://gitlab.freedesktop.org/mesa/mesa/-/blob/209a0ed/src/amd/vulkan/radv_pipeline_graphics.c#L688-689
        // https://gitlab.freedesktop.org/mesa/mesa/-/blob/209a0ed/src/amd/vulkan/radv_cmd_buffer.c#L3103-3109
        // When the clip space is ranged [-1...1], the zoffset is centered.
        // By reversing the above viewport calculations, we get the following:
        if (regs.clipper_control.clip_space == AmdGpu::ClipSpace::MinusWToW) {
            viewport.minDepth = zoffset - zscale;
            viewport.maxDepth = zoffset + zscale;
        } else {
            viewport.minDepth = zoffset;
            viewport.maxDepth = zoffset + zscale;
        }

        if (!instance.IsDepthRangeUnrestrictedSupported()) {
            // Unrestricted depth range not supported by device. Restrict to valid range.
            viewport.minDepth = std::max(viewport.minDepth, 0.f);
            viewport.maxDepth = std::min(viewport.maxDepth, 1.f);
        }

        if (regs.IsClipDisabled()) {
            // In case if clipping is disabled we patch the shader to convert vertex position
            // from screen space coordinates to NDC by defining a render space as full hardware
            // window range [0..16383, 0..16383] and setting the viewport to its size.
            viewport.x = 0.f;
            viewport.y = 0.f;
            viewport.width = float(std::min<u32>(instance.GetMaxViewportWidth(), 16_KB));
            viewport.height = float(std::min<u32>(instance.GetMaxViewportHeight(), 16_KB));
        } else {
            const auto xoffset = vp_ctl.xoffset_enable ? vp.xoffset : 0.f;
            const auto xscale = vp_ctl.xscale_enable ? vp.xscale : 1.f;
            const auto yoffset = vp_ctl.yoffset_enable ? vp.yoffset : 0.f;
            const auto yscale = vp_ctl.yscale_enable ? vp.yscale : 1.f;

            viewport.x = xoffset - xscale;
            viewport.y = yoffset - yscale;
            viewport.width = xscale * 2.0f;
            viewport.height = yscale * 2.0f;
        }

        viewports.push_back(viewport);

        auto vp_scsr = scsr;
        if (regs.mode_control.vport_scissor_enable) {
            vp_scsr.top_left_x =
                std::max(vp_scsr.top_left_x, s16(regs.viewport_scissors[i].top_left_x));
            vp_scsr.top_left_y =
                std::max(vp_scsr.top_left_y, s16(regs.viewport_scissors[i].top_left_y));
            vp_scsr.bottom_right_x = std::min(AmdGpu::Scissor::Clamp(vp_scsr.bottom_right_x),
                                              regs.viewport_scissors[i].bottom_right_x);
            vp_scsr.bottom_right_y = std::min(AmdGpu::Scissor::Clamp(vp_scsr.bottom_right_y),
                                              regs.viewport_scissors[i].bottom_right_y);
        }
        scissors.push_back({
            .offset = {vp_scsr.top_left_x, vp_scsr.top_left_y},
            .extent = {vp_scsr.GetWidth(), vp_scsr.GetHeight()},
        });
    }

    if (viewports.empty()) {
        // Vulkan requires providing at least one viewport.
        constexpr vk::Viewport empty_viewport = {
            .x = -1.0f,
            .y = -1.0f,
            .width = 1.0f,
            .height = 1.0f,
            .minDepth = 0.0f,
            .maxDepth = 1.0f,
        };
        constexpr vk::Rect2D empty_scissor = {
            .offset = {0, 0},
            .extent = {1, 1},
        };
        viewports.push_back(empty_viewport);
        scissors.push_back(empty_scissor);
    }

    auto& dynamic_state = scheduler.GetDynamicState();
    for (unsigned i=0; i<viewports.size(); ++i) {
        const auto& v=viewports[i]; const auto& sc=scissors[i];
        T633::Viewport(i,v.x,v.y,v.width,v.height,sc.offset.x,sc.offset.y,sc.extent.width,sc.extent.height);
    }
    T633::Commit();
    dynamic_state.SetViewports(viewports);
    dynamic_state.SetScissors(scissors);
}

void Rasterizer::UpdateDepthStencilState() const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();

    const auto depth_test_enabled =
        regs.depth_control.depth_enable && regs.depth_buffer.DepthValid();
    dynamic_state.SetDepthTestEnabled(depth_test_enabled);
    if (depth_test_enabled) {
        dynamic_state.SetDepthWriteEnabled(regs.depth_control.depth_write_enable &&
                                           !regs.depth_render_control.depth_clear_enable);
        dynamic_state.SetDepthCompareOp(LiverpoolToVK::CompareOp(regs.depth_control.depth_func));
    }

    const auto depth_bounds_test_enabled = regs.depth_control.depth_bounds_enable;
    dynamic_state.SetDepthBoundsTestEnabled(depth_bounds_test_enabled);
    if (depth_bounds_test_enabled) {
        dynamic_state.SetDepthBounds(regs.depth_bounds_min, regs.depth_bounds_max);
    }

    const auto depth_bias_enabled = regs.polygon_control.NeedsBias();
    dynamic_state.SetDepthBiasEnabled(depth_bias_enabled);
    if (depth_bias_enabled) {
        const bool front = regs.polygon_control.enable_polygon_offset_front;
        dynamic_state.SetDepthBias(
            front ? regs.poly_offset.front_offset : regs.poly_offset.back_offset,
            regs.poly_offset.depth_bias,
            (front ? regs.poly_offset.front_scale : regs.poly_offset.back_scale) / 16.f);
    }

    const auto stencil_test_enabled =
        regs.depth_control.stencil_enable && regs.depth_buffer.StencilValid();
    dynamic_state.SetStencilTestEnabled(stencil_test_enabled);
    if (stencil_test_enabled) {
        const StencilOps front_ops{
            .fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_fail_front),
            .pass_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zpass_front),
            .depth_fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zfail_front),
            .compare_op = LiverpoolToVK::CompareOp(regs.depth_control.stencil_ref_func),
        };
        const StencilOps back_ops = regs.depth_control.backface_enable ? StencilOps{
            .fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_fail_back),
            .pass_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zpass_back),
            .depth_fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zfail_back),
            .compare_op = LiverpoolToVK::CompareOp(regs.depth_control.stencil_bf_func),
        } : front_ops;
        dynamic_state.SetStencilOps(front_ops, back_ops);

        const bool stencil_clear = regs.depth_render_control.stencil_clear_enable;
        const auto front = regs.stencil_ref_front;
        const auto back =
            regs.depth_control.backface_enable ? regs.stencil_ref_back : regs.stencil_ref_front;
        // GCN REPLACE_OP writes DB_STENCILREFMASK.STENCILOPVAL, so a face whose stencil ops
        // include ReplaceOp takes its Vulkan reference from op_val.
        const auto& sc = regs.stencil_control;
        const auto uses_op_val = [](AmdGpu::StencilFunc fail, AmdGpu::StencilFunc zpass,
                                    AmdGpu::StencilFunc zfail) {
            return fail == AmdGpu::StencilFunc::ReplaceOp ||
                   zpass == AmdGpu::StencilFunc::ReplaceOp ||
                   zfail == AmdGpu::StencilFunc::ReplaceOp;
        };
        const bool front_op =
            uses_op_val(sc.stencil_fail_front, sc.stencil_zpass_front, sc.stencil_zfail_front);
        const bool back_op =
            regs.depth_control.backface_enable
                ? uses_op_val(sc.stencil_fail_back, sc.stencil_zpass_back, sc.stencil_zfail_back)
                : front_op;
        const auto ref_conflict = [](AmdGpu::CompareFunc func, const AmdGpu::StencilRefMask& ref) {
            return func != AmdGpu::CompareFunc::Always && func != AmdGpu::CompareFunc::Never &&
                   ref.stencil_test_val != ref.stencil_op_val;
        };
        if ((front_op && ref_conflict(regs.depth_control.stencil_ref_func, front)) ||
            (back_op && regs.depth_control.backface_enable &&
             ref_conflict(regs.depth_control.stencil_bf_func, back))) {
            LOG_WARNING(Render_Vulkan, "Stencil test requires test_val while ReplaceOp requires "
                                       "op_val; the stencil test will use op_val");
        }
        dynamic_state.SetStencilReferences(front_op ? front.stencil_op_val : front.stencil_test_val,
                                           back_op ? back.stencil_op_val : back.stencil_test_val);
        dynamic_state.SetStencilWriteMasks(!stencil_clear ? front.stencil_write_mask : 0U,
                                           !stencil_clear ? back.stencil_write_mask : 0U);
        dynamic_state.SetStencilCompareMasks(front.stencil_mask, back.stencil_mask);
    }
}

void Rasterizer::UpdatePrimitiveState(const bool is_indexed) const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();

    const auto is_list_topology = [](const AmdGpu::PrimitiveType type) {
        const auto topology = LiverpoolToVK::PrimitiveType(type);
        return topology == vk::PrimitiveTopology::ePointList ||
               topology == vk::PrimitiveTopology::eLineList ||
               topology == vk::PrimitiveTopology::eTriangleList ||
               topology == vk::PrimitiveTopology::eLineListWithAdjacency ||
               topology == vk::PrimitiveTopology::eTriangleListWithAdjacency;
    };
    const auto is_patch_list_topology = [](const AmdGpu::PrimitiveType type) {
        // Quad and rect lists are emulated using tessellation.
        return type == AmdGpu::PrimitiveType::PatchPrimitive ||
               type == AmdGpu::PrimitiveType::QuadList || type == AmdGpu::PrimitiveType::RectList;
    };

    const auto prim_restart =
        (regs.enable_primitive_restart & 1) != 0 &&
        (instance.IsListRestartSupported() || !is_list_topology(regs.primitive_type)) &&
        (instance.IsPatchListRestartSupported() || !is_patch_list_topology(regs.primitive_type));
    ASSERT_MSG(!is_indexed || !prim_restart || regs.primitive_restart_index == 0xFFFF ||
                   regs.primitive_restart_index == 0xFFFFFFFF,
               "Primitive restart index other than -1 is not supported yet");

    const auto cull_mode = LiverpoolToVK::IsPrimitiveCulled(regs.primitive_type)
                               ? LiverpoolToVK::CullMode(regs.polygon_control.CullingMode())
                               : vk::CullModeFlagBits::eNone;
    const auto front_face = LiverpoolToVK::FrontFace(regs.polygon_control.front_face);

    dynamic_state.SetPrimitiveRestartEnabled(prim_restart);
    dynamic_state.SetRasterizerDiscardEnabled(regs.clipper_control.dx_rasterization_kill);
    dynamic_state.SetCullMode(cull_mode);
    dynamic_state.SetFrontFace(front_face);
}

void Rasterizer::UpdateRasterizationState() const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();
    dynamic_state.SetLineWidth(regs.line_control.Width());
}

void Rasterizer::UpdateColorBlendingState(const GraphicsPipeline* pipeline) const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();
    dynamic_state.SetBlendConstants(regs.blend_constants);
    dynamic_state.SetColorWriteMasks(pipeline->GetGraphicsKey().write_masks);
    dynamic_state.SetAttachmentFeedbackLoopEnabled(attachment_feedback_loop);
}

void Rasterizer::ScopeMarkerBegin(const std::string_view& str, bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.beginDebugUtilsLabelEXT(vk::DebugUtilsLabelEXT{
        .pLabelName = str.data(),
    });
}

void Rasterizer::ScopeMarkerEnd(bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.endDebugUtilsLabelEXT();
}

void Rasterizer::ScopedMarkerInsert(const std::string_view& str, bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.insertDebugUtilsLabelEXT(vk::DebugUtilsLabelEXT{
        .pLabelName = str.data(),
    });
}

void Rasterizer::ScopedMarkerInsertColor(const std::string_view& str, const u32 color,
                                         bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.insertDebugUtilsLabelEXT(vk::DebugUtilsLabelEXT{
        .pLabelName = str.data(),
        .color = std::array<f32, 4>(
            {(f32)((color >> 16) & 0xff) / 255.0f, (f32)((color >> 8) & 0xff) / 255.0f,
             (f32)(color & 0xff) / 255.0f, (f32)((color >> 24) & 0xff) / 255.0f})});
}

} // namespace Vulkan

#else
// SPDX-FileCopyrightText: Copyright 2024-2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include "common/debug.h"
#include "core/debug_state.h"
#include "core/emulator_settings.h"
#include "core/memory.h"
#include "shader_recompiler/runtime_info.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/liverpool_to_vk.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include <vk_mem_alloc.h>
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_hle.h"
#include "video_core/texture_cache/image_view.h"
#include "video_core/texture_cache/texture_cache.h"

#ifdef MemoryBarrier
#undef MemoryBarrier
#endif

#include "barrier115.h"
#include "capture116.h"
namespace Vulkan {

bool DetectUniformStencilFill(const Shader::Info& info, const AmdGpu::ComputeProgram& cs_program,
                              VAddr& out_addr, u64& out_size, u8& out_byte);

static Shader::PushData MakeUserData(const AmdGpu::Regs& regs) {
    // TODO(roamic): Add support for multiple viewports and geometry shaders when ViewportIndex
    // is encountered and implemented in the recompiler.
    Shader::PushData push_data{};
    push_data.xoffset = regs.viewport_control.xoffset_enable ? regs.viewports[0].xoffset : 0.f;
    push_data.xscale = regs.viewport_control.xscale_enable ? regs.viewports[0].xscale : 1.f;
    push_data.yoffset = regs.viewport_control.yoffset_enable ? regs.viewports[0].yoffset : 0.f;
    push_data.yscale = regs.viewport_control.yscale_enable ? regs.viewports[0].yscale : 1.f;
    return push_data;
}

Rasterizer::Rasterizer(const Instance& instance_, Scheduler& scheduler_,
                       AmdGpu::Liverpool* liverpool_)
    : instance{instance_}, scheduler{scheduler_}, page_manager{this},
      buffer_cache{instance, scheduler, liverpool_, texture_cache, page_manager},
      texture_cache{instance, scheduler, liverpool_, buffer_cache, page_manager},
      liverpool{liverpool_}, memory{Core::Memory::Instance()},
      pipeline_cache{instance, scheduler, liverpool},
      submit_draw_interval{SubmitDrawConfig::Load(Common::ElfInfo::Instance().GameSerial())} {
    dirty_scanner.Bind(
        this,
        [](Rasterizer* r, VAddr a, u64 n) { return r->InvalidateMemory(a, n); },
        [](Rasterizer* r, VAddr a, u64 n) {
            return r->GetBufferCache().IsRegionGpuModified(a, n) ||
                   r->GetTextureCache().HasGpuModifiedImageInRegion(a, n);
        },
        liverpool_,
        [](const void* ctx) {
#ifdef T8_DRAW_PIPE
            if (DrawPipe::OnStageB()) {
                return true;
            }
#endif
            return static_cast<const AmdGpu::Liverpool*>(ctx)->IsOnGpuThread();
        },
        [](Rasterizer* r, VAddr a, u64 n) {
            return r->GetTextureCache().HasGpuModifiedImageInRegion(a, n);
        });
    buffer_cache.SetDirtyScanner(&dirty_scanner);
    texture_cache.SetDirtyScanner(&dirty_scanner);
    if (!EmulatorSettings.IsNullGPU()) {
        liverpool->BindRasterizer(this);
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
        s_occlusion = std::make_unique<OcclusionCounter>(instance, scheduler, 8u);
        scheduler.SetEndRenderingCallback([] {
            if (s_occlusion) {
                s_occlusion->OnEndRendering();
            }
        });
        scheduler.SetSubmitCallback([](u64 tick) {
            if (s_occlusion) {
                s_occlusion->OnSubmit(tick);
            }
        });
#endif
#ifdef T8_DRAW_PIPE
        pipe_regs = liverpool->regs;
        pipe_rt_gen = liverpool->GetRenderTargetGen();
        pipe_last_cb_extent = liverpool->last_cb_extent;
        pipe_last_db_extent = liverpool->last_db_extent;
        liverpool->PipeDirty().Clear();
        draw_pipe = std::make_unique<DrawPipe>(&Rasterizer::RunDrawPacket, this);
#endif
    }
    memory->SetRasterizer(this);
}

Rasterizer::~Rasterizer() {
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    s_occlusion.reset();
#endif
#ifdef T8_DRAW_PIPE
    draw_pipe.reset();
#endif
}

void Rasterizer::CpSync() {
#if defined(T8_DRAW_PIPE) && defined(T8_DRAW_PIPE_COHERENCE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        struct CpSyncArgs {
            Rasterizer* self;
        };
        const CpSyncArgs args{this};
        if (RunInOrder(
                [](void* raw) {
                    static_cast<const CpSyncArgs*>(raw)->self->CpSync();
                },
                &args, sizeof(args)) != 0) {
            return;
        }
    }
#endif
    scheduler.EndRendering();
    auto cmdbuf = scheduler.CommandBuffer();

    const vk::MemoryBarrier ib_barrier{
        .srcAccessMask = vk::AccessFlagBits::eShaderWrite,
        .dstAccessMask = vk::AccessFlagBits::eIndirectCommandRead,
    };
    cmdbuf.pipelineBarrier(vk::PipelineStageFlagBits::eComputeShader,
                           vk::PipelineStageFlagBits::eDrawIndirect,
                           vk::DependencyFlagBits::eByRegion, ib_barrier, {}, {});
}

bool Rasterizer::FilterDraw() {
    T8_CP_PROF_SCOPE(Rasterizer_FilterDraw);
    const auto& regs = T8_REGS();
    if (regs.color_control.mode == AmdGpu::ColorControl::OperationMode::EliminateFastClear) {
        // Clears the render target if FCE is launched before any draws
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        EliminateFastClear();
        return false;
    }
    if (regs.color_control.mode == AmdGpu::ColorControl::OperationMode::FmaskDecompress) {
        // TODO: check for a valid MRT1 to promote the draw to the resolve pass.
        LOG_TRACE(Render_Vulkan, "FMask decompression pass skipped");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        ScopedMarkerInsert("FmaskDecompress");
        return false;
    }
    if (regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Resolve) {
        LOG_TRACE(Render_Vulkan, "Resolve pass");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        Resolve();
        return false;
    }
    if (regs.primitive_type == AmdGpu::PrimitiveType::None) {
        LOG_TRACE(Render_Vulkan, "Primitive type 'None' skipped");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        ScopedMarkerInsert("PrimitiveTypeNone");
        return false;
    }

    const bool cb_disabled =
        regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Disable;
    const auto depth_copy =
        regs.depth_render_override.force_z_dirty && regs.depth_render_override.force_z_valid &&
        regs.depth_buffer.DepthValid() && regs.depth_buffer.DepthWriteValid() &&
        regs.depth_buffer.DepthAddress() != regs.depth_buffer.DepthWriteAddress();
    const auto stencil_copy =
        regs.depth_render_override.force_stencil_dirty &&
        regs.depth_render_override.force_stencil_valid && regs.depth_buffer.StencilValid() &&
        regs.depth_buffer.StencilWriteValid() &&
        regs.depth_buffer.StencilAddress() != regs.depth_buffer.StencilWriteAddress();
    if (cb_disabled && (depth_copy || stencil_copy)) {
        // Games may disable color buffer and enable force depth/stencil dirty and valid to
        // do a copy from one depth-stencil surface to another, without a pixel shader.
        // We need to detect this case and perform the copy, otherwise it will have no effect.
        LOG_TRACE(Render_Vulkan, "Performing depth-stencil override copy");
        T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
        DepthStencilCopy(depth_copy, stencil_copy);
        return false;
    }

    return true;
}

void Rasterizer::PrepareRenderState(const GraphicsPipeline* pipeline) {
    T8_CP_PROF_SCOPE(Rasterizer_PrepareRenderState);
    // Prefetch render targets to handle overlaps with bound textures (e.g. mipgen)
    const auto& key = pipeline->GetGraphicsKey();
    const u64 rt_gen = T8_RT_GEN();
    const u64 tc_epoch = texture_cache.GetEpoch();
    const u64 rp_gen = scheduler.GetRenderPassGen();
    const u32 num_cbs = std::bit_width(key.mrt_mask);
    if (rs_cache.valid && rs_cache.rt_gen == rt_gen && rs_cache.tc_epoch == tc_epoch &&
        rs_cache.rp_gen == rp_gen && rs_cache.mrt_mask == key.mrt_mask &&
        rs_cache.color_samples == key.color_samples) {
        bool rebind = false;
        for (u32 cb = 0; cb < num_cbs; ++cb) {
            const auto image_id = rs_cache.cb_ids[cb];
            cb_descs[cb].first = image_id;
            if (image_id) {
                auto& image = texture_cache.GetImage(image_id);
                if (image.binding.needs_rebind) {
                    rebind = true;
                    break;
                }
                bound_images.emplace_back(image_id);
                image.binding.is_target = 1u;
                T1285::Written(image.info.guest_address,image.info.guest_size);
            }
        }
        if (!rebind) {
            db_desc.first = rs_cache.db_id;
            if (rs_cache.db_id) {
                auto& image = texture_cache.GetImage(rs_cache.db_id);
                if (image.binding.needs_rebind) {
                    rebind = true;
                } else {
                    bound_images.emplace_back(rs_cache.db_id);
                    image.binding.is_target = 1u;
                    T1285::Written(image.info.guest_address,image.info.guest_size);
                }
            }
        }
        if (!rebind) {
            return;
        }
        InvalidateRenderStateCache();
        ResetBindings();
    }

    const auto& regs = T8_REGS();
    if (regs.color_control.degamma_enable) {
        LOG_WARNING(Render_Vulkan, "Color buffers require gamma correction");
    }

    const bool skip_cb_binding =
        regs.color_control.mode == AmdGpu::ColorControl::OperationMode::Disable;
    for (s32 cb = 0; cb < std::bit_width(key.mrt_mask); ++cb) {
        auto& [image_id, desc] = cb_descs[cb];
        const auto& col_buf = regs.color_buffers[cb];
        const u32 target_mask = regs.color_target_mask.GetMask(cb);
        if (skip_cb_binding || !col_buf || !target_mask || (key.mrt_mask & (1 << cb)) == 0) {
            image_id = {};
            continue;
        }
        const auto& hint = T8_LAST_CB_EXTENT(cb);
        std::construct_at(&desc, col_buf, hint);
        image_id = bound_images.emplace_back(texture_cache.FindImage(desc));
        auto& image = texture_cache.GetImage(image_id);
        image.binding.is_target = 1u;
        T1285::Written(image.info.guest_address,image.info.guest_size);
    }

    if ((regs.depth_control.depth_enable && regs.depth_buffer.DepthValid()) ||
        (regs.depth_control.stencil_enable && regs.depth_buffer.StencilValid())) {
        const auto htile_address = regs.depth_htile_data_base.GetAddress();
        const auto& hint = T8_LAST_DB_EXTENT();
        auto& [image_id, desc] = db_desc;
        std::construct_at(&desc, regs.depth_buffer, regs.depth_view, regs.depth_control,
                          htile_address, hint);
        image_id = bound_images.emplace_back(texture_cache.FindImage(desc));
        auto& image = texture_cache.GetImage(image_id);
        image.binding.is_target = 1u;
        T1285::Written(image.info.guest_address,image.info.guest_size);
    } else {
        db_desc.first = {};
    }
}

static std::pair<u32, u32> GetDrawOffsets(
    const AmdGpu::Regs& regs, const Shader::Info& info,
    const std::optional<Shader::Gcn::FetchShaderData>& fetch_shader) {
    u32 vertex_offset = regs.index_offset;
    u32 instance_offset = 0;
    if (fetch_shader) {
        if (vertex_offset == 0 && fetch_shader->vertex_offset_sgpr != -1) {
            vertex_offset = info.UserData()[fetch_shader->vertex_offset_sgpr];
        }
        if (fetch_shader->instance_offset_sgpr != -1) {
            instance_offset = info.UserData()[fetch_shader->instance_offset_sgpr];
        }
    }
    return {vertex_offset, instance_offset};
}

void Rasterizer::EliminateFastClear() {
    T8_CP_PROF_SCOPE(Rasterizer_EliminateFastClear);
    Candidate115::Preparation preparation115{scheduler};
    InvalidateRenderStateCache();
    const auto& col_buf = T8_REGS().color_buffers[0];
    if (!col_buf || !col_buf.info.fast_clear) {
        return;
    }
    VideoCore::TextureCache::ImageDesc desc(col_buf, T8_LAST_CB_EXTENT(0));
    const auto image_id = texture_cache.FindImage(desc);
    const auto& image_view = texture_cache.FindRenderTarget(image_id, desc);
    if (!texture_cache.IsMetaCleared(col_buf.CmaskAddress(), col_buf.view.slice_start)) {
        return;
    }
    for (u32 slice = col_buf.view.slice_start; slice <= col_buf.view.slice_max; ++slice) {
        texture_cache.TouchMeta(col_buf.CmaskAddress(), slice, false);
    }
    auto& image = texture_cache.GetImage(image_id);
    const auto clear_value = LiverpoolToVK::ColorBufferClearValue(col_buf);

    ScopeMarkerBegin(fmt::format("EliminateFastClear:MRT={:#x}:M={:#x}", col_buf.Address(),
                                 col_buf.CmaskAddress()));
    image.Clear(clear_value, desc.view_info.range);
    ScopeMarkerEnd();
}

#ifdef T8_DRAW_PIPE
void Rasterizer::RecordDraw(bool is_indexed, u32 index_offset, const GraphicsPipeline* pipeline) {
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    const auto& regs = T8_REGS();
    PrepareRenderState(pipeline);
    if (!BindResources(pipeline)) {
        return;
    }
    const auto state = BeginRendering(pipeline);

    buffer_cache.BindVertexBuffers(*pipeline, buffer_barriers);
    if (is_indexed) {
        buffer_cache.BindIndexBuffer(index_offset, buffer_barriers);
    }

    pipeline->BindResources(set_writes, buffer_barriers, push_data);
    UpdateDynamicState(pipeline, is_indexed);
    scheduler.BeginRendering(state);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(scheduler);
#endif
    if (rs_cache.valid) {
        rs_cache.rp_gen = scheduler.GetRenderPassGen();
    }

    const auto& vs_info = pipeline->GetStage(Shader::LogicalStage::Vertex);
    const auto& fetch_shader = pipeline->GetFetchShader();
    const auto [vertex_offset, instance_offset] = GetDrawOffsets(regs, vs_info, fetch_shader);

    const auto cmdbuf = scheduler.CommandBuffer();
    scheduler.BindGraphicsPipeline(pipeline->Handle());
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->BeforeDraw(liverpool->regs.reg_array[DbCountControl]);
    }
#endif

    if (is_indexed) {
        cmdbuf.drawIndexed(regs.num_indices, regs.num_instances.NumInstances(), 0,
                           s32(vertex_offset), instance_offset);
        preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    } else {
        cmdbuf.draw(regs.num_indices, regs.num_instances.NumInstances(), vertex_offset,
                    instance_offset);
        preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    }
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
    r0p_count(1,1); DebugState.IncDrawCall();
    T8::CpProf::RecordDraw();

    ResetBindings();
}
#endif

void Rasterizer::Draw(bool is_indexed, u32 index_offset) {
    T8_CP_PROF_SCOPE(Rasterizer_Draw);
    g_t8_draws.fetch_add(1, std::memory_order_relaxed);
#ifdef T8_DRAW_PIPE
    if (draw_pipe) {
        if (!FilterDraw()) {
            return;
        }
        const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();
        if (!pipeline) {
            return;
        }
        if (PostDraw(is_indexed, index_offset, pipeline)) {
            return;
        }
        DrainDrawPipe(DrawPipe::ReasonDraw);
        RecordDraw(is_indexed, index_offset, pipeline);
        return;
    }
#endif
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    if (!FilterDraw()) {
        return;
    }

    const auto& regs = T8_REGS();
    const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();
    if (!pipeline) {
        return;
    }

    PrepareRenderState(pipeline);
    if (!BindResources(pipeline)) {
        return;
    }
    const auto state = BeginRendering(pipeline);

    buffer_cache.BindVertexBuffers(*pipeline, buffer_barriers);
    if (is_indexed) {
        buffer_cache.BindIndexBuffer(index_offset, buffer_barriers);
    }

    pipeline->BindResources(set_writes, buffer_barriers, push_data);
    UpdateDynamicState(pipeline, is_indexed);
    scheduler.BeginRendering(state);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(scheduler);
#endif
    if (rs_cache.valid) {
        rs_cache.rp_gen = scheduler.GetRenderPassGen();
    }

    const auto& vs_info = pipeline->GetStage(Shader::LogicalStage::Vertex);
    const auto& fetch_shader = pipeline->GetFetchShader();
    const auto [vertex_offset, instance_offset] = GetDrawOffsets(regs, vs_info, fetch_shader);

    const auto cmdbuf = scheduler.CommandBuffer();
    scheduler.BindGraphicsPipeline(pipeline->Handle());
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->BeforeDraw(liverpool->regs.reg_array[DbCountControl]);
    }
#endif

    if (is_indexed) {
        cmdbuf.drawIndexed(regs.num_indices, regs.num_instances.NumInstances(), 0,
                           s32(vertex_offset), instance_offset);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    } else {
        cmdbuf.draw(regs.num_indices, regs.num_instances.NumInstances(), vertex_offset,
                    instance_offset);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    }
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
    r0p_count(1,1); DebugState.IncDrawCall();
    T8::CpProf::RecordDraw();

    ResetBindings();
}

void Rasterizer::DrawIndirect(bool is_indexed, VAddr arg_address, u32 offset, u32 stride,
                              u32 max_count, VAddr count_address) {
    T8_CP_PROF_SCOPE(Rasterizer_DrawIndirect);
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonDraw);
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    if (!FilterDraw()) {
        return;
    }

    const GraphicsPipeline* pipeline = pipeline_cache.GetGraphicsPipeline();
    if (!pipeline) {
        return;
    }

    PrepareRenderState(pipeline);
    if (!BindResources(pipeline)) {
        return;
    }
    const auto state = BeginRendering(pipeline);

    buffer_cache.BindVertexBuffers(*pipeline, buffer_barriers);
    if (is_indexed) {
        buffer_cache.BindIndexBuffer(0, buffer_barriers);
    }

    const auto& [buffer, base] =
        buffer_cache.ObtainBuffer(arg_address + offset, stride * max_count, false);

    VideoCore::Buffer* count_buffer{};
    u32 count_base{};
    if (count_address != 0) {
        std::tie(count_buffer, count_base) = buffer_cache.ObtainBuffer(count_address, 4, false);
    }

    if (auto barrier = buffer->GetBarrier(vk::AccessFlagBits2::eIndirectCommandRead,
                                          vk::PipelineStageFlagBits2::eDrawIndirect)) {
        buffer_barriers.emplace_back(*barrier);
    }
    if (count_buffer) {
        if (auto barrier = count_buffer->GetBarrier(vk::AccessFlagBits2::eIndirectCommandRead,
                                                    vk::PipelineStageFlagBits2::eDrawIndirect)) {
            buffer_barriers.emplace_back(*barrier);
        }
    }

    pipeline->BindResources(set_writes, buffer_barriers, push_data);
    UpdateDynamicState(pipeline, is_indexed);
    scheduler.BeginRendering(state);
#ifdef T8_OCCLUSION_QUERY
    T8::OcclusionQuery::OnBeginRendering(scheduler);
#endif
    if (rs_cache.valid) {
        rs_cache.rp_gen = scheduler.GetRenderPassGen();
    }

    // We can safely ignore both SGPR UD indices and results of fetch shader parsing, as vertex and
    // instance offsets will be automatically applied by Vulkan from indirect args buffer.

    const auto cmdbuf = scheduler.CommandBuffer();
    scheduler.BindGraphicsPipeline(pipeline->Handle());
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->BeforeDraw(liverpool->regs.reg_array[DbCountControl]);
    }
#endif

    if (is_indexed) {
        ASSERT(sizeof(VkDrawIndexedIndirectCommand) == stride);

        if (count_address != 0) {
            cmdbuf.drawIndexedIndirectCount(buffer->Handle(), base, count_buffer->Handle(),
                                            count_base, max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        } else {
            cmdbuf.drawIndexedIndirect(buffer->Handle(), base, max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        }
        if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
        r0p_count(1,1); DebugState.IncDrawCall();
    } else {
        ASSERT(sizeof(VkDrawIndirectCommand) == stride);

        if (count_address != 0) {
            cmdbuf.drawIndirectCount(buffer->Handle(), base, count_buffer->Handle(), count_base,
                                     max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        } else {
            cmdbuf.drawIndirect(buffer->Handle(), base, max_count, stride);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
        }
        if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(0);
        r0p_count(1,1); DebugState.IncDrawCall();
        T8::CpProf::RecordDraw();
    }

    ResetBindings();
}

void Rasterizer::DispatchDirect() {
    T8_CP_PROF_SCOPE(Rasterizer_DispatchDirect);
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonCompute);
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    const auto& cs_program = liverpool->GetCsRegs();
    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();
    if (!pipeline) {
        return;
    }

    const auto& cs = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (ExecuteShaderHLE(cs, T8_REGS(), cs_program, *this)) {
        return;
    }

    if (!BindResources(pipeline)) {
        return;
    }

    scheduler.EndRendering();
    pipeline->BindResources(set_writes, buffer_barriers, push_data);

    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());
    Blackbox116::Capture(scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick(),pipeline->Handle(),pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,set_writes,push_data,false,cs_program.dim_x,cs_program.dim_y,cs_program.dim_z,vk::Buffer{},0,0,std::ranges::any_of(pipeline->GetStage(Shader::LogicalStage::Compute).buffers,[](const auto& d){return d.buffer_type==Shader::BufferType::BdaPagetable;}));
    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);
    {
        VAddr fill_addr = 0;
        u64 fill_size = 0;
        u8 fill_byte = 0;
        if (DetectUniformStencilFill(cs, cs_program, fill_addr, fill_size, fill_byte)) {
            const u64 clamped_size = memory->ClampRangeSize(fill_addr, fill_size);
            if (clamped_size > 0) {
                texture_cache.MarkUniformStencilFill(fill_addr, clamped_size, fill_byte);
            }
        }
    }
    Candidate115::AfterDispatch(cmdbuf);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(1);
    DebugState.IncDispatch();
    T8::CpProf::RecordDispatch();

    ResetBindings();
}

void Rasterizer::DispatchIndirect(VAddr address, u32 offset, u32 size) {
    T8_CP_PROF_SCOPE(Rasterizer_DispatchIndirect);
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonCompute);
    FlushPeriodically();
    Candidate115::Preparation preparation115{scheduler};
    T1285::Preparation snapshot_preparation;
    RENDERER_TRACE;

    scheduler.PopPendingOperationsCached();

    const auto& cs_program = liverpool->GetCsRegs();
    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();
    if (!pipeline) {
        return;
    }

    if (!BindResources(pipeline)) {
        return;
    }

    const auto [buffer, base] = buffer_cache.ObtainBuffer(address + offset, size, false);

    if (auto barrier = buffer->GetBarrier(vk::AccessFlagBits2::eIndirectCommandRead,
                                          vk::PipelineStageFlagBits2::eDrawIndirect)) {
        buffer_barriers.emplace_back(*barrier);
    }

    scheduler.EndRendering();
    pipeline->BindResources(set_writes, buffer_barriers, push_data);

    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());
    Blackbox116::Capture(scheduler.CurrentTick(),scheduler.GetMasterSemaphore()->KnownGpuTick(),pipeline->Handle(),pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,set_writes,push_data,true,0,0,0,buffer->Handle(),base,size,std::ranges::any_of(pipeline->GetStage(Shader::LogicalStage::Compute).buffers,[](const auto& d){return d.buffer_type==Shader::BufferType::BdaPagetable;}));
    cmdbuf.dispatchIndirect(buffer->Handle(), base);
    Candidate115::AfterDispatch(cmdbuf);
    preparation115.Consumed(scheduler.CurrentTick());
        snapshot_preparation.Consumed(scheduler.CurrentTick());
    if constexpr (ME1_RENDERER_OBJECT_DIAGNOSTICS) t537_work(1);
    DebugState.IncDispatch();
    T8::CpProf::RecordDispatch();

    ResetBindings();
}

void Rasterizer::FlushPeriodically() {
    if (submit_draw_interval == 0) {
        return;
    }
    if (const u64 tick = scheduler.CurrentTick(); tick != last_submit_tick) {
        last_submit_tick = tick;
        draws_since_submit = 0;
    }
    if (++draws_since_submit >= submit_draw_interval) {
        Flush();
    }
}

u64 Rasterizer::Flush() {
    T8_CP_PROF_SCOPE(Rasterizer_Flush);
    T8_DRAIN_DRAW_PIPE();
    const u64 current_tick = scheduler.CurrentTick();
    SubmitInfo info{};
    scheduler.Flush(info);
    return current_tick;
}

void Rasterizer::Finish() {
    T8_DRAIN_DRAW_PIPE();
    scheduler.Finish();
}

void Rasterizer::OnSubmit() {
    T8_CP_PROF_SCOPE(Rasterizer_OnSubmit);
#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
    if (s_occlusion) {
        s_occlusion->OnFrameBoundary();
    }
#endif
    T8_DRAIN_DRAW_PIPE(DrawPipe::ReasonSubmissionEnd);
    const auto& journal_counts115=T1285::counts;
    Journal115::Publish({uint64_t(Candidate115::a),uint64_t(Candidate115::b),uint64_t(T1285::enabled),
        Candidate115::preparations.load(),Candidate115::kept_retirements.load(),Candidate115::rotations.load(),
        Candidate115::barriers.load(),Candidate115::invalid_destinations.load(),journal_counts115.considered,
        journal_counts115.copied,journal_counts115.bytes,journal_counts115.excluded,journal_counts115.dirty,
        journal_counts115.image,journal_counts115.pressure,uint64_t(T1285::uncertain)});
    static uint64_t coverage_submits115{};
    if((++coverage_submits115 % 1024)==0) Candidate115::Evidence(
        "115 coverage submits=%llu A=%u B=%u preparations=%llu kept_retirements=%llu arena_rotations=%llu barriers=%llu invalid_destinations=%llu\n",
        (unsigned long long)coverage_submits115,Candidate115::a,Candidate115::b,
        (unsigned long long)Candidate115::preparations.load(),(unsigned long long)Candidate115::kept_retirements.load(),
        (unsigned long long)Candidate115::rotations.load(),(unsigned long long)Candidate115::barriers.load(),
        (unsigned long long)Candidate115::invalid_destinations.load());
    if(T1285::enabled && (++T1285::counts.submits % 1024)==0) {
        const auto& c=T1285::counts;
        LOG_INFO(Render_Vulkan,"T1285 aggregate submits={} considered={} copied={} bytes={} excluded={} dirty={} image={} pressure={} high_offset={} max_copy={} history_bytes={} uncertain={} pool_bytes=4194304 extra_pool_bytes=4194304",
            c.submits,c.considered,c.copied,c.bytes,c.excluded,c.dirty,c.image,c.pressure,
            c.high_offset,c.max_copy,T1285::writes.capacity()*sizeof(T1285::Range),T1285::uncertain);
    }
    if (fault_process_pending) {
        fault_process_pending = false;
        buffer_cache.ProcessFaultBuffer();
    }
    texture_cache.ProcessDownloadImages();
    texture_cache.RunGarbageCollector();
    buffer_cache.RunGarbageCollector();
}

#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
#if defined(T8_DRAW_PIPE)
static u64 OcclRunInOrder(DrawPipe* draw_pipe, void (*fn)(void*), const void* arg, u32 arg_bytes) {
    if (!draw_pipe || DrawPipe::OnStageB()) {
        if (fn) {
            fn(const_cast<void*>(arg));
        }
        return 0;
    }
    ASSERT(arg_bytes == 0 || arg != nullptr);
    constexpr size_t base_off = sizeof(DrawPacketHeader) + sizeof(DrawCallbackHeader);
    constexpr size_t align = 16;
    const size_t max_payload = base_off + (align - 1) + size_t{arg_bytes};
    ASSERT(max_payload <= (4u << 20) - 64u);

    const u64 pkt = draw_pipe->NextPacket();
    u8* base = draw_pipe->Begin(static_cast<u32>(max_payload));
    auto* hdr = reinterpret_cast<DrawPacketHeader*>(base);
    *hdr = {};
    hdr->kind = 1;

    const uintptr_t raw_addr = reinterpret_cast<uintptr_t>(base + base_off);
    const size_t arg_pad = (align - (raw_addr & (align - 1))) & (align - 1);
    const size_t arg_off = base_off + arg_pad;
    const u32 payload_bytes = static_cast<u32>(arg_off + arg_bytes);

    auto* cb = reinterpret_cast<DrawCallbackHeader*>(base + sizeof(DrawPacketHeader));
    cb->fn = fn;
    cb->arg_bytes = arg_bytes;
    cb->arg_offset = static_cast<u32>(arg_off);

    if (arg_bytes > 0) {
        std::memcpy(base + arg_off, arg, arg_bytes);
    }

    draw_pipe->Commit(payload_bytes);
    return pkt;
}
#endif

bool Rasterizer::OcclusionDump(VAddr address, u32 num_dbs, u32 stride) {
#if defined(T8_DRAW_PIPE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        struct OcclusionDumpArgs {
            Rasterizer* self;
            VAddr address;
            u32 num_dbs;
            u32 stride;
        };
        const OcclusionDumpArgs args{this, address, num_dbs, stride};
        if (OcclRunInOrder(
                draw_pipe.get(),
                [](void* raw) {
                    const auto* a = static_cast<const OcclusionDumpArgs*>(raw);
                    a->self->OcclusionDump(a->address, a->num_dbs, a->stride);
                },
                &args, sizeof(args)) != 0) {
            return true;
        }
    }
#endif
    return s_occlusion ? s_occlusion->Dump(address, num_dbs, stride) : false;
}

void Rasterizer::OnFence() {
#if defined(T8_DRAW_PIPE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        struct OnFenceArgs {
            Rasterizer* self;
        };
        const OnFenceArgs args{this};
        if (OcclRunInOrder(
                draw_pipe.get(),
                [](void* raw) {
                    static_cast<const OnFenceArgs*>(raw)->self->OnFence();
                },
                &args, sizeof(args)) != 0) {
            return;
        }
    }
#endif
    if (s_occlusion) {
        s_occlusion->OnFence();
    }
}

OcclusionCounter::Stats Rasterizer::TakeOcclusionStats() {
    return s_occlusion ? s_occlusion->TakeStats() : OcclusionCounter::Stats{};
}
#endif

bool Rasterizer::BindResources(const Pipeline* pipeline) {
    T8_CP_PROF_SCOPE(Rasterizer_BindResources);
    T1285::consumer=false;
    if (IsComputeImageCopy(pipeline) || IsComputeMetaClear(pipeline) ||
        IsComputeImageClear(pipeline)) {
        return false;
    }

    // Recompute before every draw/dispatch across ALL stages. With any writable
    // binding we conservatively exclude the whole consumer, including disjoint ones.
    T1285::consumer=false;
    if (T1285::enabled) {
        bool safe=true;
        for (const auto* info : pipeline->GetStages()) {
            if (!info) continue;
            if (info->uses_dma) T1285::uncertain=true; // unbounded writes, sticky
            if (info->uses_dma || !info->images.empty()) safe=false;
            for (const auto& desc : info->buffers)
                if (desc.IsSpecial() || desc.is_written || desc.is_formatted) safe=false;
        }
        T1285::consumer=safe && !T1285::uncertain;
        if (!T1285::consumer) ++T1285::counts.excluded;
    }
    const bool snapshot_consumer=T1285::consumer;
    T1285::consumer=false;
    set_write_index = 0;
    set_writes.clear();
    buffer_barriers.clear();
    buffer_infos.clear();
    image_infos.clear();

    bool uses_dma = false;

    // Texture uploads can merge cached buffers. Resolve every stage's textures
    // before taking the buffer handles that the draw/dispatch will consume.
    Shader::Backend::Bindings binding{};
    boost::container::static_vector<std::pair<const Shader::Info*, Shader::Backend::Bindings>, 6>
        buffer_stages;
    push_data = MakeUserData(T8_REGS());
    for (const auto* stage : pipeline->GetStages()) {
        if (!stage) {
            continue;
        }
        set_writes.resize(set_writes.size() + stage->buffers.size() + stage->images.size() +
                          stage->samplers.size());
        stage->PushUd(binding, push_data);
        buffer_stages.emplace_back(stage, binding);
        binding.unified += stage->buffers.size();
        binding.buffer += stage->buffers.size();
        BindTextures(*stage, binding);
        uses_dma |= stage->uses_dma;
    }
    for (auto& [stage, buffer_binding] : buffer_stages) {
        T1285::consumer=snapshot_consumer;
        BindBuffers(*stage, buffer_binding, push_data);
        T1285::consumer=false;
    }

    if (uses_dma) {
        // We only use fault buffer for DMA right now.
        Common::RecursiveSharedLock lock{mapped_ranges_mutex};
        for (auto& range : mapped_ranges) {
            buffer_cache.SynchronizeBuffersInRange(range.lower(), range.upper() - range.lower());
        }
        fault_process_pending = true;
    }

    return true;
}

bool Rasterizer::IsComputeMetaClear(const Pipeline* pipeline) {
    if (!pipeline->IsCompute()) {
        return false;
    }

    // Most of the time when a metadata is updated with a shader it gets cleared. It means
    // we can skip the whole dispatch and update the tracked state instead. Also, it is not
    // intended to be consumed and in such rare cases (e.g. HTile introspection, CRAA) we
    // will need its full emulation anyways.
    const auto& info = pipeline->GetStage(Shader::LogicalStage::Compute);

    // Assume if a shader reads metadata, it is a copy shader.
    for (const auto& desc : info.buffers) {
        const VAddr address = desc.GetSharp(info).base_address;
        if (!desc.IsSpecial() && !desc.is_written && texture_cache.IsMeta(address)) {
            return false;
        }
    }

    // Metadata surfaces are tiled and thus need address calculation to be written properly.
    // If a shader wants to encode HTILE, for example, from a depth image it will have to compute
    // proper tile address from dispatch invocation id. This address calculation contains an xor
    // operation so use it as a heuristic for metadata writes that are probably not clears.
    if (!info.has_bitwise_xor) {
        // Assume if a shader writes metadata without address calculation, it is a clear shader.
        for (const auto& desc : info.buffers) {
            const VAddr address = desc.GetSharp(info).base_address;
            if (!desc.IsSpecial() && desc.is_written && texture_cache.ClearMeta(address)) {
                // Assume all slices were updates
                LOG_TRACE(Render_Vulkan, "Metadata update skipped");
                return true;
            }
        }
    }
    return false;
}

bool Rasterizer::IsComputeImageCopy(const Pipeline* pipeline) {
    if (!pipeline->IsCompute()) {
        return false;
    }

    // Ensure shader only has 2 bound buffers
    const auto& cs_pgm = liverpool->GetCsRegs();
    const auto& info = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (cs_pgm.num_thread_x.full != 64 || info.buffers.size() != 2 || !info.images.empty()) {
        return false;
    }

    // Those 2 buffers must both be formatted. One must be source and another destination.
    const auto& desc0 = info.buffers[0];
    const auto& desc1 = info.buffers[1];
    if (!desc0.is_formatted || !desc1.is_formatted || desc0.is_written == desc1.is_written) {
        return false;
    }

    // Buffers must have the same size and each thread of the dispatch must copy 1 dword of data
    const AmdGpu::Buffer buf0 = desc0.GetSharp(info);
    const AmdGpu::Buffer buf1 = desc1.GetSharp(info);
    if (buf0.GetSize() != buf1.GetSize() || cs_pgm.dim_x != (buf0.GetSize() / 256)) {
        return false;
    }

    // Find images the buffer alias
    const auto image0_id = texture_cache.FindImageFromRange(buf0.base_address, buf0.GetSize());
    if (!image0_id) {
        return false;
    }
    const auto image1_id =
        texture_cache.FindImageFromRange(buf1.base_address, buf1.GetSize(), false);
    if (!image1_id) {
        return false;
    }

    // Image copy must be valid
    VideoCore::Image& image0 = texture_cache.GetImage(image0_id);
    VideoCore::Image& image1 = texture_cache.GetImage(image1_id);
    if (image0.info.guest_size != image1.info.guest_size ||
        image0.info.pitch != image1.info.pitch || image0.info.guest_size != buf0.GetSize() ||
        image0.info.num_bits != image1.info.num_bits) {
        return false;
    }

    // Perform image copy
    VideoCore::Image& src_image = desc0.is_written ? image1 : image0;
    VideoCore::Image& dst_image = desc0.is_written ? image0 : image1;
    if (instance.IsMaintenance8Supported() ||
        src_image.info.props.is_depth == dst_image.info.props.is_depth) {
        dst_image.CopyImage(src_image);
    } else {
        const auto& copy_buffer =
            buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::DeviceLocal);
        dst_image.CopyImageWithBuffer(src_image, copy_buffer.Handle(), 0);
    }
    T1285::Written(dst_image.info.guest_address,dst_image.info.guest_size);
    dst_image.flags |= VideoCore::ImageFlagBits::GpuModified;
    dst_image.flags &= ~VideoCore::ImageFlagBits::Dirty;
    return true;
}

bool Rasterizer::IsComputeImageClear(const Pipeline* pipeline) {
    if (!pipeline->IsCompute()) {
        return false;
    }

    // Ensure shader only has 2 bound buffers
    const auto& cs_pgm = liverpool->GetCsRegs();
    const auto& info = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (cs_pgm.num_thread_x.full != 64 || info.buffers.size() != 2 || !info.images.empty()) {
        return false;
    }

    // From those 2 buffers, first must hold the clear vector and second the image being cleared
    const auto& desc0 = info.buffers[0];
    const auto& desc1 = info.buffers[1];
    if (desc0.is_formatted || !desc1.is_formatted || desc0.is_written || !desc1.is_written) {
        return false;
    }

    // First buffer must have size of vec4 and second the size of a single layer
    const AmdGpu::Buffer buf0 = desc0.GetSharp(info);
    const AmdGpu::Buffer buf1 = desc1.GetSharp(info);
    const u32 buf1_bpp = AmdGpu::NumBitsPerBlock(buf1.GetDataFmt());
    if (buf0.GetSize() != 16 || (cs_pgm.dim_x * 128ULL * (buf1_bpp / 8)) != buf1.GetSize()) {
        return false;
    }

    // Find image the buffer alias
    const auto image1_id =
        texture_cache.FindImageFromRange(buf1.base_address, buf1.GetSize(), false);
    if (!image1_id) {
        return false;
    }

    // Image clear must be valid
    VideoCore::Image& image1 = texture_cache.GetImage(image1_id);
    if (image1.info.guest_size != buf1.GetSize() || image1.info.num_bits != buf1_bpp ||
        image1.info.props.is_depth) {
        return false;
    }

    // Perform image clear
    const float* values = reinterpret_cast<float*>(buf0.base_address);
    const vk::ClearValue clear = {
        .color = {.float32 = std::array<float, 4>{values[0], values[1], values[2], values[3]}},
    };
    const VideoCore::SubresourceRange range = {
        .base =
            {
                .level = 0,
                .layer = 0,
            },
        .extent = image1.info.resources,
    };
    image1.Clear(clear, range);
    T1285::Written(image1.info.guest_address,image1.info.guest_size);
    image1.flags |= VideoCore::ImageFlagBits::GpuModified;
    image1.flags &= ~VideoCore::ImageFlagBits::Dirty;
    return true;
}

void Rasterizer::BindBuffers(const Shader::Info& stage, Shader::Backend::Bindings& binding,
                             Shader::PushData& push_data) {
    T8_CP_PROF_SCOPE(Rasterizer_BindBuffers);
    buffer_bindings.clear();

    for (const auto& desc : stage.buffers) {
        const auto vsharp = desc.GetSharp(stage);
        if (!desc.IsSpecial() && vsharp.base_address != 0 && vsharp.GetSize() > 0) {
            const u64 size = memory->ClampRangeSize(vsharp.base_address, vsharp.GetSize());
            const auto buffer_id = buffer_cache.FindBuffer(vsharp.base_address, size);
            buffer_bindings.emplace_back(buffer_id, vsharp, size);
        } else {
            buffer_bindings.emplace_back(VideoCore::BufferId{}, vsharp, 0);
        }
    }

    // Second pass to re-bind buffers that were updated after binding
    for (u32 i = 0; i < buffer_bindings.size(); i++) {
        const auto& [buffer_id, vsharp, size] = buffer_bindings[i];
        const auto& desc = stage.buffers[i];
        const u32 alignment = instance.StorageMinAlignment();
        // Buffer is not from the cache, either a special buffer or unbound.
        if (!buffer_id) {
            if (desc.buffer_type == Shader::BufferType::GdsBuffer) {
                const auto* gds_buf = buffer_cache.GetGdsBuffer();
                buffer_infos.emplace_back(gds_buf->Handle(), 0, gds_buf->SizeBytes());
            } else if (desc.buffer_type == Shader::BufferType::Flatbuf) {
                auto& vk_buffer = buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
                const u32 ubo_size = stage.FlatUserData().size() * sizeof(u32);
                const u64 offset =
                    vk_buffer.Copy(stage.FlatUserData().data(), ubo_size, alignment);
                buffer_infos.emplace_back(vk_buffer.Handle(), offset, ubo_size);
            } else if (desc.buffer_type == Shader::BufferType::ClipPlanes) {
                // Permutations compiled without enabled planes never read the buffer, so the
                // declared binding is satisfied with a null descriptor instead of a copy.
                if (T8_REGS().clipper_control.user_clip_plane_enable == 0) {
                    buffer_infos.emplace_back(VK_NULL_HANDLE, 0, VK_WHOLE_SIZE);
                } else {
                    auto& vk_buffer = buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
                    std::array<float, AmdGpu::NUM_CLIP_PLANES * 4> planes{};
                    for (u32 i = 0; i < AmdGpu::NUM_CLIP_PLANES; ++i) {
                        const auto& plane = T8_REGS().clip_user_data[i];
                        planes[i * 4 + 0] = std::bit_cast<float>(plane.data_x);
                        planes[i * 4 + 1] = std::bit_cast<float>(plane.data_y);
                        planes[i * 4 + 2] = std::bit_cast<float>(plane.data_z);
                        planes[i * 4 + 3] = std::bit_cast<float>(plane.data_w);
                    }
                    const u32 ubo_size = static_cast<u32>(sizeof(planes));
                    const u64 offset = vk_buffer.Copy(planes.data(), ubo_size, alignment);
                    buffer_infos.emplace_back(vk_buffer.Handle(), offset, ubo_size);
                }
            } else if (desc.buffer_type == Shader::BufferType::BdaPagetable) {
                const auto* bda_buffer = buffer_cache.GetBdaPageTableBuffer();
                buffer_infos.emplace_back(bda_buffer->Handle(), 0, bda_buffer->SizeBytes());
            } else if (desc.buffer_type == Shader::BufferType::FaultBuffer) {
                const auto* fault_buffer = buffer_cache.GetFaultBuffer();
                buffer_infos.emplace_back(fault_buffer->Handle(), 0, fault_buffer->SizeBytes());
            } else if (desc.buffer_type == Shader::BufferType::SharedMemory) {
                auto& lds_buffer = buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
                const auto& cs_program = liverpool->GetCsRegs();
                const auto lds_size = cs_program.SharedMemSize() * cs_program.NumWorkgroups();
                const auto [data, offset] = lds_buffer.Map(lds_size, alignment);
                std::memset(data, 0, lds_size);
                if(Candidate115::a) lds_buffer.Commit();
                buffer_infos.emplace_back(lds_buffer.Handle(), offset, lds_size);
            } else {
                buffer_infos.emplace_back(VK_NULL_HANDLE, 0, VK_WHOLE_SIZE);
            }
        } else {
            const auto [vk_buffer, offset] = buffer_cache.ObtainBuffer(
                vsharp.base_address, size, desc.is_written, desc.is_formatted, buffer_id);
            const u32 offset_aligned = Common::AlignDown(offset, alignment);
            const u32 adjust = offset - offset_aligned;
            if (adjust % 4 != 0) {
                LOG_WARNING(Render_Vulkan, "Buffer binding {} in shader {:#x} isn't dword aligned",
                            i, stage.pgm_hash);
            }
            push_data.AddOffset(binding.buffer, adjust);
            buffer_infos.emplace_back(vk_buffer->Handle(), offset_aligned, size + adjust);
            if (auto barrier =
                    vk_buffer->GetBarrier(desc.is_written ? vk::AccessFlagBits2::eShaderWrite
                                                          : vk::AccessFlagBits2::eShaderRead,
                                          vk::PipelineStageFlagBits2::eAllCommands)) {
                buffer_barriers.emplace_back(*barrier);
            }
            if (desc.is_written) {
                texture_cache.InvalidateMemoryFromGPU(vsharp.base_address, size);
            }
        }

        auto& set_write = set_writes[set_write_index++];
        set_write.dstSet = VK_NULL_HANDLE;
        set_write.dstBinding = binding.unified++;
        set_write.dstArrayElement = 0;
        set_write.descriptorCount = 1;
        set_write.descriptorType = vk::DescriptorType::eStorageBuffer;
        set_write.pBufferInfo = &buffer_infos.back();
        ++binding.buffer;
    }
}

namespace {

static_assert(sizeof(AmdGpu::Image) == 32);
static_assert(sizeof(AmdGpu::Sampler) == 16);

[[nodiscard]] inline u64 HashTexL1Key(const std::array<u64, 4>& tsharp_words,
                                      const VideoCore::ImageViewInfo& view_info) noexcept {
    u64 h = tsharp_words[0] ^ (tsharp_words[1] * 0x9e3779b97f4a7c15ULL) ^
            (tsharp_words[2] * 0xbf58476d1ce4e5b9ULL) ^
            (tsharp_words[3] * 0x94d049bb133111ebULL);
    h ^= static_cast<u64>(view_info.type) << 1;
    h ^= static_cast<u64>(view_info.format) << 9;
    h ^= static_cast<u64>(view_info.range.base.level) << 21;
    h ^= static_cast<u64>(view_info.range.extent.levels) << 27;
    h ^= static_cast<u64>(view_info.range.base.layer) << 33;
    h ^= static_cast<u64>(view_info.range.extent.layers) << 45;
    h ^= static_cast<u64>(view_info.is_storage) << 63;
    h ^= h >> 30;
    h *= 0xbf58476d1ce4e5b9ULL;
    h ^= h >> 27;
    return h;
}

[[nodiscard]] inline u64 HashSamplerL1Key(const std::array<u64, 2>& ssharp_words,
                                          VAddr ta_bc_addr) noexcept {
    u64 h = ssharp_words[0] ^ (ssharp_words[1] * 0x9e3779b97f4a7c15ULL) ^
            (ta_bc_addr * 0xbf58476d1ce4e5b9ULL);
    h ^= h >> 33;
    h *= 0xff51afd7ed558ccdULL;
    h ^= h >> 33;
    return h;
}

} // namespace

void Rasterizer::BindTextures(const Shader::Info& stage, Shader::Backend::Bindings& binding) {
    T8_CP_PROF_SCOPE(Rasterizer_BindTextures);
    image_bindings.clear();
    const u32 first_image_idx = image_infos.size();
    const u64 tc_epoch = texture_cache.GetEpoch();
    const auto hash_mode = T8::Diag::Get(T8_DIAG_HASH);
    const bool allow_tex_l1_mode = (hash_mode == T8_HASH_OFF || hash_mode == T8_HASH_TRACKED);
    // For loading/storing to explicit mip levels, when no native instruction support, bind an array
    // of descriptors consecutively, 1 for each mip level. The shader can index this with LOD
    // operand.
    // This array holds the size of each consecutive array with the number of bindings consumed.
    // This is currently always 1 for anything other than mip fallback arrays.
    boost::container::small_vector<u32, 8> image_descriptor_array_sizes;

    for (const auto& image_desc : stage.images) {
        const auto tsharp = image_desc.GetSharp(stage);

        const auto data_fmt = tsharp.GetDataFmt();
        const auto num_fmt = tsharp.GetNumberFmt();
        if (tsharp.Address() == 0 || data_fmt == AmdGpu::DataFormat::FormatInvalid) {
            image_bindings.emplace_back();
            image_descriptor_array_sizes.push_back(1);
            continue;
        }

        if (!memory->IsValidGpuMapping(tsharp.Address(), 0) || tsharp.pitch < tsharp.width ||
            !magic_enum::enum_contains(data_fmt) || !magic_enum::enum_contains(num_fmt)) {
            LOG_WARNING(Render_Vulkan,
                        "Rejecting invalid T# address={:#x}, pitch={}, width={}, "
                        "data_format={}, num_format={}",
                        tsharp.Address(), tsharp.pitch, tsharp.width, static_cast<u32>(data_fmt),
                        static_cast<u32>(num_fmt));
            image_bindings.emplace_back();
            image_descriptor_array_sizes.push_back(1);
            continue;
        }

        const Shader::MipStorageFallbackMode mip_fallback_mode = image_desc.mip_fallback_mode;
        const u32 num_bindings = image_desc.NumBindings(stage);
        const auto tsharp_words = std::bit_cast<std::array<u64, 4>>(tsharp);
        const VideoCore::ImageViewInfo base_view_info{tsharp, image_desc};

        for (auto i = 0; i < num_bindings; i++) {
            auto& entry_binding = image_bindings.emplace_back();
            entry_binding.is_storage = image_desc.is_written;
            entry_binding.tsharp_words = tsharp_words;
            entry_binding.tsharp = tsharp;
            entry_binding.image_desc = image_desc;

            VideoCore::ImageViewInfo view_info = base_view_info;
            if (mip_fallback_mode == Shader::MipStorageFallbackMode::ConstantIndex) {
                ASSERT(num_bindings == 1);
                view_info.range.base.level += image_desc.constant_mip_index;
                view_info.range.extent.levels = 1;
            } else if (mip_fallback_mode == Shader::MipStorageFallbackMode::DynamicIndex) {
                view_info.range.base.level += i;
                view_info.range.extent.levels = 1;
            }
            entry_binding.range = view_info.range;

            const bool allow_tex_l1 = !image_desc.is_written && allow_tex_l1_mode;
            if (allow_tex_l1) {
                const size_t set_idx = HashTexL1Key(tsharp_words, view_info) & (TEX_L1_SETS - 1);
                const auto& set = tex_l1_cache[set_idx];
                bool l1_hit = false;
                for (size_t w = 0; w < TEX_L1_WAYS; ++w) {
                    const auto& l1 = set[w];
                    if (l1.epoch == tc_epoch && l1.tsharp_words == tsharp_words &&
                        l1.view_info == view_info) {
                        texture_cache.UpdateImage(l1.image_id);
                        auto& image = texture_cache.GetImage(l1.image_id);
                        if (!image.binding.needs_rebind && texture_cache.GetEpoch() == tc_epoch) {
                            if (image.binding.is_bound) {
                                image.binding.force_general |= image_desc.is_written;
                            }
                            image.binding.is_bound = 1u;
                            T1285::Written(image.info.guest_address, image.info.guest_size);
                            entry_binding.image_id = l1.image_id;
                            entry_binding.vk_view = l1.vk_image_view;
                            l1_hit = true;
                        }
                        break;
                    }
                }
                if (l1_hit) {
                    continue;
                }
            }

            std::construct_at(&entry_binding.desc, tsharp, image_desc);
            entry_binding.desc.view_info = view_info;
            entry_binding.has_desc = true;

            auto image_id = texture_cache.FindImage(entry_binding.desc);
            entry_binding.range = entry_binding.desc.view_info.range;
            entry_binding.view_info_mutated = !(entry_binding.desc.view_info == view_info);
            auto* image = &texture_cache.GetImage(image_id);
            if (auto depth_image_id = texture_cache.GetAssociatedDepth(*image)) {
                // If this image has an associated depth image, it's a stencil attachment.
                // Redirect the access to the actual depth-stencil buffer.
                image_id = depth_image_id;
                image = &texture_cache.GetImage(image_id);
            }
            if (image->binding.is_bound) {
                // The image is already bound. In case if it is about to be used as storage we
                // need to force general layout on it.
                image->binding.force_general |= image_desc.is_written;
            }
            image->binding.is_bound = 1u;
            T1285::Written(image->info.guest_address,image->info.guest_size);
            entry_binding.image_id = image_id;
        }

        image_descriptor_array_sizes.push_back(num_bindings);
    }

    // Second pass to re-bind images that were updated after binding
    for (auto& b : image_bindings) {
        if (!b.image_id) {
            image_infos.emplace_back(VK_NULL_HANDLE, VK_NULL_HANDLE, vk::ImageLayout::eGeneral);
        } else {
            if (auto& old_image = texture_cache.GetImage(b.image_id);
                old_image.binding.needs_rebind) {
                old_image.binding = {};
                if (!b.has_desc) {
                    std::construct_at(&b.desc, b.tsharp, b.image_desc);
                    b.desc.view_info.range = b.range;
                    b.has_desc = true;
                }
                b.image_id = texture_cache.FindImage(b.desc);
                b.range = b.desc.view_info.range;
                b.view_info_mutated = true;
                b.vk_view = VK_NULL_HANDLE;
            }

            bound_images.emplace_back(b.image_id);

            auto& image = texture_cache.GetImage(b.image_id);
            vk::ImageView vk_view = b.vk_view;
            if (!vk_view) {
                if (!b.has_desc) {
                    std::construct_at(&b.desc, b.tsharp, b.image_desc);
                    b.desc.view_info.range = b.range;
                    b.has_desc = true;
                }
                auto& image_view = texture_cache.FindTexture(b.image_id, b.desc);
                vk_view = *image_view.image_view;

                if (!b.is_storage && !b.view_info_mutated && allow_tex_l1_mode) {
                    const size_t set_idx =
                        HashTexL1Key(b.tsharp_words, b.desc.view_info) & (TEX_L1_SETS - 1);
                    const u8 way = tex_l1_next_way[set_idx];
                    tex_l1_next_way[set_idx] = (way + 1) & (TEX_L1_WAYS - 1);
                    tex_l1_cache[set_idx][way] = {
                        .epoch = texture_cache.GetEpoch(),
                        .tsharp_words = b.tsharp_words,
                        .view_info = b.desc.view_info,
                        .image_id = b.image_id,
                        .vk_image_view = vk_view,
                    };
                }
            }

            // The image is either bound as storage in a separate descriptor or bound as render
            // target in feedback loop. Depth images are excluded because they can't be bound as
            // storage and feedback loop doesn't make sense for them
            if ((image.binding.force_general || image.binding.is_target) &&
                !image.info.props.is_depth) {
                image.Transit(instance.IsAttachmentFeedbackLoopLayoutSupported() &&
                                      image.binding.is_target
                                  ? vk::ImageLayout::eAttachmentFeedbackLoopOptimalEXT
                                  : vk::ImageLayout::eGeneral,
                              SelectForceGeneralAccessMask(image.binding.is_target),
                              {});
            } else {
                if (b.is_storage) {
                    image.Transit(vk::ImageLayout::eGeneral,
                                  vk::AccessFlagBits2::eShaderRead |
                                      vk::AccessFlagBits2::eShaderWrite,
                                  b.range);
                } else {
                    const auto new_layout = image.info.props.is_depth
                                                ? vk::ImageLayout::eDepthStencilReadOnlyOptimal
                                                : vk::ImageLayout::eShaderReadOnlyOptimal;
                    image.Transit(new_layout, vk::AccessFlagBits2::eShaderRead, b.range);
                }
            }
            image.usage.storage |= b.is_storage;
            image.usage.texture |= !b.is_storage;

            image_infos.emplace_back(VK_NULL_HANDLE, vk_view, image.backing->state.layout);
        }
    }

    u32 image_info_idx = first_image_idx;
    u32 image_binding_idx = 0;
    for (u32 array_size : image_descriptor_array_sizes) {
        const auto& b = image_bindings[image_binding_idx];
        auto& set_write = set_writes[set_write_index++];
        set_write.dstSet = VK_NULL_HANDLE;
        set_write.dstBinding = binding.unified;
        set_write.dstArrayElement = 0;
        set_write.descriptorCount = array_size;
        set_write.descriptorType =
            b.is_storage ? vk::DescriptorType::eStorageImage : vk::DescriptorType::eSampledImage;
        set_write.pImageInfo = &image_infos[image_info_idx];

        image_info_idx += array_size;
        image_binding_idx += array_size;
        binding.unified += array_size;
    }

    const VAddr ta_bc_addr = T8_REGS().ta_bc_base.Address();
    const u64 sampler_epoch = texture_cache.GetEpoch();
    for (const auto& sampler : stage.samplers) {
        auto ssharp = sampler.GetSharp(stage);
        const auto sampled_image = stage.images[sampler.associated_image].GetSharp(stage);
        const auto sampled_format = sampled_image.GetNumberFmt();
        // Integer image formats cannot be filtered linearly in Vulkan. GCN
        // gather/load operations still consume integer texels from these images.
        if (sampled_format == AmdGpu::NumberFormat::Uint ||
            sampled_format == AmdGpu::NumberFormat::Sint) {
            ssharp.xy_mag_filter.Assign(AmdGpu::Filter::Point);
            ssharp.xy_min_filter.Assign(AmdGpu::Filter::Point);
            ssharp.mip_filter.Assign(AmdGpu::MipFilter::Point);
            ssharp.max_aniso.Assign(AmdGpu::AnisoRatio::One);
        }
        if (sampler.disable_aniso) {
            const auto& tsharp = stage.images[sampler.associated_image].GetSharp(stage);
            if (tsharp.base_level == 0 && tsharp.last_level == 0) {
                ssharp.max_aniso.Assign(AmdGpu::AnisoRatio::One);
            }
        }
        const auto ssharp_words = std::bit_cast<std::array<u64, 2>>(ssharp);
        const size_t set_idx = HashSamplerL1Key(ssharp_words, ta_bc_addr) & (SAMPLER_L1_SETS - 1);
        const auto& set = sampler_l1_cache[set_idx];
        vk::Sampler vk_sampler = VK_NULL_HANDLE;
        for (size_t w = 0; w < SAMPLER_L1_WAYS; ++w) {
            const auto& l1 = set[w];
            if (l1.epoch == sampler_epoch && l1.ssharp_words == ssharp_words &&
                l1.ta_bc_addr == ta_bc_addr) {
                vk_sampler = l1.vk_sampler;
                break;
            }
        }
        if (!vk_sampler) {
            vk_sampler = texture_cache.GetSampler(ssharp, T8_REGS().ta_bc_base);
            const u8 way = sampler_l1_next_way[set_idx];
            sampler_l1_next_way[set_idx] = (way + 1) & (SAMPLER_L1_WAYS - 1);
            sampler_l1_cache[set_idx][way] = {
                .epoch = texture_cache.GetEpoch(),
                .ssharp_words = ssharp_words,
                .ta_bc_addr = ta_bc_addr,
                .vk_sampler = vk_sampler,
            };
        }
        image_infos.emplace_back(vk_sampler, VK_NULL_HANDLE, vk::ImageLayout::eGeneral);
        auto& set_write = set_writes[set_write_index++];
        set_write.dstSet = VK_NULL_HANDLE;
        set_write.dstBinding = binding.unified++;
        set_write.dstArrayElement = 0;
        set_write.descriptorCount = 1;
        set_write.descriptorType = vk::DescriptorType::eSampler;
        set_write.pImageInfo = &image_infos.back();
    }
}

RenderState Rasterizer::BeginRendering(const GraphicsPipeline* pipeline) {
    T8_CP_PROF_SCOPE(Rasterizer_BeginRendering);
    attachment_feedback_loop = false;
    const auto& regs = T8_REGS();
    const auto& key = pipeline->GetGraphicsKey();
    const bool resolution_sample = T633::Begin();
    const u64 rt_gen = T8_RT_GEN();
    const u64 tc_epoch = texture_cache.GetEpoch();
    const u64 rp_gen = scheduler.GetRenderPassGen();
    const u32 num_cbs = std::bit_width(key.mrt_mask);
    if (!resolution_sample && rs_cache.valid && rs_cache.rt_gen == rt_gen &&
        rs_cache.tc_epoch == tc_epoch && rs_cache.rp_gen == rp_gen &&
        rs_cache.mrt_mask == key.mrt_mask && rs_cache.color_samples == key.color_samples) {
        bool can_reuse = true;
        for (u32 cb = 0; cb < num_cbs; ++cb) {
            const auto image_id = cb_descs[cb].first;
            if (image_id) {
                auto& image = texture_cache.GetImage(image_id);
                if (image.binding.is_bound || image.binding.needs_rebind) {
                    can_reuse = false;
                    break;
                }
            }
        }
        if (can_reuse && db_desc.first) {
            auto& image = texture_cache.GetImage(db_desc.first);
            if (image.binding.is_bound || image.binding.needs_rebind) {
                can_reuse = false;
            }
        }
        if (can_reuse) {
            return rs_cache.state;
        }
    }
    RenderState state;
    state.width = instance.GetMaxFramebufferWidth();
    state.height = instance.GetMaxFramebufferHeight();
    state.num_layers = std::numeric_limits<u16>::max();
    state.num_color_attachments = std::bit_width(key.mrt_mask);
    for (auto cb = 0u; cb < state.num_color_attachments; ++cb) {
        auto& [image_id, desc] = cb_descs[cb];
        if (!image_id) {
            state.color_attachments[cb] = {};
            continue;
        }
        auto* image = &texture_cache.GetImage(image_id);
        if (image->binding.needs_rebind) {
            image_id = bound_images.emplace_back(texture_cache.FindImage(desc));
            image = &texture_cache.GetImage(image_id);
        }
        texture_cache.UpdateImage(image_id);
        image->SetBackingSamples(key.color_samples[cb]);
        const auto& image_view = texture_cache.FindRenderTarget(image_id, desc);
        const auto slice = image_view.info.range.base.layer;
        const auto mip = image_view.info.range.base.level;

        if (resolution_sample) {
            auto& sample = T633::collector.pending;
            const auto& guest = regs.color_buffers[cb];
            const auto hint = T8_LAST_CB_EXTENT(cb);
            sample.attachments[cb] = {cb, guest.Pitch(), guest.Height(), hint.width, hint.height,
                desc.info.size.width, desc.info.size.height,
                image->info.size.width, image->info.size.height, mip,
                image_view.info.range.extent.layers, guest.Address()};
        }
        const auto& col_buf = regs.color_buffers[cb];
        const bool is_clear = texture_cache.IsMetaCleared(col_buf.CmaskAddress(), slice);
        texture_cache.TouchMeta(col_buf.CmaskAddress(), slice, false);

        if (image->binding.is_bound) {
            ASSERT_MSG(!image->binding.force_general,
                       "Having image both as storage and render target is unsupported");
            image->Transit(instance.IsAttachmentFeedbackLoopLayoutSupported()
                               ? vk::ImageLayout::eAttachmentFeedbackLoopOptimalEXT
                               : vk::ImageLayout::eGeneral,
                           vk::AccessFlagBits2::eColorAttachmentWrite, {});
            attachment_feedback_loop = true;
        } else {
            image->Transit(vk::ImageLayout::eColorAttachmentOptimal,
                           vk::AccessFlagBits2::eColorAttachmentWrite |
                               vk::AccessFlagBits2::eColorAttachmentRead,
                           desc.view_info.range);
        }

        state.width = std::min<u32>(state.width, std::max(image->info.size.width >> mip, 1u));
        state.height = std::min<u32>(state.height, std::max(image->info.size.height >> mip, 1u));
        state.num_layers = std::min<u32>(state.num_layers, image_view.info.range.extent.layers);

        const auto clear_value =
            is_clear ? LiverpoolToVK::ColorBufferClearValue(col_buf) : vk::ClearValue{};
        auto& attachment = state.color_attachments[cb];
        attachment.image_view = *image_view.image_view;
        attachment.image_layout = image->backing->state.layout;
        attachment.clear_value = clear_value.color.uint32;
        attachment.is_clear = is_clear;

        image->usage.render_target = 1u;
    }
    for (u32 cb = state.num_color_attachments; cb < state.color_attachments.size(); ++cb) {
        state.color_attachments[cb] = {};
    }

    if (auto image_id = db_desc.first; image_id) {
        auto& desc = db_desc.second;
        const auto htile_address = regs.depth_htile_data_base.GetAddress();
        const auto& image_view = texture_cache.FindDepthTarget(image_id, desc);
        auto& image = texture_cache.GetImage(image_id);

        if (resolution_sample) {
            const auto& guest = regs.depth_buffer;
            const auto hint = T8_LAST_DB_EXTENT();
            T633::collector.pending.attachments[8] = {0, guest.Pitch(), guest.Height(), hint.width, hint.height,
                desc.info.size.width, desc.info.size.height,
                image.info.size.width, image.info.size.height, image_view.info.range.base.level,
                image_view.info.range.extent.layers, guest.DepthAddress()};
        }
        const auto slice = image_view.info.range.base.layer;
        const bool is_depth_clear =
            (regs.depth_render_control.depth_clear_enable && regs.depth_control.depth_enable &&
             regs.depth_control.depth_write_enable) ||
            texture_cache.IsMetaCleared(htile_address, slice);
        const bool is_stencil_clear = regs.depth_render_control.stencil_clear_enable;
        texture_cache.TouchMeta(htile_address, slice, false);
        ASSERT(desc.view_info.range.extent.levels == 1 && !image.binding.needs_rebind);

        const bool has_stencil = image.info.props.has_stencil;
        // Stencil writes can be enabled while depth writes are off.
        const bool stencil_write =
            has_stencil && regs.depth_control.stencil_enable && !desc.view_info.is_storage;
        const auto new_layout = desc.view_info.is_storage
                                    ? has_stencil ? vk::ImageLayout::eDepthStencilAttachmentOptimal
                                                  : vk::ImageLayout::eDepthAttachmentOptimal
                                : stencil_write
                                    ? vk::ImageLayout::eDepthReadOnlyStencilAttachmentOptimal
                                : has_stencil ? vk::ImageLayout::eDepthStencilReadOnlyOptimal
                                              : vk::ImageLayout::eDepthReadOnlyOptimal;
        image.Transit(new_layout,
                      vk::AccessFlagBits2::eDepthStencilAttachmentWrite |
                          vk::AccessFlagBits2::eDepthStencilAttachmentRead,
                      desc.view_info.range);

        state.width = std::min<u32>(state.width, image.info.size.width);
        state.height = std::min<u32>(state.height, image.info.size.height);
        state.num_layers = std::min<u32>(state.num_layers, image_view.info.range.extent.layers);

        auto& attachment = state.depth_stencil_attachment;
        attachment.image_view = *image_view.image_view;
        attachment.image_layout = image.backing->state.layout;
        attachment.clear_value = {};

        if (regs.depth_buffer.DepthValid()) {
            attachment.clear_value[0] = is_depth_clear ? std::bit_cast<u32>(regs.depth_clear) : 0u;
            attachment.has_depth = true;
            attachment.depth_clear = is_depth_clear;
        }
        if (regs.depth_buffer.StencilValid()) {
            attachment.clear_value[1] = is_stencil_clear ? regs.stencil_clear : 0u;
            attachment.has_stencil = true;
            attachment.stencil_clear = is_stencil_clear;
        }

        image.usage.depth_target = true;
    } else {
        state.depth_stencil_attachment = {};
    }

    if (state.num_layers == std::numeric_limits<u16>::max()) {
        state.num_layers = 1;
    }

    if (resolution_sample) {
        auto& sample = T633::collector.pending;
        sample.width=state.width; sample.height=state.height; sample.layers=state.num_layers;
        sample.colors=state.num_color_attachments;
    }
    bool any_clear = state.depth_stencil_attachment.depth_clear ||
                     state.depth_stencil_attachment.stencil_clear;
    for (u32 cb = 0; cb < state.num_color_attachments; ++cb) {
        any_clear |= (state.color_attachments[cb].is_clear != 0);
    }
    if (!resolution_sample && !any_clear && !attachment_feedback_loop) {
        rs_cache.valid = true;
        rs_cache.rt_gen = rt_gen;
        rs_cache.tc_epoch = texture_cache.GetEpoch();
        rs_cache.rp_gen = rp_gen;
        rs_cache.mrt_mask = key.mrt_mask;
        rs_cache.color_samples = key.color_samples;
        for (u32 cb = 0; cb < AmdGpu::NUM_COLOR_BUFFERS; ++cb) {
            rs_cache.cb_ids[cb] =
                cb < state.num_color_attachments ? cb_descs[cb].first : VideoCore::ImageId{};
        }
        rs_cache.db_id = db_desc.first;
        rs_cache.state = state;
    } else {
        rs_cache.valid = false;
    }
    return state;
}

void Rasterizer::Resolve() {
    T8_CP_PROF_SCOPE(Rasterizer_Resolve);
    Candidate115::Preparation preparation115{scheduler};
    const auto& mrt0_hint = T8_LAST_CB_EXTENT(0);
    const auto& mrt1_hint = T8_LAST_CB_EXTENT(1);
    VideoCore::TextureCache::ImageDesc mrt0_desc{T8_REGS().color_buffers[0], mrt0_hint};
    VideoCore::TextureCache::ImageDesc mrt1_desc{T8_REGS().color_buffers[1], mrt1_hint};
    auto& mrt0_image = texture_cache.GetImage(texture_cache.FindImage(mrt0_desc, true));
    auto& mrt1_image = texture_cache.GetImage(texture_cache.FindImage(mrt1_desc, true));

    ScopeMarkerBegin(fmt::format("Resolve:MRT0={:#x}:MRT1={:#x}",
                                 T8_REGS().color_buffers[0].Address(),
                                 T8_REGS().color_buffers[1].Address()));
    mrt1_image.Resolve(mrt0_image, mrt0_desc.view_info.range, mrt1_desc.view_info.range);
    ScopeMarkerEnd();
}

void Rasterizer::DepthStencilCopy(bool is_depth, bool is_stencil) {
    T8_CP_PROF_SCOPE(Rasterizer_DepthStencilCopy);
    Candidate115::Preparation preparation115{scheduler};
    auto& regs = T8_REGS();

    auto read_desc = VideoCore::TextureCache::ImageDesc(
        regs.depth_buffer, regs.depth_view, regs.depth_control,
        regs.depth_htile_data_base.GetAddress(), T8_LAST_DB_EXTENT(), false);
    auto write_desc = VideoCore::TextureCache::ImageDesc(
        regs.depth_buffer, regs.depth_view, regs.depth_control,
        regs.depth_htile_data_base.GetAddress(), T8_LAST_DB_EXTENT(), true);

    auto& read_image = texture_cache.GetImage(texture_cache.FindImage(read_desc));
    auto& write_image = texture_cache.GetImage(texture_cache.FindImage(write_desc));

    VideoCore::SubresourceRange sub_range;
    sub_range.base.layer = T8_REGS().depth_view.slice_start;
    sub_range.extent.layers = T8_REGS().depth_view.NumSlices() - sub_range.base.layer;

    ScopeMarkerBegin(fmt::format(
        "DepthStencilCopy:DR={:#x}:SR={:#x}:DW={:#x}:SW={:#x}", regs.depth_buffer.DepthAddress(),
        regs.depth_buffer.StencilAddress(), regs.depth_buffer.DepthWriteAddress(),
        regs.depth_buffer.StencilWriteAddress()));

    read_image.Transit(vk::ImageLayout::eTransferSrcOptimal, vk::AccessFlagBits2::eTransferRead,
                       sub_range);
    write_image.Transit(vk::ImageLayout::eTransferDstOptimal, vk::AccessFlagBits2::eTransferWrite,
                        sub_range);

    auto aspect_mask = vk::ImageAspectFlags(0);
    if (is_depth) {
        aspect_mask |= vk::ImageAspectFlagBits::eDepth;
    }
    if (is_stencil) {
        aspect_mask |= vk::ImageAspectFlagBits::eStencil;
    }

    vk::ImageCopy region = {
        .srcSubresource =
            {
                .aspectMask = aspect_mask,
                .mipLevel = 0,
                .baseArrayLayer = sub_range.base.layer,
                .layerCount = sub_range.extent.layers,
            },
        .srcOffset = {0, 0, 0},
        .dstSubresource =
            {
                .aspectMask = aspect_mask,
                .mipLevel = 0,
                .baseArrayLayer = sub_range.base.layer,
                .layerCount = sub_range.extent.layers,
            },
        .dstOffset = {0, 0, 0},
        .extent = {write_image.info.size.width, write_image.info.size.height, 1},
    };
    Blackbox116::Command(scheduler.CommandBuffer()).copyImage(read_image.GetImage(), vk::ImageLayout::eTransferSrcOptimal,
                                        write_image.GetImage(),
                                        vk::ImageLayout::eTransferDstOptimal, region);
    T1285::Written(write_image.info.guest_address,write_image.info.guest_size);
    write_image.flags |= VideoCore::ImageFlagBits::GpuModified | VideoCore::ImageFlagBits::GpuContentWritten;

    ScopeMarkerEnd();
}

void Rasterizer::FillBuffer(VAddr address, u32 num_bytes, u32 value, bool is_gds) {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    buffer_cache.FillBuffer(address, num_bytes, value, is_gds);
}

void Rasterizer::CopyBuffer(VAddr dst, VAddr src, u32 num_bytes, bool dst_gds, bool src_gds) {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    buffer_cache.CopyBuffer(dst, src, num_bytes, dst_gds, src_gds);
}

u32 Rasterizer::ReadDataFromGds(u32 gds_offset) {
    T8_DRAIN_DRAW_PIPE();
    const auto* gds = buffer_cache.GetGdsBuffer();
    ASSERT_MSG(gds_offset <= gds->SizeBytes() - sizeof(u32), "GDS read out of bounds");
    const u32 aligned_offset = gds_offset & ~3u;
    const u32 copy_size = (gds_offset & 3u) ? 8u : 4u;
    // EOS is synchronous. Keep the small staging allocation alive until the
    // copy finishes, then invalidate noncoherent memory before touching it.
    VideoCore::Buffer staging{instance, scheduler, VideoCore::MemoryUsage::Download,
                              0, vk::BufferUsageFlagBits::eTransferDst, copy_size};
    scheduler.EndRendering();
    const auto cmdbuf = scheduler.CommandBuffer();
    const vk::BufferMemoryBarrier2 before{
        .srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
        .srcAccessMask = vk::AccessFlagBits2::eMemoryWrite,
        .dstStageMask = vk::PipelineStageFlagBits2::eTransfer,
        .dstAccessMask = vk::AccessFlagBits2::eTransferRead,
        .buffer = gds->Handle(), .offset = aligned_offset, .size = copy_size};
    Blackbox116::Command(cmdbuf).pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,
                                              .pBufferMemoryBarriers=&before});
    Blackbox116::Command(cmdbuf).copyBuffer(gds->Handle(), staging.Handle(),
                     vk::BufferCopy{.srcOffset=aligned_offset, .dstOffset=0, .size=copy_size});
    const vk::BufferMemoryBarrier2 after{
        .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,
        .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,
        .dstStageMask = vk::PipelineStageFlagBits2::eHost,
        .dstAccessMask = vk::AccessFlagBits2::eHostRead,
        .buffer = staging.Handle(), .offset=0, .size=copy_size};
    Blackbox116::Command(cmdbuf).pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,
                                              .pBufferMemoryBarriers=&after});
    { T8::Profile::FinishScope site{T8::Profile::FinishSite::Buffer}; scheduler.Finish(); }
    ASSERT(vmaInvalidateAllocation(instance.GetAllocator(), staging.buffer.allocation,
                                   0, VK_WHOLE_SIZE) == VK_SUCCESS);
    u32 value;
    std::memcpy(&value, staging.mapped_data.data() + (gds_offset & 3u), sizeof(value));
    return value;
}

bool Rasterizer::InvalidateMemory(VAddr addr, u64 size) {
#if defined(T8_DRAW_PIPE) && defined(T8_DRAW_PIPE_COHERENCE)
    if (draw_pipe && !DrawPipe::OnStageB() && liverpool && liverpool->IsOnGpuThread()) {
        if (!IsMapped(addr, size)) {
            dirty_scanner.NotifyWrite(addr, size);
            return false;
        }
        struct InvalPipeArgs {
            Rasterizer* self;
            VAddr addr;
            u64 size;
        };
        const InvalPipeArgs args{this, addr, size};
        if (RunInOrder(
                [](void* raw) {
                    const auto* a = static_cast<const InvalPipeArgs*>(raw);
                    a->self->InvalidateMemory(a->addr, a->size);
                },
                &args, sizeof(args)) != 0) {
            return true;
        }
    }
#endif
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    dirty_scanner.NotifyWrite(addr, size);
    if (!IsMapped(addr, size)) {
        // Not GPU mapped memory, can skip invalidation logic entirely.
        return false;
    }
    buffer_cache.InvalidateMemory(addr, size);
    texture_cache.InvalidateMemory(addr, size);
    return true;
}

bool Rasterizer::ReadMemory(VAddr addr, u64 size) {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    if (!IsMapped(addr, size)) {
        // Not GPU mapped memory, can skip invalidation logic entirely.
        return false;
    }
    buffer_cache.ReadMemory(addr, size);
    return true;
}

void Rasterizer::ProcessDownloadImages() {
    T8_DRAIN_DRAW_PIPE();
    Candidate115::Preparation preparation115{scheduler};
    texture_cache.ProcessDownloadImages();
}

bool Rasterizer::IsMapped(VAddr addr, u64 size) {
    if (size == 0) {
        // There is no memory, so not mapped.
        return false;
    }
    if (static_cast<u64>(addr) > std::numeric_limits<u64>::max() - size) {
        // Memory range wrapped the address space, cannot be mapped.
        return false;
    }
    const auto range = decltype(mapped_ranges)::interval_type::right_open(addr, addr + size);

    Common::RecursiveSharedLock lock{mapped_ranges_mutex};
    return boost::icl::contains(mapped_ranges, range);
}

void Rasterizer::MapMemory(VAddr addr, u64 size) {
    {
        std::scoped_lock lock{mapped_ranges_mutex};
        mapped_ranges += decltype(mapped_ranges)::interval_type::right_open(addr, addr + size);
    }
    page_manager.OnGpuMap(addr, size);
}

void Rasterizer::UnmapMemory(VAddr addr, u64 size) {
    T8_DRAIN_DRAW_PIPE();
    dirty_scanner.OnUnmap(addr, size);
    buffer_cache.InvalidateMemory(addr, size);
    texture_cache.UnmapMemory(addr, size);
    pipeline_cache.InvalidateGraphicsCache();
    page_manager.OnGpuUnmap(addr, size);
    {
        std::scoped_lock lock{mapped_ranges_mutex};
        mapped_ranges -= decltype(mapped_ranges)::interval_type::right_open(addr, addr + size);
    }
}

void Rasterizer::UpdateDynamicState(const GraphicsPipeline* pipeline, const bool is_indexed) const {
    UpdateViewportScissorState();
    UpdateDepthStencilState();
    UpdatePrimitiveState(is_indexed);
    UpdateRasterizationState();
    UpdateColorBlendingState(pipeline);

    auto& dynamic_state = scheduler.GetDynamicState();
    dynamic_state.Commit(instance, scheduler.CommandBuffer());
}

void Rasterizer::UpdateViewportScissorState() const {
    const auto& regs = T8_REGS();

    const auto combined_scissor_value_tl = [](s16 scr, s16 win, s16 gen, s16 win_offset) {
        return std::max({scr, s16(win + win_offset), s16(gen + win_offset)});
    };
    const auto combined_scissor_value_br = [](s16 scr, s16 win, s16 gen, s16 win_offset) {
        return std::min({scr, s16(win + win_offset), s16(gen + win_offset)});
    };
    const bool enable_offset = !regs.window_scissor.window_offset_disable;

    AmdGpu::Scissor scsr{};
    scsr.top_left_x = combined_scissor_value_tl(
        regs.screen_scissor.top_left_x, s16(regs.window_scissor.top_left_x),
        s16(regs.generic_scissor.top_left_x),
        enable_offset ? regs.window_offset.window_x_offset : 0);
    scsr.top_left_y = combined_scissor_value_tl(
        regs.screen_scissor.top_left_y, s16(regs.window_scissor.top_left_y),
        s16(regs.generic_scissor.top_left_y),
        enable_offset ? regs.window_offset.window_y_offset : 0);
    scsr.bottom_right_x = combined_scissor_value_br(
        regs.screen_scissor.bottom_right_x, regs.window_scissor.bottom_right_x,
        regs.generic_scissor.bottom_right_x,
        enable_offset ? regs.window_offset.window_x_offset : 0);
    scsr.bottom_right_y = combined_scissor_value_br(
        regs.screen_scissor.bottom_right_y, regs.window_scissor.bottom_right_y,
        regs.generic_scissor.bottom_right_y,
        enable_offset ? regs.window_offset.window_y_offset : 0);

    boost::container::static_vector<vk::Viewport, AmdGpu::NUM_VIEWPORTS> viewports;
    boost::container::static_vector<vk::Rect2D, AmdGpu::NUM_VIEWPORTS> scissors;

    if (regs.polygon_control.enable_window_offset &&
        (regs.window_offset.window_x_offset != 0 || regs.window_offset.window_y_offset != 0)) {
        LOG_ERROR(Render_Vulkan,
                  "PA_SU_SC_MODE_CNTL.VTX_WINDOW_OFFSET_ENABLE support is not yet implemented.");
    }

    const auto& vp_ctl = regs.viewport_control;
    for (u32 i = 0; i < AmdGpu::NUM_VIEWPORTS; i++) {
        const auto& vp = regs.viewports[i];
        const auto& vp_d = regs.viewport_depths[i];
        if (vp.xscale == 0) {
            continue;
        }

        const auto zoffset = vp_ctl.zoffset_enable ? vp.zoffset : 0.f;
        const auto zscale = vp_ctl.zscale_enable ? vp.zscale : 1.f;

        vk::Viewport viewport{};

        // https://gitlab.freedesktop.org/mesa/mesa/-/blob/209a0ed/src/amd/vulkan/radv_pipeline_graphics.c#L688-689
        // https://gitlab.freedesktop.org/mesa/mesa/-/blob/209a0ed/src/amd/vulkan/radv_cmd_buffer.c#L3103-3109
        // When the clip space is ranged [-1...1], the zoffset is centered.
        // By reversing the above viewport calculations, we get the following:
        if (regs.clipper_control.clip_space == AmdGpu::ClipSpace::MinusWToW) {
            viewport.minDepth = zoffset - zscale;
            viewport.maxDepth = zoffset + zscale;
        } else {
            viewport.minDepth = zoffset;
            viewport.maxDepth = zoffset + zscale;
        }

        if (!instance.IsDepthRangeUnrestrictedSupported()) {
            // Unrestricted depth range not supported by device. Restrict to valid range.
            viewport.minDepth = std::max(viewport.minDepth, 0.f);
            viewport.maxDepth = std::min(viewport.maxDepth, 1.f);
        }

        if (regs.IsClipDisabled()) {
            // In case if clipping is disabled we patch the shader to convert vertex position
            // from screen space coordinates to NDC by defining a render space as full hardware
            // window range [0..16383, 0..16383] and setting the viewport to its size.
            viewport.x = 0.f;
            viewport.y = 0.f;
            viewport.width = float(std::min<u32>(instance.GetMaxViewportWidth(), 16_KB));
            viewport.height = float(std::min<u32>(instance.GetMaxViewportHeight(), 16_KB));
        } else {
            const auto xoffset = vp_ctl.xoffset_enable ? vp.xoffset : 0.f;
            const auto xscale = vp_ctl.xscale_enable ? vp.xscale : 1.f;
            const auto yoffset = vp_ctl.yoffset_enable ? vp.yoffset : 0.f;
            const auto yscale = vp_ctl.yscale_enable ? vp.yscale : 1.f;

            viewport.x = xoffset - xscale;
            viewport.y = yoffset - yscale;
            viewport.width = xscale * 2.0f;
            viewport.height = yscale * 2.0f;
        }

        viewports.push_back(viewport);

        auto vp_scsr = scsr;
        if (regs.mode_control.vport_scissor_enable) {
            vp_scsr.top_left_x =
                std::max(vp_scsr.top_left_x, s16(regs.viewport_scissors[i].top_left_x));
            vp_scsr.top_left_y =
                std::max(vp_scsr.top_left_y, s16(regs.viewport_scissors[i].top_left_y));
            vp_scsr.bottom_right_x = std::min(AmdGpu::Scissor::Clamp(vp_scsr.bottom_right_x),
                                              regs.viewport_scissors[i].bottom_right_x);
            vp_scsr.bottom_right_y = std::min(AmdGpu::Scissor::Clamp(vp_scsr.bottom_right_y),
                                              regs.viewport_scissors[i].bottom_right_y);
        }
        scissors.push_back({
            .offset = {vp_scsr.top_left_x, vp_scsr.top_left_y},
            .extent = {vp_scsr.GetWidth(), vp_scsr.GetHeight()},
        });
    }

    if (viewports.empty()) {
        // Vulkan requires providing at least one viewport.
        constexpr vk::Viewport empty_viewport = {
            .x = -1.0f,
            .y = -1.0f,
            .width = 1.0f,
            .height = 1.0f,
            .minDepth = 0.0f,
            .maxDepth = 1.0f,
        };
        constexpr vk::Rect2D empty_scissor = {
            .offset = {0, 0},
            .extent = {1, 1},
        };
        viewports.push_back(empty_viewport);
        scissors.push_back(empty_scissor);
    }

    auto& dynamic_state = scheduler.GetDynamicState();
    for (unsigned i=0; i<viewports.size(); ++i) {
        const auto& v=viewports[i]; const auto& sc=scissors[i];
        T633::Viewport(i,v.x,v.y,v.width,v.height,sc.offset.x,sc.offset.y,sc.extent.width,sc.extent.height);
    }
    T633::Commit();
    dynamic_state.SetViewports(viewports);
    dynamic_state.SetScissors(scissors);
}

void Rasterizer::UpdateDepthStencilState() const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();

    const auto depth_test_enabled =
        regs.depth_control.depth_enable && regs.depth_buffer.DepthValid();
    dynamic_state.SetDepthTestEnabled(depth_test_enabled);
    if (depth_test_enabled) {
        dynamic_state.SetDepthWriteEnabled(regs.depth_control.depth_write_enable &&
                                           !regs.depth_render_control.depth_clear_enable);
        dynamic_state.SetDepthCompareOp(LiverpoolToVK::CompareOp(regs.depth_control.depth_func));
    }

    const auto depth_bounds_test_enabled = regs.depth_control.depth_bounds_enable;
    dynamic_state.SetDepthBoundsTestEnabled(depth_bounds_test_enabled);
    if (depth_bounds_test_enabled) {
        dynamic_state.SetDepthBounds(regs.depth_bounds_min, regs.depth_bounds_max);
    }

    const auto depth_bias_enabled = regs.polygon_control.NeedsBias();
    dynamic_state.SetDepthBiasEnabled(depth_bias_enabled);
    if (depth_bias_enabled) {
        const bool front = regs.polygon_control.enable_polygon_offset_front;
        dynamic_state.SetDepthBias(
            front ? regs.poly_offset.front_offset : regs.poly_offset.back_offset,
            regs.poly_offset.depth_bias,
            (front ? regs.poly_offset.front_scale : regs.poly_offset.back_scale) / 16.f);
    }

    const auto stencil_test_enabled =
        regs.depth_control.stencil_enable && regs.depth_buffer.StencilValid();
    dynamic_state.SetStencilTestEnabled(stencil_test_enabled);
    if (stencil_test_enabled) {
        const StencilOps front_ops{
            .fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_fail_front),
            .pass_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zpass_front),
            .depth_fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zfail_front),
            .compare_op = LiverpoolToVK::CompareOp(regs.depth_control.stencil_ref_func),
        };
        const StencilOps back_ops = regs.depth_control.backface_enable ? StencilOps{
            .fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_fail_back),
            .pass_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zpass_back),
            .depth_fail_op = LiverpoolToVK::StencilOp(regs.stencil_control.stencil_zfail_back),
            .compare_op = LiverpoolToVK::CompareOp(regs.depth_control.stencil_bf_func),
        } : front_ops;
        dynamic_state.SetStencilOps(front_ops, back_ops);

        const bool stencil_clear = regs.depth_render_control.stencil_clear_enable;
        const auto front = regs.stencil_ref_front;
        const auto back =
            regs.depth_control.backface_enable ? regs.stencil_ref_back : regs.stencil_ref_front;
        // GCN REPLACE_OP writes DB_STENCILREFMASK.STENCILOPVAL, so a face whose stencil ops
        // include ReplaceOp takes its Vulkan reference from op_val.
        const auto& sc = regs.stencil_control;
        const auto uses_op_val = [](AmdGpu::StencilFunc fail, AmdGpu::StencilFunc zpass,
                                    AmdGpu::StencilFunc zfail) {
            return fail == AmdGpu::StencilFunc::ReplaceOp ||
                   zpass == AmdGpu::StencilFunc::ReplaceOp ||
                   zfail == AmdGpu::StencilFunc::ReplaceOp;
        };
        const bool front_op =
            uses_op_val(sc.stencil_fail_front, sc.stencil_zpass_front, sc.stencil_zfail_front);
        const bool back_op =
            regs.depth_control.backface_enable
                ? uses_op_val(sc.stencil_fail_back, sc.stencil_zpass_back, sc.stencil_zfail_back)
                : front_op;
        const auto ref_conflict = [](AmdGpu::CompareFunc func, const AmdGpu::StencilRefMask& ref) {
            return func != AmdGpu::CompareFunc::Always && func != AmdGpu::CompareFunc::Never &&
                   ref.stencil_test_val != ref.stencil_op_val;
        };
        if ((front_op && ref_conflict(regs.depth_control.stencil_ref_func, front)) ||
            (back_op && regs.depth_control.backface_enable &&
             ref_conflict(regs.depth_control.stencil_bf_func, back))) {
            LOG_WARNING(Render_Vulkan, "Stencil test requires test_val while ReplaceOp requires "
                                       "op_val; the stencil test will use op_val");
        }
        dynamic_state.SetStencilReferences(front_op ? front.stencil_op_val : front.stencil_test_val,
                                           back_op ? back.stencil_op_val : back.stencil_test_val);
        dynamic_state.SetStencilWriteMasks(!stencil_clear ? front.stencil_write_mask : 0U,
                                           !stencil_clear ? back.stencil_write_mask : 0U);
        dynamic_state.SetStencilCompareMasks(front.stencil_mask, back.stencil_mask);
    }
}

void Rasterizer::UpdatePrimitiveState(const bool is_indexed) const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();

    const auto is_list_topology = [](const AmdGpu::PrimitiveType type) {
        const auto topology = LiverpoolToVK::PrimitiveType(type);
        return topology == vk::PrimitiveTopology::ePointList ||
               topology == vk::PrimitiveTopology::eLineList ||
               topology == vk::PrimitiveTopology::eTriangleList ||
               topology == vk::PrimitiveTopology::eLineListWithAdjacency ||
               topology == vk::PrimitiveTopology::eTriangleListWithAdjacency;
    };
    const auto is_patch_list_topology = [](const AmdGpu::PrimitiveType type) {
        // Quad and rect lists are emulated using tessellation.
        return type == AmdGpu::PrimitiveType::PatchPrimitive ||
               type == AmdGpu::PrimitiveType::QuadList || type == AmdGpu::PrimitiveType::RectList;
    };

    const auto prim_restart =
        (regs.enable_primitive_restart & 1) != 0 &&
        (instance.IsListRestartSupported() || !is_list_topology(regs.primitive_type)) &&
        (instance.IsPatchListRestartSupported() || !is_patch_list_topology(regs.primitive_type));
    ASSERT_MSG(!is_indexed || !prim_restart || regs.primitive_restart_index == 0xFFFF ||
                   regs.primitive_restart_index == 0xFFFFFFFF,
               "Primitive restart index other than -1 is not supported yet");

    const auto cull_mode = LiverpoolToVK::IsPrimitiveCulled(regs.primitive_type)
                               ? LiverpoolToVK::CullMode(regs.polygon_control.CullingMode())
                               : vk::CullModeFlagBits::eNone;
    const auto front_face = LiverpoolToVK::FrontFace(regs.polygon_control.front_face);

    dynamic_state.SetPrimitiveRestartEnabled(prim_restart);
    dynamic_state.SetRasterizerDiscardEnabled(regs.clipper_control.dx_rasterization_kill);
    dynamic_state.SetCullMode(cull_mode);
    dynamic_state.SetFrontFace(front_face);
}

void Rasterizer::UpdateRasterizationState() const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();
    dynamic_state.SetLineWidth(regs.line_control.Width());
}

void Rasterizer::UpdateColorBlendingState(const GraphicsPipeline* pipeline) const {
    const auto& regs = T8_REGS();
    auto& dynamic_state = scheduler.GetDynamicState();
    dynamic_state.SetBlendConstants(regs.blend_constants);
    dynamic_state.SetColorWriteMasks(pipeline->GetGraphicsKey().write_masks);
    dynamic_state.SetAttachmentFeedbackLoopEnabled(attachment_feedback_loop);
}

void Rasterizer::ScopeMarkerBegin(const std::string_view& str, bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.beginDebugUtilsLabelEXT(vk::DebugUtilsLabelEXT{
        .pLabelName = str.data(),
    });
}

void Rasterizer::ScopeMarkerEnd(bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.endDebugUtilsLabelEXT();
}

void Rasterizer::ScopedMarkerInsert(const std::string_view& str, bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.insertDebugUtilsLabelEXT(vk::DebugUtilsLabelEXT{
        .pLabelName = str.data(),
    });
}

void Rasterizer::ScopedMarkerInsertColor(const std::string_view& str, const u32 color,
                                         bool from_guest) {
    if ((from_guest && !EmulatorSettings.IsVkGuestMarkersEnabled()) ||
        (!from_guest && !EmulatorSettings.IsVkHostMarkersEnabled())) {
        return;
    }
    T8_DRAIN_DRAW_PIPE();
    const auto cmdbuf = scheduler.CommandBuffer();
    cmdbuf.insertDebugUtilsLabelEXT(vk::DebugUtilsLabelEXT{
        .pLabelName = str.data(),
        .color = std::array<f32, 4>(
            {(f32)((color >> 16) & 0xff) / 255.0f, (f32)((color >> 8) & 0xff) / 255.0f,
             (f32)(color & 0xff) / 255.0f, (f32)((color >> 24) & 0xff) / 255.0f})});
}

} // namespace Vulkan

#endif

#ifdef T8_DRAW_PIPE
namespace Vulkan {

namespace {

struct alignas(8) DrawStageHeader {
    const Shader::Info* info;
    u16 user_data_words;
    u16 flat_words;
    u32 _pad;
    VAddr pgm_base;
};

struct alignas(8) DrawPacketHeader {
    const GraphicsPipeline* pipeline;
    u32 index_offset;
    u32 total_ud_words;
    u16 num_blocks;
    u8 is_indexed;
    u8 num_stages;
    u8 reg_reset;
#if defined(T8_DRAW_PIPE) &&                                                                       \
    (defined(T8_DRAW_PIPE_EOS) || defined(T8_DRAW_PIPE_COHERENCE) || defined(T8_OCCLUSION_QUERY))
    u8 kind;
    u8 _pad[2];
#else
    u8 _pad[3];
#endif
    u64 rt_gen;
    std::array<AmdGpu::CbDbExtent, AmdGpu::NUM_COLOR_BUFFERS> last_cb_extent;
    AmdGpu::CbDbExtent last_db_extent;
};

#if defined(T8_DRAW_PIPE) &&                                                                       \
    (defined(T8_DRAW_PIPE_EOS) || defined(T8_DRAW_PIPE_COHERENCE) || defined(T8_OCCLUSION_QUERY))
struct alignas(8) DrawCallbackHeader {
    void (*fn)(void*);
    u32 arg_bytes;
    u32 arg_offset;
};
#endif

} // namespace

const AmdGpu::Regs& Rasterizer::Regs() const noexcept {
    return DrawPipe::OnStageB() ? pipe_regs : liverpool->regs;
}

const AmdGpu::CbDbExtent& Rasterizer::LastCbExtent(u32 cb) const noexcept {
    return DrawPipe::OnStageB() ? pipe_last_cb_extent[cb] : liverpool->last_cb_extent[cb];
}

const AmdGpu::CbDbExtent& Rasterizer::LastDbExtent() const noexcept {
    return DrawPipe::OnStageB() ? pipe_last_db_extent : liverpool->last_db_extent;
}

u64 Rasterizer::RenderTargetGen() const noexcept {
    return DrawPipe::OnStageB() ? pipe_rt_gen : liverpool->GetRenderTargetGen();
}

void Rasterizer::DrainDrawPipe(u32 reason) {
    if (!draw_pipe || DrawPipe::OnStageB()) {
        return;
    }
    draw_pipe->Drain(reason);
}

#if defined(T8_DRAW_PIPE) &&                                                                       \
    (defined(T8_DRAW_PIPE_EOS) || defined(T8_DRAW_PIPE_COHERENCE) || defined(T8_OCCLUSION_QUERY))
u64 Rasterizer::RunInOrder(void (*fn)(void*), const void* arg, u32 arg_bytes) {
    if (!draw_pipe || DrawPipe::OnStageB()) {
        if (fn) {
            fn(const_cast<void*>(arg));
        }
        return 0;
    }
    ASSERT(arg_bytes == 0 || arg != nullptr);
    constexpr size_t base_off = sizeof(DrawPacketHeader) + sizeof(DrawCallbackHeader);
    constexpr size_t align = 16;
    const size_t max_payload = base_off + (align - 1) + size_t{arg_bytes};
    ASSERT(max_payload <= (4u << 20) - 64u);

    const u64 pkt = draw_pipe->NextPacket();
    u8* base = draw_pipe->Begin(static_cast<u32>(max_payload));
    auto* hdr = reinterpret_cast<DrawPacketHeader*>(base);
    *hdr = {};
    hdr->kind = 1;

    const uintptr_t raw_addr = reinterpret_cast<uintptr_t>(base + base_off);
    const size_t arg_pad = (align - (raw_addr & (align - 1))) & (align - 1);
    const size_t arg_off = base_off + arg_pad;
    const u32 payload_bytes = static_cast<u32>(arg_off + arg_bytes);

    auto* cb = reinterpret_cast<DrawCallbackHeader*>(base + sizeof(DrawPacketHeader));
    cb->fn = fn;
    cb->arg_bytes = arg_bytes;
    cb->arg_offset = static_cast<u32>(arg_off);

    if (arg_bytes > 0) {
        std::memcpy(base + arg_off, arg, arg_bytes);
    }

    draw_pipe->Commit(payload_bytes);
    return pkt;
}

void Rasterizer::WaitForPipePacket(u64 pkt, u32 reason) {
    if (!draw_pipe || DrawPipe::OnStageB() || pkt == 0) {
        return;
    }
    draw_pipe->WaitForPacket(pkt, reason);
}

bool Rasterizer::ReachedPipePacket(u64 pkt) const {
    if (!draw_pipe || DrawPipe::OnStageB() || pkt == 0) {
        return true;
    }
    return draw_pipe->ReachedPacket(pkt);
}
#endif

bool Rasterizer::PostDraw(bool is_indexed, u32 index_offset, const GraphicsPipeline* pipeline) {
    if (!draw_pipe || DrawPipe::OnStageB()) {
        return false;
    }
    auto& dirty = liverpool->PipeDirty();
    const u32 num_blocks = static_cast<u32>(dirty.blocks.count());

    const auto stages = pipeline->GetStages();
    std::array<DrawStageHeader, Shader::Info::MaxUdSnapshots> stage_hdrs{};
    u32 num_stages = 0;
    u32 total_ud_words = 0;
    for (const Shader::Info* stage : stages) {
        if (!stage) {
            continue;
        }
        if (num_stages == Shader::Info::MaxUdSnapshots) {
            return false;
        }
        const u32 ud_words = static_cast<u32>(stage->user_data.size());
        const u32 flat_words = static_cast<u32>(stage->flattened_ud_buf.size());
        stage_hdrs[num_stages++] = {
            .info = stage,
            .user_data_words = static_cast<u16>(ud_words),
            .flat_words = static_cast<u16>(flat_words),
            ._pad = 0,
            .pgm_base = stage->pgm_base,
        };
        total_ud_words += ud_words + flat_words;
    }

    const u32 payload_bytes = static_cast<u32>(
        sizeof(DrawPacketHeader) + size_t{num_stages} * sizeof(DrawStageHeader) +
        (size_t{num_blocks} * AmdGpu::RegDirty::BlockWords + total_ud_words) * sizeof(u32) +
        size_t{num_blocks} * sizeof(u16));
    if (payload_bytes > (4u << 20) - 64u) {
        return false;
    }

    u8* base = draw_pipe->Begin(payload_bytes);
    auto* hdr = reinterpret_cast<DrawPacketHeader*>(base);
    *hdr = {
        .pipeline = pipeline,
        .index_offset = index_offset,
        .total_ud_words = total_ud_words,
        .num_blocks = static_cast<u16>(num_blocks),
        .is_indexed = static_cast<u8>(is_indexed ? 1 : 0),
        .num_stages = static_cast<u8>(num_stages),
        .reg_reset = static_cast<u8>(dirty.reset ? 1 : 0),
#if defined(T8_DRAW_PIPE) &&                                                                       \
    (defined(T8_DRAW_PIPE_EOS) || defined(T8_DRAW_PIPE_COHERENCE) || defined(T8_OCCLUSION_QUERY))
        .kind = 0,
#endif
        ._pad = {},
        .rt_gen = liverpool->GetRenderTargetGen(),
        .last_cb_extent = liverpool->last_cb_extent,
        .last_db_extent = liverpool->last_db_extent,
    };

    size_t off = sizeof(DrawPacketHeader);
    if (num_stages > 0) {
        std::memcpy(base + off, stage_hdrs.data(), size_t{num_stages} * sizeof(DrawStageHeader));
        off += size_t{num_stages} * sizeof(DrawStageHeader);
    }

    auto* reg_words = reinterpret_cast<u32*>(base + off);
    off += size_t{num_blocks} * AmdGpu::RegDirty::BlockWords * sizeof(u32);

    auto* ud_words = reinterpret_cast<u32*>(base + off);
    off += size_t{total_ud_words} * sizeof(u32);

    auto* block_ids = reinterpret_cast<u16*>(base + off);

    u32 bi = 0;
    for (size_t block = dirty.blocks._Find_first(); block < AmdGpu::RegDirty::NumBlocks;
         block = dirty.blocks._Find_next(block)) {
        block_ids[bi] = static_cast<u16>(block);
        std::memcpy(reg_words + size_t{bi} * AmdGpu::RegDirty::BlockWords,
                    liverpool->regs.reg_array.data() + block * AmdGpu::RegDirty::BlockWords,
                    AmdGpu::RegDirty::BlockWords * sizeof(u32));
        ++bi;
    }
    ASSERT(bi == num_blocks);

    u32* ud_cur = ud_words;
    for (const Shader::Info* stage : stages) {
        if (!stage) {
            continue;
        }
        if (!stage->user_data.empty()) {
            std::memcpy(ud_cur, stage->user_data.data(), stage->user_data.size() * sizeof(u32));
            ud_cur += stage->user_data.size();
        }
        if (!stage->flattened_ud_buf.empty()) {
            std::memcpy(ud_cur, stage->flattened_ud_buf.data(),
                        stage->flattened_ud_buf.size() * sizeof(u32));
            ud_cur += stage->flattened_ud_buf.size();
        }
    }

    dirty.Clear();
    draw_pipe->Commit(payload_bytes);
    return true;
}

void Rasterizer::RunDrawPacket(void* user, const u8* payload, u32 bytes) {
    static_cast<Rasterizer*>(user)->ExecDrawPacket(payload, bytes);
}

void Rasterizer::ExecDrawPacket(const u8* payload, u32 bytes) {
    ASSERT(bytes >= sizeof(DrawPacketHeader));
    const auto* hdr = reinterpret_cast<const DrawPacketHeader*>(payload);
#if defined(T8_DRAW_PIPE) &&                                                                       \
    (defined(T8_DRAW_PIPE_EOS) || defined(T8_DRAW_PIPE_COHERENCE) || defined(T8_OCCLUSION_QUERY))
    if (hdr->kind == 1) {
        ASSERT(bytes >= sizeof(DrawPacketHeader) + sizeof(DrawCallbackHeader));
        const auto* cb =
            reinterpret_cast<const DrawCallbackHeader*>(payload + sizeof(DrawPacketHeader));
        ASSERT(cb->arg_offset >= sizeof(DrawPacketHeader) + sizeof(DrawCallbackHeader));
        ASSERT(size_t{cb->arg_offset} + cb->arg_bytes <= bytes);
        if (cb->fn) {
            void* arg_ptr =
                cb->arg_bytes > 0 ? const_cast<u8*>(payload + cb->arg_offset) : nullptr;
            cb->fn(arg_ptr);
        }
        return;
    }
#endif
    size_t off = sizeof(DrawPacketHeader);

    const auto* stage_hdrs = reinterpret_cast<const DrawStageHeader*>(payload + off);
    off += size_t{hdr->num_stages} * sizeof(DrawStageHeader);

    const auto* reg_words = reinterpret_cast<const u32*>(payload + off);
    off += size_t{hdr->num_blocks} * AmdGpu::RegDirty::BlockWords * sizeof(u32);

    const auto* ud_words = reinterpret_cast<const u32*>(payload + off);
    off += size_t{hdr->total_ud_words} * sizeof(u32);

    const auto* block_ids = reinterpret_cast<const u16*>(payload + off);

    if (hdr->reg_reset) {
        pipe_regs.SetDefaults();
    }
    for (u32 i = 0; i < hdr->num_blocks; ++i) {
        const u32 block = block_ids[i];
        std::memcpy(pipe_regs.reg_array.data() + block * AmdGpu::RegDirty::BlockWords,
                    reg_words + size_t{i} * AmdGpu::RegDirty::BlockWords,
                    AmdGpu::RegDirty::BlockWords * sizeof(u32));
    }

    pipe_rt_gen = hdr->rt_gen;
    pipe_last_cb_extent = hdr->last_cb_extent;
    pipe_last_db_extent = hdr->last_db_extent;

    ASSERT(hdr->num_stages <= Shader::Info::MaxUdSnapshots);
    const u32* ud_cur = ud_words;
    for (u32 i = 0; i < hdr->num_stages; ++i) {
        const auto& sh = stage_hdrs[i];
        const u32* ud_ptr = ud_cur;
        ud_cur += sh.user_data_words;
        const u32* flat_ptr = ud_cur;
        ud_cur += sh.flat_words;
        Shader::Info::ud_snapshots[i] = {
            .info = sh.info,
            .user_data = ud_ptr,
            .user_data_size = sh.user_data_words,
            .flat = flat_ptr,
            .flat_size = sh.flat_words,
            .pgm_base = sh.pgm_base,
        };
    }
    Shader::Info::num_ud_snapshots = hdr->num_stages;
    struct UdGuard {
        ~UdGuard() {
            Shader::Info::num_ud_snapshots = 0;
        }
    } ud_guard;

    RecordDraw(hdr->is_indexed != 0, hdr->index_offset, hdr->pipeline);
}

} // namespace Vulkan
#endif
