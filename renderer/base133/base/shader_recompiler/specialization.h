// SPDX-FileCopyrightText: Copyright 2024 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <bitset>

#include "common/types.h"
#include "shader_recompiler/backend/bindings.h"
#include "shader_recompiler/frontend/fetch_shader.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/profile.h"

namespace Shader {

struct VsAttribSpecialization {
    u32 divisor{};
    AmdGpu::NumberClass num_class{};
    AmdGpu::CompMapping dst_select{};

    bool operator==(const VsAttribSpecialization&) const = default;
};

struct BufferSpecialization {
    u32 stride : 14;
    u32 is_formatted : 1;
    u32 swizzle_enable : 1;
    u32 data_format : 6;
    u32 num_format : 4;
    u32 index_stride : 2;
    u32 element_size : 2;
    AmdGpu::CompMapping dst_select{};
    AmdGpu::NumberConversion num_conversion{};

    bool operator==(const BufferSpecialization& other) const {
        return stride == other.stride && is_formatted == other.is_formatted &&
               swizzle_enable == other.swizzle_enable &&
               (!is_formatted ||
                (data_format == other.data_format && num_format == other.num_format &&
                 dst_select == other.dst_select && num_conversion == other.num_conversion)) &&
               (!swizzle_enable ||
                (index_stride == other.index_stride && element_size == other.element_size));
    }
};

struct ImageSpecialization {
    AmdGpu::ImageType type = AmdGpu::ImageType::Color2D;
    bool is_integer = false;
    bool is_storage = false;
    bool is_cube = false;
    bool is_srgb = false;
    AmdGpu::CompMapping dst_select{};
    AmdGpu::NumberConversion num_conversion{};
    // FIXME any pipeline cache changes needed?
    u32 num_bindings = 0;

    bool operator==(const ImageSpecialization&) const = default;
};

struct FMaskSpecialization {
    u32 width;
    u32 height;

    bool operator==(const FMaskSpecialization&) const = default;
};

struct SamplerSpecialization {
    u8 force_unnormalized : 1;
    u8 force_degamma : 1;

    bool operator==(const SamplerSpecialization&) const = default;
};

/**
 * Alongside runtime information, this structure also checks bound resources
 * for compatibility. Can be used as a key for storing shader permutations.
 * Is separate from runtime information, because resource layout can only be deduced
 * after the first compilation of a module.
 */
struct StageSpecialization {
    static constexpr size_t MaxStageResources = 128;

    const Info* info{};
    RuntimeInfo runtime_info{};
    std::bitset<MaxStageResources> bitset{};
    std::optional<Gcn::FetchShaderData> fetch_shader_data{};
    boost::container::small_vector<VsAttribSpecialization, 32> vs_attribs;
    boost::container::small_vector<BufferSpecialization, 16> buffers;
    boost::container::small_vector<ImageSpecialization, 16> images;
    boost::container::small_vector<FMaskSpecialization, 8> fmasks;
    boost::container::small_vector<SamplerSpecialization, 16> samplers;
    Backend::Bindings start{};

    static VsAttribSpecialization BuildVsAttribSpec(const Gcn::VertexAttribute& desc,
                                                  AmdGpu::Buffer sharp,
                                                  const RuntimeInfo& rt_info) noexcept {
        VsAttribSpecialization spec{};
        using InstanceIdType = Shader::Gcn::VertexAttribute::InstanceIdType;
        if (const auto step_rate = desc.GetStepRate(); step_rate != InstanceIdType::None) {
            spec.divisor = step_rate == InstanceIdType::OverStepRate0
                               ? rt_info.vs_info.step_rate_0
                               : (step_rate == InstanceIdType::OverStepRate1
                                      ? rt_info.vs_info.step_rate_1
                                      : 1);
        }
        spec.num_class = AmdGpu::GetNumberClass(sharp.GetNumberFmt());
        spec.dst_select = sharp.DstSelect();
        return spec;
    }

    static BufferSpecialization BuildBufferSpec(const BufferResource& desc,
                                              AmdGpu::Buffer sharp) noexcept {
        BufferSpecialization spec{};
        spec.stride = sharp.GetStride();
        spec.is_formatted = desc.is_formatted;
        spec.swizzle_enable = sharp.swizzle_enable;
        if (spec.is_formatted) {
            spec.data_format = static_cast<u32>(sharp.GetDataFmt());
            spec.num_format = static_cast<u32>(sharp.GetNumberFmt());
            spec.dst_select = sharp.DstSelect();
            spec.num_conversion = sharp.GetNumberConversion();
        }
        if (spec.swizzle_enable) {
            spec.index_stride = sharp.index_stride;
            spec.element_size = sharp.element_size;
        }
        return spec;
    }

