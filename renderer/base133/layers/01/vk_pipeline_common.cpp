// SPDX-FileCopyrightText: Copyright 2024 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include <algorithm>
#include <cstring>

#include <boost/container/static_vector.hpp>

#include "shader_recompiler/resource.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_pipeline_cache.h"
#include "video_core/renderer_vulkan/vk_pipeline_common.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"

#include "commands116.h"
namespace Vulkan {

Pipeline::Pipeline(const Instance& instance_, Scheduler& scheduler_, DescriptorHeap& desc_heap_,
                   const Shader::Profile& profile_, vk::PipelineCache pipeline_cache,
                   bool is_compute_ /*= false*/)
    : instance{instance_}, scheduler{scheduler_}, desc_heap{desc_heap_}, profile{profile_},
      is_compute{is_compute_} {}

Pipeline::~Pipeline() = default;

void Pipeline::BindResources(DescriptorWrites& set_writes, const BufferBarriers& buffer_barriers,
                             const Shader::PushData& push_data) const {
    const auto cmdbuf = scheduler.CommandBuffer();
    const u64 current_tick = scheduler.CurrentTick();
    const auto bind_point =
        IsCompute() ? vk::PipelineBindPoint::eCompute : vk::PipelineBindPoint::eGraphics;

    if (!buffer_barriers.empty()) {
        const auto dependencies = vk::DependencyInfo{
            .dependencyFlags = vk::DependencyFlagBits::eByRegion,
            .bufferMemoryBarrierCount = u32(buffer_barriers.size()),
            .pBufferMemoryBarriers = buffer_barriers.data(),
        };
        scheduler.EndRendering();
        Blackbox116::Command(cmdbuf).pipelineBarrier2(dependencies);
    }

    auto& bind_cache = scheduler.GetResourceBindCache();
    if (bind_cache.cmdbuf != cmdbuf || bind_cache.tick != current_tick ||
        bind_cache.pipeline_layout != *pipeline_layout) {
        bind_cache.cmdbuf = cmdbuf;
        bind_cache.tick = current_tick;
        bind_cache.pipeline_layout = *pipeline_layout;
        bind_cache.has_push_constants = false;
        bind_cache.has_push_descriptors = false;
    }

    const auto stage_flags = IsCompute() ? vk::ShaderStageFlagBits::eCompute : AllGraphicsStageBits;
    static_assert(sizeof(push_data) <= sizeof(bind_cache.push_const_bytes));
    if (!bind_cache.has_push_constants || bind_cache.push_const_stages != stage_flags ||
        bind_cache.push_const_size != sizeof(push_data) ||
        std::memcmp(bind_cache.push_const_bytes.data(), &push_data, sizeof(push_data)) != 0) {
        cmdbuf.pushConstants(*pipeline_layout, stage_flags, 0u, sizeof(push_data), &push_data);
        std::memcpy(bind_cache.push_const_bytes.data(), &push_data, sizeof(push_data));
        bind_cache.push_const_stages = stage_flags;
        bind_cache.push_const_size = sizeof(push_data);
        bind_cache.has_push_constants = true;
    }

    // Bind descriptor set.
    if (set_writes.empty()) {
        return;
    }

    if (uses_push_descriptors) {
        bool descriptors_match =
            bind_cache.has_push_descriptors && bind_cache.desc_bind_point == bind_point &&
            bind_cache.desc_writes.size() == set_writes.size();
        if (descriptors_match) {
            size_t img_idx = 0;
            size_t buf_idx = 0;
            size_t tex_idx = 0;
            for (size_t i = 0; i < set_writes.size(); ++i) {
                const auto& w = set_writes[i];
                const auto& cw = bind_cache.desc_writes[i];
                if (w.pNext != nullptr || w.dstBinding != cw.dst_binding ||
                    w.dstArrayElement != cw.dst_array_element ||
                    w.descriptorCount != cw.descriptor_count ||
                    w.descriptorType != cw.descriptor_type) {
                    descriptors_match = false;
                    break;
                }
                if (w.pImageInfo != nullptr) {
                    if (img_idx + w.descriptorCount > bind_cache.image_infos.size() ||
                        !std::equal(w.pImageInfo, w.pImageInfo + w.descriptorCount,
                                    bind_cache.image_infos.begin() + img_idx)) {
                        descriptors_match = false;
                        break;
                    }
                    img_idx += w.descriptorCount;
                } else if (w.pBufferInfo != nullptr) {
                    if (buf_idx + w.descriptorCount > bind_cache.buffer_infos.size() ||
                        !std::equal(w.pBufferInfo, w.pBufferInfo + w.descriptorCount,
                                    bind_cache.buffer_infos.begin() + buf_idx)) {
                        descriptors_match = false;
                        break;
                    }
                    buf_idx += w.descriptorCount;
                } else if (w.pTexelBufferView != nullptr) {
                    if (tex_idx + w.descriptorCount > bind_cache.texel_views.size() ||
                        !std::equal(w.pTexelBufferView, w.pTexelBufferView + w.descriptorCount,
                                    bind_cache.texel_views.begin() + tex_idx)) {
                        descriptors_match = false;
                        break;
                    }
                    tex_idx += w.descriptorCount;
                }
            }
            if (img_idx != bind_cache.image_infos.size() ||
                buf_idx != bind_cache.buffer_infos.size() ||
                tex_idx != bind_cache.texel_views.size()) {
                descriptors_match = false;
            }
        }
        if (descriptors_match) {
            return;
        }

        cmdbuf.pushDescriptorSetKHR(bind_point, *pipeline_layout, 0, set_writes);

        bind_cache.desc_writes.clear();
        bind_cache.image_infos.clear();
        bind_cache.buffer_infos.clear();
        bind_cache.texel_views.clear();
        bool cacheable = true;
        for (const auto& w : set_writes) {
            if (w.pNext != nullptr) {
                cacheable = false;
                break;
            }
            bind_cache.desc_writes.push_back({
                .dst_binding = w.dstBinding,
                .dst_array_element = w.dstArrayElement,
                .descriptor_count = w.descriptorCount,
                .descriptor_type = w.descriptorType,
            });
            if (w.pImageInfo != nullptr) {
                bind_cache.image_infos.insert(bind_cache.image_infos.end(), w.pImageInfo,
                                              w.pImageInfo + w.descriptorCount);
            } else if (w.pBufferInfo != nullptr) {
                bind_cache.buffer_infos.insert(bind_cache.buffer_infos.end(), w.pBufferInfo,
                                               w.pBufferInfo + w.descriptorCount);
            } else if (w.pTexelBufferView != nullptr) {
                bind_cache.texel_views.insert(bind_cache.texel_views.end(), w.pTexelBufferView,
                                              w.pTexelBufferView + w.descriptorCount);
            }
        }
        bind_cache.desc_bind_point = bind_point;
        bind_cache.has_push_descriptors = cacheable;
        return;
    }

    bind_cache.has_push_descriptors = false;

    const auto desc_set = desc_heap.Commit(*desc_layout);
    for (auto& set_write : set_writes) {
        set_write.dstSet = desc_set;
    }
    instance.GetDevice().updateDescriptorSets(set_writes, {});
    cmdbuf.bindDescriptorSets(bind_point, *pipeline_layout, 0, desc_set, {});
}

std::string Pipeline::GetDebugString() const {
    std::string stage_desc;
    for (const auto& stage : stages) {
        if (stage) {
            const auto shader_name = PipelineCache::GetShaderName(stage->stage, stage->pgm_hash);
            if (stage_desc.empty()) {
                stage_desc = shader_name;
            } else {
                stage_desc = fmt::format("{},{}", stage_desc, shader_name);
            }
        }
    }
    return stage_desc;
}

} // namespace Vulkan
