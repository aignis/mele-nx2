// Host unit test for #182 / T4340: DrawPipe ordered coherence (InvalidateMemory, CpSync, ReadMemory).

#if !defined(T8_DRAW_PIPE) || !defined(T8_DRAW_PIPE_COHERENCE)
#error "Compile with -DT8_DRAW_PIPE=1 -DT8_DRAW_PIPE_COHERENCE=1"
#endif

#if defined(__x86_64__) || defined(_M_X64)
#include <x86intrin.h>
#endif

#include <atomic>
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <queue>
#include <semaphore>
#include <string>
#include <thread>
#include <vector>

#include "vk_draw_pipe.h"

void assert_fail_impl() {
    std::abort();
}

[[noreturn]] void unreachable_impl() {
    std::abort();
}

namespace Common {
void SetCurrentThreadName(const char*) {}
std::string GetCurrentThreadName() {
    return "test";
}
namespace Log {
std::unordered_map<std::string_view, std::shared_ptr<spdlog::logger>> ALL_LOGGERS;
} // namespace Log
} // namespace Common

namespace {

struct alignas(8) TestDrawPacketHeader {
    u8 kind{};
    u8 _pad[7]{};
    void (*draw_fn)(void*){};
    void* draw_arg{};
};

struct alignas(8) TestDrawCallbackHeader {
    void (*fn)(void*){};
    u32 arg_bytes{};
    u32 arg_offset{};
};

// Mirrors Rasterizer::InvalidateMemory / CpSync / RunInOrder + BufferCache::ReadMemory.
class CoherenceHarness {
public:
    CoherenceHarness()
        : gpu_thread_id{std::this_thread::get_id()},
          pipe(&HandlePacket, this) {}

    bool IsOnGpuThread() const noexcept {
        return std::this_thread::get_id() == gpu_thread_id;
    }

    template <typename Func>
    void SendCommandSync(Func&& func) {
        ++send_command_calls;
        if (IsOnGpuThread()) {
            func();
            return;
        }
        std::binary_semaphore sem{0};
        {
            std::lock_guard lk{cmd_mtx};
            cmd_queue.emplace([&sem, &func] {
                func();
                sem.release();
            });
        }
        // Only the GPU thread pumps cmd_queue; if Stage A is blocked in DrainDrawPipe(),
        // calling SendCommandSync from Stage B deadlocks.
        sem.acquire();
    }

    void PumpCommandsOnGpuThread() {
        assert(IsOnGpuThread());
        std::queue<std::function<void()>> local;
        {
            std::lock_guard lk{cmd_mtx};
            std::swap(local, cmd_queue);
        }
        while (!local.empty()) {
            local.front()();
            local.pop();
        }
    }

    u64 PostDraw(void (*fn)(void*), void* arg) {
        RecordSpscProducer();
        const u64 pkt = pipe.NextPacket();
        u8* base = pipe.Begin(sizeof(TestDrawPacketHeader));
        auto* hdr = reinterpret_cast<TestDrawPacketHeader*>(base);
        *hdr = {};
        hdr->kind = 0;
        hdr->draw_fn = fn;
        hdr->draw_arg = arg;
        pipe.Commit(sizeof(TestDrawPacketHeader));
        return pkt;
    }

    u64 RunInOrder(void (*fn)(void*), const void* arg, u32 arg_bytes) {
        if (force_run_in_order_zero) {
            return 0;
        }
        if (Vulkan::DrawPipe::OnStageB()) {
            if (fn) {
                fn(const_cast<void*>(arg));
            }
            return 0;
        }
        RecordSpscProducer();
        assert(arg_bytes == 0 || arg != nullptr);
        constexpr size_t base_off = sizeof(TestDrawPacketHeader) + sizeof(TestDrawCallbackHeader);
        constexpr size_t align = 16;
        const size_t max_payload = base_off + (align - 1) + size_t{arg_bytes};

        const u64 pkt = pipe.NextPacket();
        u8* base = pipe.Begin(static_cast<u32>(max_payload));
        auto* hdr = reinterpret_cast<TestDrawPacketHeader*>(base);
        *hdr = {};
        hdr->kind = 1;

        const uintptr_t raw_addr = reinterpret_cast<uintptr_t>(base + base_off);
        const size_t arg_pad = (align - (raw_addr & (align - 1))) & (align - 1);
        const size_t arg_off = base_off + arg_pad;
        const u32 payload_bytes = static_cast<u32>(arg_off + arg_bytes);

        auto* cb = reinterpret_cast<TestDrawCallbackHeader*>(base + sizeof(TestDrawPacketHeader));
        cb->fn = fn;
        cb->arg_bytes = arg_bytes;
        cb->arg_offset = static_cast<u32>(arg_off);

        if (arg_bytes > 0) {
            std::memcpy(base + arg_off, arg, arg_bytes);
        }

        pipe.Commit(payload_bytes);
        return pkt;
    }

