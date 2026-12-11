// Host unit test for #181 / T4335: DrawPipe RunInOrder + deferred EventWriteEos fences.

#if !defined(T8_DRAW_PIPE) || !defined(T8_DRAW_PIPE_EOS)
#error "Compile with -DT8_DRAW_PIPE=1 -DT8_DRAW_PIPE_EOS=1"
#endif

#if defined(__x86_64__) || defined(_M_X64)
#include <x86intrin.h>
#endif

#include <array>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <mutex>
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

constexpr u32 kWaitRegMemOpcode = 0x3C;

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

// Mirrors Rasterizer::RunInOrder + PostDraw + Liverpool's 64-entry PendingEosFence tracker.
class TestHarness {
public:
    TestHarness() : pipe(&HandlePacket, this) {}

    u64 PostDraw(void (*fn)(void*), void* arg) {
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
        if (Vulkan::DrawPipe::OnStageB()) {
            if (fn) {
                fn(const_cast<void*>(arg));
            }
            return 0;
        }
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

    void NotePendingFence(u64 addr, u64 pkt) {
        if (pkt == 0) {
            return;
        }
        if (pkt > last_eos_pkt) {
            last_eos_pkt = pkt;
        }
        if (pending_eos_overflow) {
            return;
        }
        u32 write_idx = 0;
        bool found = false;
        for (u32 i = 0; i < pending_eos_count; ++i) {
            const auto& e = pending_eos_fences[i];
            if (pipe.ReachedPacket(e.pkt)) {
                continue;
            }
            if (e.addr == addr) {
                pending_eos_fences[write_idx++] = {addr, pkt};
                found = true;
            } else {
                pending_eos_fences[write_idx++] = e;
            }
        }
        pending_eos_count = write_idx;
        if (!found) {
            if (pending_eos_count < pending_eos_fences.size()) {
                pending_eos_fences[pending_eos_count++] = {addr, pkt};
            } else {
                pending_eos_overflow = true;
            }
        }
    }

    void WaitPendingFenceFor(u64 addr, u32 opcode) {
        if (!pending_eos_overflow && pending_eos_count == 0) {
            return;
        }
        if (pending_eos_overflow) {
            pipe.WaitForPacket(last_eos_pkt, opcode);
            ClearPendingEosFences();
            return;
        }
        for (u32 i = 0; i < pending_eos_count; ++i) {
            const auto& e = pending_eos_fences[i];
            if (e.addr == addr) {
                if (!pipe.ReachedPacket(e.pkt)) {
                    pipe.WaitForPacket(e.pkt, opcode);
                }
                pending_eos_fences[i] = pending_eos_fences[--pending_eos_count];
                return;
            }
        }
    }

    void WaitRegMemMemory(u64 addr, const std::atomic<u32>* reg_mem, u32 expected, u32 opcode) {
        if (reg_mem->load(std::memory_order_acquire) != expected) {
            WaitPendingFenceFor(addr, opcode);
        }
    }

    void ClearPendingEosFences() noexcept {
        pending_eos_count = 0;
        pending_eos_overflow = false;
        last_eos_pkt = 0;
    }

    struct PendingEosFence {
        u64 addr{};
        u64 pkt{};
    };

    Vulkan::DrawPipe pipe;
    std::array<PendingEosFence, 64> pending_eos_fences{};
    u32 pending_eos_count{};
    bool pending_eos_overflow{};
    u64 last_eos_pkt{};

private:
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
};

struct EosWriteArgs {
    std::atomic<u32>* fence;
    u32 value;
    std::vector<const char*>* trace;
    std::mutex* trace_mtx;
    const char* label;
};

void EosWriteCallback(void* raw) {
    assert(Vulkan::DrawPipe::OnStageB());
    const auto* a = static_cast<const EosWriteArgs*>(raw);
    if (a->trace && a->trace_mtx && a->label) {
        std::lock_guard lk(*a->trace_mtx);
        a->trace->push_back(a->label);
    }
    a->fence->store(a->value, std::memory_order_release);
}

// (a) Strict order Draw1 -> EOS1(fence=1) -> Draw2 -> EOS2(fence=2) on Stage B.
void TestStrictOrder() {
    TestHarness h;
    assert(!Vulkan::DrawPipe::OnStageB());

    std::atomic<u32> fence1{0};
    std::atomic<u32> fence2{0};
    std::mutex trace_mtx;
    std::vector<const char*> trace;

    struct DrawCtx {
        std::atomic<u32>* f1;
        std::atomic<u32>* f2;
        std::vector<const char*>* trace;
        std::mutex* trace_mtx;
        const char* label;
        u32 expect_f1;
        u32 expect_f2;
    };

    DrawCtx d1{&fence1, &fence2, &trace, &trace_mtx, "Draw1", 0, 0};
    DrawCtx d2{&fence1, &fence2, &trace, &trace_mtx, "Draw2", 1, 0};

    auto draw_fn = [](void* raw) {
        assert(Vulkan::DrawPipe::OnStageB());
        const auto* c = static_cast<const DrawCtx*>(raw);
        assert(c->f1->load(std::memory_order_acquire) == c->expect_f1);
        assert(c->f2->load(std::memory_order_acquire) == c->expect_f2);
        std::lock_guard lk(*c->trace_mtx);
        c->trace->push_back(c->label);
    };

    const EosWriteArgs eos1{&fence1, 1, &trace, &trace_mtx, "EOS1"};
    const EosWriteArgs eos2{&fence2, 2, &trace, &trace_mtx, "EOS2"};

    h.PostDraw(draw_fn, &d1);
    const u64 pkt1 = h.RunInOrder(EosWriteCallback, &eos1, sizeof(eos1));
    h.NotePendingFence(0x1000, pkt1);

    h.PostDraw(draw_fn, &d2);
    const u64 pkt2 = h.RunInOrder(EosWriteCallback, &eos2, sizeof(eos2));
    h.NotePendingFence(0x2000, pkt2);

    h.pipe.Drain(Vulkan::DrawPipe::ReasonSubmissionEnd);
    h.ClearPendingEosFences();

    assert(fence1.load(std::memory_order_acquire) == 1);
    assert(fence2.load(std::memory_order_acquire) == 2);
    assert(trace.size() == 4);
    assert(std::string(trace[0]) == "Draw1");
    assert(std::string(trace[1]) == "EOS1");
    assert(std::string(trace[2]) == "Draw2");
    assert(std::string(trace[3]) == "EOS2");
}

// (b) WaitRegMem on fence1 waits only for pkt1 without draining Draw2/EOS2.
// (c) WaitRegMem on unrelated or already-satisfied fence has drains == 0.
void TestTargetedWaitAndNoDrainCases() {
    TestHarness h;

    std::atomic<bool> release_draw1{false};
    std::atomic<bool> release_draw2{false};
    std::atomic<bool> draw2_entered{false};
    std::atomic<u32> fence1{0};
    std::atomic<u32> fence2{0};
    std::atomic<u32> fence_sat{1};
    std::atomic<u32> fence_other{0};

    constexpr u64 kAddr1 = 0x10001000ULL;
    constexpr u64 kAddr2 = 0x10002000ULL;
    constexpr u64 kAddrSat = 0x10003000ULL;
    constexpr u64 kAddrOther = 0x10004000ULL;

    struct GateCtx {
        std::atomic<bool>* gate;
        std::atomic<bool>* entered;
    };
    GateCtx g1{&release_draw1, nullptr};
    GateCtx g2{&release_draw2, &draw2_entered};

    auto gate_fn = [](void* raw) {
        assert(Vulkan::DrawPipe::OnStageB());
        const auto* g = static_cast<const GateCtx*>(raw);
        if (g->entered) {
            g->entered->store(true, std::memory_order_release);
        }
        while (!g->gate->load(std::memory_order_acquire)) {
            std::this_thread::yield();
        }
    };

    const EosWriteArgs eos1{&fence1, 1, nullptr, nullptr, nullptr};
    const EosWriteArgs eos2{&fence2, 2, nullptr, nullptr, nullptr};
    const EosWriteArgs eos_sat{&fence_sat, 1, nullptr, nullptr, nullptr};

    // Keep addr_sat in pending table even though its fence value is already 1.
    const u64 pkt_sat = h.RunInOrder(EosWriteCallback, &eos_sat, sizeof(eos_sat));
    h.NotePendingFence(kAddrSat, pkt_sat);

    h.PostDraw(gate_fn, &g1);
    const u64 pkt1 = h.RunInOrder(EosWriteCallback, &eos1, sizeof(eos1));
    h.NotePendingFence(kAddr1, pkt1);

    h.PostDraw(gate_fn, &g2);
    const u64 pkt2 = h.RunInOrder(EosWriteCallback, &eos2, sizeof(eos2));
    h.NotePendingFence(kAddr2, pkt2);

    // Helper thread releases Draw1 after a short delay while Draw2 stays blocked.
    std::thread releaser([&] {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        release_draw1.store(true, std::memory_order_release);
    });

    // (b) WaitRegMem on fence1 uses WaitForPacket(pkt1) and returns while Draw2/EOS2 are pending.
    h.WaitRegMemMemory(kAddr1, &fence1, 1, kWaitRegMemOpcode);
    releaser.join();

    assert(fence1.load(std::memory_order_acquire) == 1);
    assert(fence2.load(std::memory_order_acquire) == 0);
    assert(h.pipe.ReachedPacket(pkt1));
    assert(!h.pipe.ReachedPacket(pkt2));
    assert(!h.pipe.Idle());
    assert(h.pipe.drains_by_reason[kWaitRegMemOpcode] <= 1);
    assert(h.pending_eos_count == 1 || h.pending_eos_count == 2); // kAddr2 (and maybe kAddrSat)

    // Wait until Stage B is actively blocked inside Draw2.
    while (!draw2_entered.load(std::memory_order_acquire)) {
        std::this_thread::yield();
    }

    // (c) While Draw2/EOS2 are still blocked on Stage B (Drain would hang!), verify drains == 0:
    const u64 drains_before = h.pipe.drains;

    // c1: Unrelated address (unsatisfied value, not in pending_eos_fences).
    h.WaitRegMemMemory(kAddrOther, &fence_other, 1, kWaitRegMemOpcode);
    assert(h.pipe.drains == drains_before);

    // c2: Already-satisfied address (Test() == true skips WaitPendingFenceFor).
    h.WaitRegMemMemory(kAddrSat, &fence_sat, 1, kWaitRegMemOpcode);
    assert(h.pipe.drains == drains_before);

    // c3: Pending entry whose packet was already reached by Stage B (ReachedPacket == true).
    h.WaitPendingFenceFor(kAddrSat, kWaitRegMemOpcode);
    assert(h.pipe.drains == drains_before);

    // Now unblock Draw2 and finish EOS2.
    release_draw2.store(true, std::memory_order_release);
    h.WaitRegMemMemory(kAddr2, &fence2, 2, kWaitRegMemOpcode);
    assert(fence2.load(std::memory_order_acquire) == 2);
    h.pipe.Drain(Vulkan::DrawPipe::ReasonSubmissionEnd);
    assert(h.pending_eos_count == 0);
}

// (d) Overflow past 64 distinct pending fences falls back to WaitForPacket(last_eos_pkt) safely.
void TestOverflowFallback64() {
    TestHarness h;

    std::atomic<bool> release_hold{false};
    auto hold_fn = [](void* raw) {
        assert(Vulkan::DrawPipe::OnStageB());
        auto* gate = static_cast<std::atomic<bool>*>(raw);
        while (!gate->load(std::memory_order_acquire)) {
            std::this_thread::yield();
        }
    };

    h.PostDraw(hold_fn, &release_hold);

    constexpr u32 kNumFences = 65;
    std::array<std::atomic<u32>, kNumFences> fences{};
    std::array<u64, kNumFences> pkts{};

    for (u32 i = 0; i < kNumFences; ++i) {
        const EosWriteArgs args{&fences[i], i + 1, nullptr, nullptr, nullptr};
        pkts[i] = h.RunInOrder(EosWriteCallback, &args, sizeof(args));
        h.NotePendingFence(0x20000000ULL + u64{i} * 0x100ULL, pkts[i]);
    }

    assert(h.pending_eos_count == 64);
    assert(h.pending_eos_overflow);
    assert(h.last_eos_pkt == pkts[kNumFences - 1]);

    std::thread releaser([&] {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        release_hold.store(true, std::memory_order_release);
    });

    // Waiting for the very first fence under overflow safely waits for last_eos_pkt and clears.
    h.WaitRegMemMemory(0x20000000ULL, &fences[0], 1, kWaitRegMemOpcode);
    releaser.join();

    assert(!h.pending_eos_overflow);
    assert(h.pending_eos_count == 0);
    assert(h.last_eos_pkt == 0);
    assert(h.pipe.ReachedPacket(pkts[kNumFences - 1]));

    for (u32 i = 0; i < kNumFences; ++i) {
        assert(fences[i].load(std::memory_order_acquire) == i + 1);
    }

    // Verify normal tracking works again after overflow reset.
    std::atomic<u32> fence_after{0};
    const EosWriteArgs after_args{&fence_after, 99, nullptr, nullptr, nullptr};
    const u64 pkt_after = h.RunInOrder(EosWriteCallback, &after_args, sizeof(after_args));
    h.NotePendingFence(0x30000000ULL, pkt_after);
    assert(!h.pending_eos_overflow);
    assert(h.pending_eos_count == 1);
    h.WaitRegMemMemory(0x30000000ULL, &fence_after, 99, kWaitRegMemOpcode);
    assert(fence_after.load(std::memory_order_acquire) == 99);
    assert(h.pending_eos_count == 0);

    h.pipe.Drain(Vulkan::DrawPipe::ReasonSubmissionEnd);
}

} // namespace

int main() {
    TestStrictOrder();
    TestTargetedWaitAndNoDrainCases();
    TestOverflowFallback64();
    std::printf("test_draw_pipe_eos OK\n");
    return 0;
}