    static ImageSpecialization BuildImageSpec(const ImageResource& desc, AmdGpu::Image sharp,
                                            const Info& live_info) noexcept {
        ImageSpecialization spec{};
        spec.type = sharp.GetViewType(desc.is_array);
        spec.is_integer = AmdGpu::IsInteger(sharp.GetNumberFmt());
        spec.is_storage = desc.is_written;
        spec.is_cube = sharp.IsCube();
        if (spec.is_storage) {
            spec.dst_select = sharp.DstSelect();
        } else {
            spec.is_srgb = sharp.GetNumberFmt() == AmdGpu::NumberFormat::Srgb;
        }
        spec.num_conversion = sharp.GetNumberConversion();
        spec.num_bindings = desc.NumBindings(live_info);
        return spec;
    }

    static FMaskSpecialization BuildFMaskSpec(AmdGpu::Image sharp) noexcept {
        FMaskSpecialization spec{};
        spec.width = sharp.width;
        spec.height = sharp.height;
        return spec;
    }

    static SamplerSpecialization BuildSamplerSpec(AmdGpu::Sampler sharp) noexcept {
        SamplerSpecialization spec{};
        spec.force_unnormalized = sharp.force_unnormalized;
        spec.force_degamma = sharp.force_degamma;
        return spec;
    }

    StageSpecialization() = default;
    StageSpecialization(const Info& info_, RuntimeInfo runtime_info_, const Profile& profile_,
                        Backend::Bindings start_)
        : info{&info_}, runtime_info{runtime_info_}, start{start_} {
        fetch_shader_data = Gcn::ParseFetchShader(info_);
        if (info_.stage == Stage::Vertex && fetch_shader_data) {
            // Specialize shader on VS input number types to follow spec.
            ForEachSharp(vs_attribs, fetch_shader_data->attributes,
                         [this](auto& spec, const auto& desc, AmdGpu::Buffer sharp) {
                             spec = BuildVsAttribSpec(desc, sharp, runtime_info);
                         });
        }
        u32 binding{};
        ForEachSharp(binding, buffers, info->buffers,
                     [](auto& spec, const auto& desc, AmdGpu::Buffer sharp) {
                         spec = BuildBufferSpec(desc, sharp);
                     });
        ForEachSharp(binding, images, info->images,
                     [&](auto& spec, const auto& desc, AmdGpu::Image sharp) {
                         spec = BuildImageSpec(desc, sharp, *info);
                     });
        ForEachSharp(binding, fmasks, info->fmasks,
                     [](auto& spec, const auto&, AmdGpu::Image sharp) {
                         spec = BuildFMaskSpec(sharp);
                     });
        ForEachSharp(samplers, info->samplers,
                     [](auto& spec, const auto&, AmdGpu::Sampler sharp) {
                         spec = BuildSamplerSpec(sharp);
                     });

        // Initialize runtime_info fields that rely on analysis in tessellation passes
        if (info->l_stage == LogicalStage::TessellationControl ||
            info->l_stage == LogicalStage::TessellationEval) {
            TessellationDataConstantBuffer tess_constants{};
            info->ReadTessConstantBuffer(tess_constants);
            runtime_info.InitFromTessConstants(tess_constants);
        }
    }

    void ForEachSharp(auto& spec_list, auto& desc_list, auto&& func) {
        for (const auto& desc : desc_list) {
            auto& spec = spec_list.emplace_back();
            const auto sharp = desc.GetSharp(*info);
            if (!sharp) {
                continue;
            }
            func(spec, desc, sharp);
        }
    }

    void ForEachSharp(u32& binding, auto& spec_list, auto& desc_list, auto&& func) {
        for (const auto& desc : desc_list) {
            auto& spec = spec_list.emplace_back();
            const auto sharp = desc.GetSharp(*info);
            if (!sharp) {
                binding++;
                continue;
            }
            bitset.set(binding++);
            func(spec, desc, sharp);
        }
    }