    void DrainDrawPipe(u32 reason = Vulkan::DrawPipe::ReasonRasterizer) {
        if (Vulkan::DrawPipe::OnStageB()) {
            return;
        }
        ++sync_drain_calls;
        if (IsOnGpuThread()) {
            pipe.Drain(reason);
        } else {
            // External thread path must never touch SPSC producer fields; wait for Stage B idle.
            while (!pipe.Idle()) {
                std::this_thread::yield();
            }
        }
    }

    void MapRegion(u64 addr, u64 size) {
        std::lock_guard lk{state_mtx};
        mapped_addr = addr;
        mapped_size = size;
    }

    bool IsMapped(u64 addr, u64 size) const {
        std::lock_guard lk{state_mtx};
        return size > 0 && addr >= mapped_addr && addr + size <= mapped_addr + mapped_size;
    }

    void NotifyWrite(u64 addr, u64 size) {
        ++notify_write_calls;
        std::lock_guard lk{state_mtx};
        last_notified_addr = addr;
        last_notified_size = size;
    }

    void BufferReadMemory(u64 addr, u64 size, bool is_write) {
        auto run_read = [this, addr, size, is_write] {
            if (!gpu_modified.load(std::memory_order_acquire)) {
                if (is_write) {
                    cpu_modified.store(true, std::memory_order_release);
                }
                return;
            }
            (void)addr;
            (void)size;
            gpu_modified.store(false, std::memory_order_release);
            if (is_write) {
                cpu_modified.store(true, std::memory_order_release);
            }
        };
        if (Vulkan::DrawPipe::OnStageB()) {
            ++inline_read_memory_calls;
            run_read();
            return;
        }
        SendCommandSync(std::move(run_read));
    }

    void BufferInvalidateMemory(u64 addr, u64 size) {
        ++buffer_inval_calls;
        if (gpu_modified.load(std::memory_order_acquire)) {
            BufferReadMemory(addr, size, true);
        }
    }

    void TextureInvalidateMemory(u64, u64) {
        ++texture_inval_calls;
    }

