#include "fixture_bank.h"
#include "guest_memory.h"
#include "video_core/buffer_cache/buffer.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_runtime.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/texture_cache/blit_helper.h"
#include <array>
#include <cstdio>
int main(int argc, char **argv) {
    try {
        Me1::GuestMemory memory;
        auto backing = std::make_shared<std::vector<uint8_t>>(8192, 0);
        const uint64_t guest = 0x1234000000;
        memory.Map(guest, backing);
        backing.reset();
        if (reinterpret_cast<uintptr_t>(memory.Translate(guest, 1).data()) == guest)
            throw std::runtime_error("test requires nonidentity mapping");
        uint32_t value = 0x12345678, out = 0;
        if (!memory.Write(guest + 4094, &value, 4) || !memory.Read(guest + 4094, &out, 4) ||
            out != value)
            throw std::runtime_error("valid guest read/write");
        if (memory.Read(guest - 1, &out, 4) || memory.Write(guest + 8190, &value, 4) ||
            memory.Read(UINT64_MAX - 1, &out, 4) || memory.Read(guest + 8192, &out, 1))
            throw std::runtime_error("invalid guest range accepted");
        if (memory.Read(guest, &out, 0))
            throw std::runtime_error("zero range accepted");
        bool overlap_rejected = false, overflow_rejected = false;
        try {
            memory.Map(guest + 1, std::make_shared<std::vector<uint8_t>>(16));
        } catch (const std::runtime_error &) {
            overlap_rejected = true;
        }
        try {
            memory.Map(UINT64_MAX - 1, std::make_shared<std::vector<uint8_t>>(16));
        } catch (const std::runtime_error &) {
            overflow_rejected = true;
        }
        if (!overlap_rejected || !overflow_rejected || memory.Translate(guest + 8191, 1)[0] != 0)
            throw std::runtime_error("mapping guards or partial write");
        printf("GUEST_MEMORY_PASS nonidentity=1 cross_page=1 backing_owned=1 invalid_rejected=7\n");
        fflush(stdout);
        Vulkan::Instance instance(false, false);
        if (!instance.GetDevice())
            throw std::runtime_error("headless device absent");
        printf("OFFSCREEN_DEVICE %s\n",
               instance.GetPhysicalDevice().getProperties().deviceName.data());
        Vulkan::Scheduler scheduler(instance);
        Vulkan::Runtime runtime(instance, scheduler);
        scheduler.SetSubmitCallback([&](Vulkan::SubmitInfo &) { runtime.FlushBarriers(); });
        {
            VideoCore::Buffer buffer(instance, guest, 8192, VideoCore::MemoryType::HostCached,
                                     "F32 guest backing test");
            runtime.FillBuffer(&buffer, 0, 8192, 0x76543210);
            scheduler.Finish();
            buffer.Invalidate(0, 8192);
            for (size_t i = 0; i < 8192; i += 4) {
                uint32_t word;
                memcpy(&word, buffer.mapped_data.data() + i, 4);
                if (word != 0x76543210)
                    throw std::runtime_error("GPU readback mismatch");
            }
            if (!memory.Write(guest, buffer.mapped_data.data(), 8192))
                throw std::runtime_error("GPU writeback range");
        }
        if (argc == 2)
            RunFixture(instance, scheduler, runtime, argv[1]);
        if (argc == 3)
            ComputeCase(instance, scheduler, runtime, argv[1], argv[2]);
        scheduler.Finish();
        printf("OFFSCREEN_BOOTSTRAP_PASS upstream=Instance,Scheduler,Runtime,Buffer bytes=8192\n");
        return 0;
    } catch (const std::exception &e) {
        printf("OFFSCREEN_FAIL %s\n", e.what());
        return 1;
    }
}