    [[nodiscard]] bool Valid() const {
        return info != nullptr;
    }

    [[nodiscard]] bool MatchesInfo(
        const Info& live_info,
        const std::optional<Gcn::FetchShaderData>& pre_parsed_fs = std::nullopt) const noexcept {
        if (!Valid()) {
            return false;
        }
        const auto parsed_fs =
            pre_parsed_fs.has_value() ? pre_parsed_fs : Gcn::ParseFetchShader(live_info);
        if (parsed_fs != fetch_shader_data) {
            return false;
        }
        if (live_info.stage == Stage::Vertex && parsed_fs) {
            if (parsed_fs->attributes.size() != vs_attribs.size()) {
                return false;
            }
            for (size_t i = 0; i < parsed_fs->attributes.size(); ++i) {
                const auto& desc = parsed_fs->attributes[i];
                const auto sharp = desc.GetSharp(live_info);
                const auto spec = sharp ? BuildVsAttribSpec(desc, sharp, runtime_info)
                                        : VsAttribSpecialization{};
                if (!(spec == vs_attribs[i])) {
                    return false;
                }
            }
        }
        if (live_info.buffers.size() != buffers.size() ||
            live_info.images.size() != images.size() ||
            live_info.fmasks.size() != fmasks.size() ||
            live_info.samplers.size() != samplers.size()) {
            return false;
        }
        u32 binding{};
        for (size_t i = 0; i < live_info.buffers.size(); ++i) {
            const auto& desc = live_info.buffers[i];
            const auto sharp = desc.GetSharp(live_info);
            const bool active = static_cast<bool>(sharp);
            if (active != bitset[binding++]) {
                return false;
            }
            if (active && !(BuildBufferSpec(desc, sharp) == buffers[i])) {
                return false;
            }
        }
        for (size_t i = 0; i < live_info.images.size(); ++i) {
            const auto& desc = live_info.images[i];
            const auto sharp = desc.GetSharp(live_info);
            const bool active = static_cast<bool>(sharp);
            if (active != bitset[binding++]) {
                return false;
            }
            if (active && !(BuildImageSpec(desc, sharp, live_info) == images[i])) {
                return false;
            }
        }
        for (size_t i = 0; i < live_info.fmasks.size(); ++i) {
            const auto& desc = live_info.fmasks[i];
            const auto sharp = desc.GetSharp(live_info);
            const bool active = static_cast<bool>(sharp);
            if (active != bitset[binding++]) {
                return false;
            }
            if (active && !(BuildFMaskSpec(sharp) == fmasks[i])) {
                return false;
            }
        }
        for (size_t i = 0; i < live_info.samplers.size(); ++i) {
            const auto& desc = live_info.samplers[i];
            const auto sharp = desc.GetSharp(live_info);
            const auto spec = sharp ? BuildSamplerSpec(sharp) : SamplerSpecialization{};
            if (!(spec == samplers[i])) {
                return false;
            }
        }
        return true;
    }

    bool operator==(const StageSpecialization& other) const {
        if (!Valid()) {
            return false;
        }

        if (vs_attribs != other.vs_attribs) {
            return false;
        }

        if (runtime_info != other.runtime_info) {
            return false;
        }

        if (fetch_shader_data != other.fetch_shader_data) {
            return false;
        }

        if (fmasks != other.fmasks) {
            return false;
        }

        // For VS which only generates geometry and doesn't have any inputs, its start
        // bindings still may change as they depend on previously processed FS. The check below
        // handles this case and prevents generation of redundant permutations. This is also safe
        // for other types of shaders with no bindings.
        if (bitset.none() && other.bitset.none()) {
            return true;
        }

        if (start != other.start) {
            return false;
        }

        u32 binding{};
        for (u32 i = 0; i < buffers.size(); i++) {
            if (other.bitset[binding++] && buffers[i] != other.buffers[i]) {
                return false;
            }
        }
        for (u32 i = 0; i < images.size(); i++) {
            if (other.bitset[binding++] && images[i] != other.images[i]) {
                return false;
            }
        }

        for (u32 i = 0; i < samplers.size(); i++) {
            if (samplers[i] != other.samplers[i]) {
                return false;
            }
        }
        return true;
    }

    void Serialize(Serialization::Archive& ar) const;
    bool Deserialize(Serialization::Archive& ar);
};

} // namespace Shader
