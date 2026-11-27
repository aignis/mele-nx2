# SPDX-License-Identifier: GPL-3.0-or-later
"""Switch EOP: signal after the GPU tick, without blocking the command processor."""
from pathlib import Path
import sys

def transform(text):
    switch, other = text.split("\n#else\n", 1)
    switch = switch.replace('#ifdef __SWITCH__\n', '#ifdef __SWITCH__\n#include "video_core/renderer_vulkan/vk_common.h"\n#include "video_core/renderer_vulkan/vk_scheduler.h"\n#include "t351_host_import.h"\n#include <atomic>\n#include <memory>\n#include <semaphore>\n#include "t8_diag_switches.h"\n#include "t8_frame_profile.h"\nextern "C" { std::atomic<unsigned long long> t419_eop_finishes{0}; }\n', 1)
    case = switch.index('case PM4ItOpcode::EventWriteEop:')
    start = switch.find('#if defined(ME1_HOST_IMPORT_BUFFERS) && ME1_HOST_IMPORT_BUFFERS\n                if (rasterizer) rasterizer->Finish();', case)
    if start < 0: start = switch.index('                event_eop->SignalFence(', case)
    end = switch.index('                break;', start)
    switch = switch[:start] + r"""
                if (rasterizer) {
                    const auto packet = *event_eop;
                    auto* gpu_rasterizer = rasterizer;
                    auto& scheduler = rasterizer->GetScheduler();
                    if (T8::Diag::Get(T8_DIAG_EOP)==T8_EOP_FINISH) {
                        auto done=std::make_shared<std::binary_semaphore>(0);
                        scheduler.DeferPriorityOperation([done]{done->release();});
                        rasterizer->Flush(); done->acquire(); { T8::Profile::FinishScope site{T8::Profile::FinishSite::Eop}; rasterizer->Finish(); }
                        ++t419_eop_finishes;
                    }
                    scheduler.DeferPriorityOperation([this, packet, gpu_rasterizer] {
                        packet.SignalFence(
                            [this, gpu_rasterizer](void* address, u64 data, u32 size) {
                                auto* memory = Core::Memory::Instance();
                                if (!memory->TryWriteBacking(address, &data, size))
                                    std::memcpy(address, &data, size);
                                std::atomic_thread_fence(std::memory_order_release);
                                const auto offset = T8::GuestOffset(address);
                                SendCommand<false>([gpu_rasterizer, offset, size] {
                                    gpu_rasterizer->InvalidateMemory(offset, size);
                                });
                            },
                            [] { std::atomic_thread_fence(std::memory_order_release); Platform::IrqC::Instance()->Signal(Platform::InterruptId::GfxEop); });
                    });
                    rasterizer->Flush();
                } else {
                    event_eop->SignalFence(
                        [](void* address, u64 data, u32 size) {
                            auto* memory = Core::Memory::Instance();
                            if (!memory->TryWriteBacking(address, &data, size))
                                std::memcpy(address, &data, size);
                            std::atomic_thread_fence(std::memory_order_release);
                        },
                        [] { Platform::IrqC::Instance()->Signal(Platform::InterruptId::GfxEop); });
                }
""" + switch[end:]
    start = switch.index('            release_mem->SignalFence(', switch.index('case PM4ItOpcode::ReleaseMem:'))
    end = switch.index('            break;', start)
    old = switch[start:end]
    switch = switch[:start] + r"""
            if (rasterizer && release_mem->data_sel.Value() != DataSelect::GdsMemStore) {
                const auto packet = *release_mem;
                const auto pipe_id = queue.pipe_id;
                auto* gpu_rasterizer = rasterizer;
                auto& scheduler = rasterizer->GetScheduler();
                    if (T8::Diag::Get(T8_DIAG_EOP)==T8_EOP_FINISH) {
                        auto done=std::make_shared<std::binary_semaphore>(0);
                        scheduler.DeferPriorityOperation([done]{done->release();});
                        rasterizer->Flush(); done->acquire(); { T8::Profile::FinishScope site{T8::Profile::FinishSite::Relmem}; rasterizer->Finish(); }
                        ++t419_eop_finishes;
                    }
                scheduler.DeferPriorityOperation([this, packet, pipe_id, gpu_rasterizer] {
                    u64 data = 0;
                    u32 size = 0;
                    switch (packet.data_sel.Value()) {
                    case DataSelect::None: break;
                    case DataSelect::Data32Low: data = packet.DataDWord(); size = 4; break;
                    case DataSelect::Data64: data = packet.DataQWord(); size = 8; break;
                    case DataSelect::GpuClock64: data = GetGpuClock64(); size = 8; break;
                    case DataSelect::PerfCounter: data = GetGpuPerfCounter(); size = 8; break;
                    default: UNREACHABLE();
                    }
                    if (size) {
                        auto* address = packet.Address<void*>();
                        auto* memory = Core::Memory::Instance();
                        if (!memory->TryWriteBacking(address, &data, size))
                            std::memcpy(address, &data, size);
                        std::atomic_thread_fence(std::memory_order_release);
                        const auto offset = T8::GuestOffset(address);
                        SendCommand<false>([gpu_rasterizer, offset, size] {
                            gpu_rasterizer->InvalidateMemory(offset, size);
                        });
                    } else {
                        std::atomic_thread_fence(std::memory_order_release);
                    }
                    switch (packet.int_sel.Value()) {
                    case InterruptSelect::None: break;
                    case InterruptSelect::IrqUndocumented:
                    case InterruptSelect::IrqWhenWriteConfirm:
                        Platform::IrqC::Instance()->Signal(static_cast<Platform::InterruptId>(pipe_id));
                        break;
                    default: UNREACHABLE();
                    }
                });
                rasterizer->Flush();
            } else {
                if (rasterizer) {
                    auto earlier_done = std::make_shared<std::binary_semaphore>(0);
                    auto& scheduler = rasterizer->GetScheduler();
                    scheduler.DeferPriorityOperation([earlier_done] { earlier_done->release(); });
                    rasterizer->Flush();
                    earlier_done->acquire();
                    { T8::Profile::FinishScope site{T8::Profile::FinishSite::Relmem}; rasterizer->Finish(); }
                    t419_eop_finishes.fetch_add(1, std::memory_order_relaxed);
                }
""" + old + "            }\n" + switch[end:]
    return switch + "\n#else\n" + other

if __name__ == "__main__":
    Path(sys.argv[2]).write_text(transform(Path(sys.argv[1]).read_text()))
