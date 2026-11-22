// Integration of the upstream CompileModule / DispatchDirect sequence.
// Copyright shadPS4 Emulator Project, GPL-2.0-or-later.
// https://github.com/shadps4-emu/shadPS4 (9ac8b23). No HLE/copy heuristics are called.
#pragma once
#include "guest_memory.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/recompiler.h"
#include "video_core/amdgpu/regs.h"
#include "video_core/buffer_cache/buffer.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_resource_pool.h"
#include "video_core/renderer_vulkan/vk_runtime.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/texture_cache/blit_helper.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>
#include <xxhash.h>
struct CaseReader {
    std::vector<uint8_t> bytes;
    size_t pos = 0;
    explicit CaseReader(const char *name) {
        std::ifstream f(name, std::ios::binary | std::ios::ate);
        auto n = f.tellg();
        if (!f || n < 0 || n > 4 * 1024 * 1024)
            throw std::runtime_error("case size");
        bytes.resize(size_t(n));
        f.seekg(0);
        f.read((char *)bytes.data(), bytes.size());
    }
    void Take(void *dst, size_t n) {
        if (n > bytes.size() - pos)
            throw std::runtime_error("case truncated");
        memcpy(dst, bytes.data() + pos, n);
        pos += n;
    }
    uint32_t U32() {
        uint32_t v;
        Take(&v, 4);
        return v;
    }
    uint64_t U64() {
        uint64_t v;
        Take(&v, 8);
        return v;
    }
    std::string Str() {
        auto n = U32();
        if (n > 4096 || n > bytes.size() - pos)
            throw std::runtime_error("case string");
        std::string s((char *)bytes.data() + pos, n);
        pos += n;
        return s;
    }
};
struct CompiledCs {
    CaseReader reader;
    std::string key;
    AmdGpu::Regs regs{};
    std::shared_ptr<std::vector<uint8_t>> code;
    Shader::Info info;
    Shader::Profile profile{};
    Shader::Pools pools;
    vk::UniqueShaderModule module;
    std::array<vk::DescriptorPoolSize, 1> poolsizes{
        {vk::DescriptorPoolSize{vk::DescriptorType::eStorageBuffer, 64}}};
    std::unique_ptr<Vulkan::DescriptorHeap> heap;
    vk::UniquePipelineCache cache;
    std::unique_ptr<Vulkan::ComputePipeline> pipeline;
    CompiledCs(const char *request, const Vulkan::Instance &instance, Vulkan::Scheduler &scheduler)
        : reader(request) {
        key = reader.Str();
        reader.Str();
        reader.Str();
        reader.Str();
        if (reader.U32() != 6 || reader.U32() != 5)
            throw std::runtime_error("case is not compute");
        reader.U32();
        auto n = reader.U32();
        if (n != AmdGpu::Regs::NumRegs)
            throw std::runtime_error("register layout mismatch");
        reader.Take(regs.reg_array.data(), n * 4);
        auto &cs = regs.cs_program;
        auto code_addr = cs.Address<uint64_t>();
        Me1::GuestMemory guest;
        n = reader.U32();
        if (n > 4096)
            throw std::runtime_error("reads limit");
        for (uint32_t i = 0; i < n; ++i) {
            auto addr = reader.U64();
            auto size = reader.U32();
            auto ok = reader.U32();
            if (size > 1024 * 1024)
                throw std::runtime_error("read limit");
            if (ok) {
                auto data = std::make_shared<std::vector<uint8_t>>(size);
                reader.Take(data->data(), size);
                if (addr == code_addr && size > 8) {
                    if (code)
                        throw std::runtime_error("duplicate full code");
                    code = data;
                }
            }
        }
        if (!code || code->size() % 4 || reader.pos != reader.bytes.size())
            throw std::runtime_error("missing bounded code");
        guest.Map(code_addr, code);
        auto code_span = guest.Translate(code_addr, code->size());
        Shader::ShaderParams params{
            .user_data = cs.user_data,
            .code = std::span((const uint32_t *)code_span.data(), code_span.size() / 4),
            .hash = XXH3_64bits(code_span.data(), code_span.size())};
        info = Shader::Info(Shader::HwStage::Compute, Shader::SwStage::Compute, params);
        info.pgm_base = code_addr;
        Shader::RuntimeInfo rt{};
        rt.hw_stage = Shader::HwStage::Compute;
        rt.sw_stage = Shader::SwStage::Compute;
        rt.props.num_user_data = cs.settings.num_user_regs;
        rt.props.num_allocated_vgprs = cs.settings.num_vgprs * 4;
        rt.props.fp_denorm_mode32 = cs.settings.fp_denorm_mode32;
        rt.props.fp_denorm_mode16_64 = cs.settings.fp_denorm_mode64;
        rt.props.fp_round_mode32 = cs.settings.fp_round_mode32;
        rt.props.fp_round_mode16_64 = cs.settings.fp_round_mode64;
        rt.props.dx10_clamp = cs.settings.dx10_clamp;
        rt.hw.cs.workgroup_size = {cs.num_thread_x.full, cs.num_thread_y.full,
                                   cs.num_thread_z.full};
        rt.hw.cs.tgid_enable = {cs.IsTgidEnabled(0), cs.IsTgidEnabled(1), cs.IsTgidEnabled(2)};
        rt.hw.cs.shared_memory_size = cs.SharedMemSize();
        profile.supported_spirv = 0x00010600;
        profile.subgroup_size = instance.SubgroupSize();
        profile.support_int64 = instance.IsShaderInt64Supported();
        profile.needs_buffer_offsets = false;
        auto program = Shader::TranslateProgram(params.code, pools, info, rt, profile);
        if (info.srt_info.walker_func || !info.images.empty() || !info.samplers.empty())
            throw std::runtime_error("first cut only supports inline buffer descriptors");
        info.RefreshFlatBuf();
        Shader::Backend::Bindings bindings{};
        auto spv = Shader::Backend::SPIRV::EmitSPIRV(profile, rt, program, bindings);
        {
            std::ofstream f("cs-original.spv", std::ios::binary);
            f.write((char *)spv.data(), spv.size() * 4);
        }
        const auto device = instance.GetDevice();
        auto made_module =
            device.createShaderModuleUnique({.codeSize = spv.size() * 4, .pCode = spv.data()});
        if (made_module.result != vk::Result::eSuccess)
            throw std::runtime_error("shader module");
        module = std::move(made_module.value);
        heap = std::make_unique<Vulkan::DescriptorHeap>(instance, scheduler.GetWorkSemaphore(),
                                                        poolsizes);
        auto made_cache = device.createPipelineCacheUnique({});
        if (made_cache.result != vk::Result::eSuccess)
            throw std::runtime_error("pipeline cache");
        cache = std::move(made_cache.value);
        Vulkan::ComputePipeline::SerializationSupport serial{};
        pipeline = std::make_unique<Vulkan::ComputePipeline>(instance, scheduler, *heap, profile,
                                                             *cache, Vulkan::ComputePipelineKey{},
                                                             info, *module, serial, false);
    }
};
void ComputeCase(const Vulkan::Instance &instance, Vulkan::Scheduler &scheduler,
                 Vulkan::Runtime &runtime, const char *request, const char *constant_file) {
    CompiledCs compiled(request, instance, scheduler);
    auto &info = compiled.info;
    auto &key = compiled.key;
    auto &pipeline = *compiled.pipeline;
    const auto device = instance.GetDevice();
    Me1::GuestMemory guest;
    std::vector<std::unique_ptr<VideoCore::Buffer>> buffers;
    std::vector<vk::DescriptorBufferInfo> descs;
    descs.reserve(info.buffers.size());
    std::vector<std::shared_ptr<std::vector<uint8_t>>> inputs;
    std::vector<bool> written;
    for (const auto &resource : info.buffers) {
        uint64_t address = 0;
        auto data = std::make_shared<std::vector<uint8_t>>();
        if (resource.buffer_type == Shader::BufferType::Flatbuf) {
            data->resize(info.flattened_ud_buf.size() * 4);
            memcpy(data->data(), info.flattened_ud_buf.data(), data->size());
        } else if (!resource.IsSpecial()) {
            auto sharp = resource.GetSharp(info);
            address = sharp.base_address;
            auto size = sharp.GetSize();
            if (!address || !size || size > 16 * 1024 * 1024)
                throw std::runtime_error("guest buffer extent");
            data->resize(size);
            if (resource.is_written)
                std::fill(data->begin(), data->end(), 0xcd);
            else if (size > 4096) {
                for (size_t i = 0; i < size; ++i)
                    (*data)[i] = uint8_t((i * 37 + 11) ^ (i >> 8));
            } else {
                std::ifstream f(constant_file, std::ios::binary);
                if (!f.read((char *)data->data(), size))
                    throw std::runtime_error("constant input missing");
            }
            guest.Map(address, data);
            printf("CS_RESOURCE binding=%zu guest=0x%llx bytes=%zu written=%d\n", buffers.size(),
                   (unsigned long long)address, data->size(), int(resource.is_written));
        } else
            throw std::runtime_error("unsupported special buffer; dummy resources forbidden");
        auto gpu = std::make_unique<VideoCore::Buffer>(instance, address, data->size(),
                                                       VideoCore::MemoryType::HostCached,
                                                       "CS actual resource");
        if (address) {
            auto span = guest.Translate(address, data->size());
            memcpy(gpu->mapped_data.data(), span.data(), span.size());
        } else
            memcpy(gpu->mapped_data.data(), data->data(), data->size());
        gpu->Flush(0, data->size());
        runtime.AccessBuffer(gpu.get(), 0, data->size(), vk::PipelineStageFlagBits2::eHost,
                             vk::AccessFlagBits2::eHostWrite);
        descs.push_back({gpu->Handle(), 0, data->size()});
        inputs.push_back(data);
        written.push_back(resource.is_written);
        buffers.push_back(std::move(gpu));
    }
    Vulkan::Pipeline::DescriptorWrites writes;
    for (size_t i = 0; i < buffers.size(); ++i) {
        writes.push_back({.dstBinding = uint32_t(i),
                          .descriptorCount = 1,
                          .descriptorType = vk::DescriptorType::eStorageBuffer,
                          .pBufferInfo = &descs[i]});
        runtime.IsBufferAccessed(buffers[i].get(), 0, inputs[i]->size(), true);
    }
    runtime.FlushBarriers();
    scheduler.EndRendering();
    const vk::MemoryBarrier2 host_to_compute{
        .srcStageMask = vk::PipelineStageFlagBits2::eHost,
        .srcAccessMask = vk::AccessFlagBits2::eHostWrite,
        .dstStageMask = vk::PipelineStageFlagBits2::eComputeShader,
        .dstAccessMask = vk::AccessFlagBits2::eShaderRead | vk::AccessFlagBits2::eShaderWrite};
    scheduler.CommandBuffer().pipelineBarrier2(
        vk::DependencyInfo{.memoryBarrierCount = 1, .pMemoryBarriers = &host_to_compute});
    Shader::PushData push{};
    pipeline.BindResources(writes, push);
    auto cmd = scheduler.CommandBuffer();
    cmd.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline.Handle());
    if (!std::getenv("ME1_F32_SKIP_DISPATCH"))
        cmd.dispatch(1, 1, 1);
    for (size_t i = 0; i < buffers.size(); ++i)
        runtime.AccessBuffer(
            buffers[i].get(), 0, inputs[i]->size(), vk::PipelineStageFlagBits2::eComputeShader,
            written[i] ? vk::AccessFlagBits2::eShaderWrite : vk::AccessFlagBits2::eShaderRead);
    runtime.FlushBarriers();
    const vk::MemoryBarrier2 compute_to_host{.srcStageMask =
                                                 vk::PipelineStageFlagBits2::eComputeShader,
                                             .srcAccessMask = vk::AccessFlagBits2::eShaderWrite,
                                             .dstStageMask = vk::PipelineStageFlagBits2::eHost,
                                             .dstAccessMask = vk::AccessFlagBits2::eHostRead};
    scheduler.CommandBuffer().pipelineBarrier2(
        vk::DependencyInfo{.memoryBarrierCount = 1, .pMemoryBarriers = &compute_to_host});
    scheduler.Finish();
    size_t checked = 0;
    for (size_t i = 0; i < buffers.size(); ++i)
        if (written[i]) {
            buffers[i]->Invalidate(0, inputs[i]->size());
            std::ofstream f("cs-output.bin", std::ios::binary);
            f.write((char *)buffers[i]->mapped_data.data(), inputs[i]->size());
            for (size_t j = 0; j < inputs[i]->size(); ++j) {
                uint8_t expected = j < 64 * 4 ? uint8_t((j * 37 + 11) ^ (j >> 8)) : 0xcd;
                if (buffers[i]->mapped_data[j] != expected)
                    throw std::runtime_error("CS byte comparison failed");
                ++checked;
            }
            const auto sharp = info.buffers[i].GetSharp(info);
            if (!guest.Write(sharp.base_address, buffers[i]->mapped_data.data(), inputs[i]->size()))
                throw std::runtime_error("guest GPU writeback failed");
            if (memcmp(guest.Translate(sharp.base_address, inputs[i]->size()).data(),
                       buffers[i]->mapped_data.data(), inputs[i]->size()))
                throw std::runtime_error("guest GPU writeback mismatch");
        }
    if (!checked)
        throw std::runtime_error("CS has no checked output");
    printf("COMPUTE_CASE_PASS HLE=0 dispatches=1 bytes_checked=%zu resources=%zu key=%s\n", checked,
           buffers.size(), key.c_str());
}
