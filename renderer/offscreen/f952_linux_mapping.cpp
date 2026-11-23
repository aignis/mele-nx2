// SPDX-License-Identifier: GPL-2.0-or-later
// Linux port of E2's mapping stage. Not a completed visual bank.
#include "core/emulator_settings.h"
#include "core/memory.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "f952_linear_readback.h"
#include <array>
#include <cstdio>
#include <fstream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>

// Compile/link the actual readback helper as part of this target.
auto* e3_readback_contract = &E3::ReadLinearRgba8;

static void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

static void process_maps(const char* phase, bool require_empty) {
    std::ifstream maps("/proc/self/maps");
    require(bool(maps), "cannot read process maps");
    for (std::string line; std::getline(maps, line);) {
        unsigned long long low{}, high{};
        require(std::sscanf(line.c_str(), "%llx-%llx", &low, &high) == 2, "invalid maps line");
        if (low < 0x550000000000ULL && high > 0x400000ULL) {
            std::printf("MAPS phase=%s %s\n", phase, line.c_str());
            require(!require_empty, "managed address range already occupied; do not overwrite");
        }
    }
}

int main(int argc, char** argv) {
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    // The token does not validate E2's evidence. The operator must review the
    // final probe first. No execution is started by CMake or configure scripts.
    if (argc != 2 || std::string(argv[1]) != "--reviewed-e2-device-probe") {
        std::fputs("Refusing run: final E2 probe review is required\n", stderr);
        return 2;
    }
    try {
        std::puts("STAGE mapping_only revision=f952ac20 sdk=declared_FW450_shim");
        process_maps("before_memory", true);
        auto* memory = Core::Memory::Instance();
        struct Region {const char* name; VAddr base; u64 size;};
        const std::array<Region, 3> regions{{
            {"rt_cmask_padding", 0x7fd50000, 0x800000},
            {"eop", 0x40d50000, 0x10000}, {"decoy", 0x90000000, 0x10000}}};
        for (const auto& r : regions) {
            require(memory->IsValidMapping(r.base, r.size), "missing continuous VMA coverage");
            const auto physical = memory->Allocate(0, memory->GetTotalDirectSize(), r.size, 0x10000, 0);
            require(physical != PAddr(-1), "physical allocation failed");
            void* actual = nullptr;
            const auto status = memory->MapMemory(&actual, r.base, r.size,
                Core::MemoryProt::CpuReadWrite | Core::MemoryProt::GpuReadWrite,
                Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,
                Core::VMAType::Direct, r.name, false, physical, 0x10000);
            std::printf("MAP name=%s guest=%llx size=%llx physical=%llx status=%d actual=%p\n",
                r.name, (unsigned long long)r.base, (unsigned long long)r.size,
                (unsigned long long)physical, int(status), actual);
            require(status == 0 && reinterpret_cast<VAddr>(actual) == r.base, "fixed map rejected");
            // Only CMASK/padding and non-RT maps are written by this stage.
            const auto offset = r.base == 0x7fd50000 ? u64(0x7f8000) : u64(0);
            auto* guest = reinterpret_cast<u8*>(r.base + offset);
            auto* backing = memory->GetAddressSpace().BackingBase() + physical + offset;
            guest[0] = 0x31;
            require(backing[0] == 0x31, "guest/backing alias failed");
            backing[1] = 0x72;
            require(guest[1] == 0x72, "backing/guest alias failed");
            std::array<u8, 2> copy{};
            memory->CopySparseMemory(r.base + offset, copy.data(), copy.size());
            require(copy[0] == 0x31 && copy[1] == 0x72, "sparse read failed");
            const std::array<u8, 2> zeros{};
            require(memory->TryWriteBacking(guest, zeros.data(), zeros.size()), "backing write failed");
            require(guest[0] == 0 && guest[1] == 0, "restored bytes mismatch");
        }
        process_maps("after_memory_mapping", false);
        require(!EmulatorSettings.IsNullGPU(), "NullGPU must be disabled");
        Vulkan::Instance instance(false, false);
        Vulkan::Scheduler scheduler(instance);
        auto liverpool = std::make_unique<AmdGpu::Liverpool>();
        liverpool->ReserveCopyBufferSpace();
        {
            Vulkan::Rasterizer raster(instance, scheduler, liverpool.get());
            process_maps("after_renderer", false);
            for (const auto& r : regions)
                require(memory->IsValidMapping(r.base, r.size), "mapping lost after renderer");
            scheduler.Finish();
            liverpool->BindRasterizer(nullptr);
            memory->SetRasterizer(nullptr);
        }
        std::puts("MAPPING_STAGE_ONLY visual_cases=0 readbacks=0 png=0");
        return 2; // Deliberately cannot be mistaken for a visual PASS.
    } catch (const std::exception& error) {
        std::fprintf(stderr, "FAIL %s\n", error.what());
        return 1;
    }
}