    bool InvalidateMemory(u64 addr, u64 size) {
        if (!Vulkan::DrawPipe::OnStageB() && IsOnGpuThread()) {
            if (!IsMapped(addr, size)) {
                NotifyWrite(addr, size);
                return false;
            }
            struct InvalPipeArgs {
                CoherenceHarness* self;
                u64 addr;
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
        DrainDrawPipe();
        NotifyWrite(addr, size);
        if (!IsMapped(addr, size)) {
            return false;
        }
        RecordTrace("InvalidateMemory");
        BufferInvalidateMemory(addr, size);
        TextureInvalidateMemory(addr, size);
        return true;
    }

    void CpSync() {
        if (!Vulkan::DrawPipe::OnStageB() && IsOnGpuThread()) {
            struct CpSyncArgs {
                CoherenceHarness* self;
            };
            const CpSyncArgs args{this};
            if (RunInOrder(
                    [](void* raw) {
                        const auto* a = static_cast<const CpSyncArgs*>(raw);
                        a->self->CpSync();
                    },
                    &args, sizeof(args)) != 0) {
                return;
            }
        }
        RecordTrace("CpSync");
    }

    void RecordTrace(const char* label) {
        std::lock_guard lk{trace_mtx};
        trace.push_back(label);
    }

    std::thread::id gpu_thread_id;
    Vulkan::DrawPipe pipe;
    bool force_run_in_order_zero{false};

    std::atomic<u32> notify_write_calls{0};
    std::atomic<u32> buffer_inval_calls{0};
    std::atomic<u32> texture_inval_calls{0};
    std::atomic<u32> sync_drain_calls{0};
    std::atomic<u32> inline_read_memory_calls{0};
    std::atomic<u32> send_command_calls{0};
    std::atomic<u32> spsc_writes_by_non_gpu{0};

    std::atomic<bool> gpu_modified{false};
    std::atomic<bool> cpu_modified{false};

    mutable std::mutex state_mtx;
    u64 mapped_addr{0};
    u64 mapped_size{0};
    u64 last_notified_addr{0};
    u64 last_notified_size{0};

    std::mutex trace_mtx;
    std::vector<std::string> trace;

private:
    void RecordSpscProducer() {
        if (std::this_thread::get_id() != gpu_thread_id) {
            ++spsc_writes_by_non_gpu;
        }
    }

    static void HandlePacket(void*, const u8* payload, u32 bytes) {
        assert(Vulkan::DrawPipe::OnStageB());
        assert(bytes >= sizeof(TestDrawPacketHeader));
        const auto* hdr = reinterpret_cast<const TestDrawPacketHeader*>(payload);
        if (hdr->kind == 1) {
            assert(bytes >= sizeof(TestDrawPacketHeader) + sizeof(TestDrawCallbackHeader));
            const auto* cb = reinterpret_cast<const TestDrawCallbackHeader*>(
                payload + sizeof(TestDrawPacketHeader));
            assert(cb->arg_offset >= sizeof(TestDrawPacketHeader) + sizeof(TestDrawCallbackHeader));
            assert(size_t{cb->arg_offset} + cb->arg_bytes <= bytes);
            if (cb->fn) {
                void* arg_ptr =
                    cb->arg_bytes > 0 ? const_cast<u8*>(payload + cb->arg_offset) : nullptr;
                cb->fn(arg_ptr);
            }
            return;
        }
        assert(hdr->kind == 0);
        if (hdr->draw_fn) {
            hdr->draw_fn(hdr->draw_arg);
        }
    }

    std::mutex cmd_mtx;
    std::queue<std::function<void()>> cmd_queue;
};

// (1) Draw -> InvalidateMemory -> Draw and Draw -> CpSync -> Draw run in order on Stage B
//     with drains == 0; unmapped InvalidateMemory triggers NotifyWrite with drains == 0.
void TestDrawInvalidateDrawAndCpSyncOrder() {
    CoherenceHarness h;
    h.MapRegion(0x10000000ULL, 0x10000ULL);

    struct DrawItem {
        CoherenceHarness* h;
        const char* label;
    };
    auto draw_cb = [](void* raw) {
        assert(Vulkan::DrawPipe::OnStageB());
        const auto* item = static_cast<const DrawItem*>(raw);
        item->h->RecordTrace(item->label);
    };

    DrawItem d1{&h, "Draw1"};
    DrawItem d2{&h, "Draw2"};
    DrawItem d3{&h, "Draw3"};

    h.PostDraw(draw_cb, &d1);
    const bool inval_mapped = h.InvalidateMemory(0x10001000ULL, 0x1000ULL);
    assert(inval_mapped);
    h.PostDraw(draw_cb, &d2);
    h.CpSync();
    h.PostDraw(draw_cb, &d3);

    assert(h.pipe.drains == 0);
    assert(h.sync_drain_calls.load() == 0);

    // Unmapped region: NotifyWrite on Stage A, returns false, no packet enqueued, drains == 0.
    const u64 pkts_before_unmapped = h.pipe.packets;
    const bool inval_unmapped = h.InvalidateMemory(0x50000000ULL, 0x200ULL);
    assert(!inval_unmapped);
    assert(h.pipe.packets == pkts_before_unmapped);
    assert(h.pipe.drains == 0);
    assert(h.notify_write_calls.load() == 1);
    {
        std::lock_guard lk{h.state_mtx};
        assert(h.last_notified_addr == 0x50000000ULL);
        assert(h.last_notified_size == 0x200ULL);
    }

    h.pipe.Drain(Vulkan::DrawPipe::ReasonSubmissionEnd);

    assert(h.sync_drain_calls.load() == 0);
    assert(h.notify_write_calls.load() == 2);
    assert(h.buffer_inval_calls.load() == 1);
    assert(h.texture_inval_calls.load() == 1);

    std::lock_guard lk{h.trace_mtx};
    assert(h.trace.size() == 5);
    assert(h.trace[0] == "Draw1");
    assert(h.trace[1] == "InvalidateMemory");
    assert(h.trace[2] == "Draw2");
    assert(h.trace[3] == "CpSync");
    assert(h.trace[4] == "Draw3");
}

// (2) External thread takes synchronous DrainDrawPipe() path without touching the SPSC ring,
//     and RunInOrder == 0 on GPU thread also falls back to synchronous DrainDrawPipe().
void TestExternalThreadSynchronousNoSpsc() {
    CoherenceHarness h;
    h.MapRegion(0x20000000ULL, 0x10000ULL);

    const u64 pkts_before = h.pipe.packets;
    bool ext_res = false;
    std::thread ext([&] {
        assert(!h.IsOnGpuThread());
        assert(!Vulkan::DrawPipe::OnStageB());
        ext_res = h.InvalidateMemory(0x20002000ULL, 0x400ULL);
    });
    ext.join();

    assert(ext_res);
    assert(h.pipe.packets == pkts_before);
    assert(h.spsc_writes_by_non_gpu.load() == 0);
    assert(h.sync_drain_calls.load() == 1);
    assert(h.notify_write_calls.load() == 1);
    assert(h.buffer_inval_calls.load() == 1);
    assert(h.texture_inval_calls.load() == 1);

    // RunInOrder == 0 fallback on GPU thread also maintains synchronous DrainDrawPipe().
    h.force_run_in_order_zero = true;
    const bool fallback_res = h.InvalidateMemory(0x20003000ULL, 0x400ULL);
    h.force_run_in_order_zero = false;
    assert(fallback_res);
    assert(h.pipe.packets == pkts_before);
    assert(h.sync_drain_calls.load() == 2);
    assert(h.notify_write_calls.load() == 2);
    assert(h.buffer_inval_calls.load() == 2);
    assert(h.texture_inval_calls.load() == 2);
}

// (3) GpuModified region invalidated on Stage B while Stage A is blocked in DrainDrawPipe():
//     BufferCache::ReadMemory executes inline on Stage B (no SendCommand<true> deadlock).
void TestGpuModifiedStageBWhileStageADrains() {
    CoherenceHarness h;
    h.MapRegion(0x30000000ULL, 0x10000ULL);

    auto mark_gpu_mod = [](void* raw) {
        assert(Vulkan::DrawPipe::OnStageB());
        auto* self = static_cast<CoherenceHarness*>(raw);
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        self->gpu_modified.store(true, std::memory_order_release);
        self->RecordTrace("DrawMarkGpuMod");
    };

    h.PostDraw(mark_gpu_mod, &h);
    const bool enqueued = h.InvalidateMemory(0x30001000ULL, 0x800ULL);
    assert(enqueued);
    assert(h.pipe.drains == 0);

    std::atomic<bool> done{false};
    std::thread watchdog([&] {
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(5);
        while (!done.load(std::memory_order_acquire)) {
            if (std::chrono::steady_clock::now() > deadline) {
                std::fprintf(stderr, "FAIL: deadlock detected in TestGpuModifiedStageBWhileStageADrains\n");
                std::abort();
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(5));
        }
    });

    // Stage A enters DrainDrawPipe() right away; Stage B must handle ReadMemory inline.
    h.DrainDrawPipe(Vulkan::DrawPipe::ReasonSubmissionEnd);
    done.store(true, std::memory_order_release);
    watchdog.join();

    assert(h.inline_read_memory_calls.load() == 1);
    assert(h.send_command_calls.load() == 0);
    assert(!h.gpu_modified.load(std::memory_order_acquire));
    assert(h.cpu_modified.load(std::memory_order_acquire));
    assert(h.buffer_inval_calls.load() == 1);
    assert(h.texture_inval_calls.load() == 1);

    std::lock_guard lk{h.trace_mtx};
    assert(h.trace.size() == 2);
    assert(h.trace[0] == "DrawMarkGpuMod");
    assert(h.trace[1] == "InvalidateMemory");
}

} // namespace

int main() {
    TestDrawInvalidateDrawAndCpSyncOrder();
    TestExternalThreadSynchronousNoSpsc();
    TestGpuModifiedStageBWhileStageADrains();
    std::printf("test_draw_pipe_coherence OK\n");
    return 0;
}
