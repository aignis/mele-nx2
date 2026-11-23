// SPDX-License-Identifier: GPL-3.0-or-later
// PC -O2 validation of epoch + XXH3 dirty-check for >16 KiB buffers, GpuModified UAV coherence, and <=1 MiB images.
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include "t8_dirty_check.h"

namespace {

constexpr std::uint64_t kArenaBase = 0x40000000ULL;
constexpr std::size_t kBufSize = 64 * 1024; // 64 KiB = 4 pages of 16 KiB
constexpr std::size_t kPageSize = T8::BufferDirtyTracker::PAGE_SIZE;

struct SimBufferCache {
    std::vector<std::uint8_t> guest;
    std::vector<std::uint8_t> gpu;
    std::vector<bool> cpu_dirty;
    std::vector<bool> gpu_modified;
    T8::BufferDirtyTracker tracker;
    int upload_pages = 0;

    SimBufferCache() : guest(kBufSize, 0x11), gpu(kBufSize, 0), cpu_dirty(4, true), gpu_modified(4, false) {}

    std::pair<const void*, std::size_t> GuestSpan(std::uint64_t paddr, std::uint64_t plen) const {
        if (paddr < kArenaBase || paddr >= kArenaBase + guest.size()) return {nullptr, 0};
        const std::uint64_t off = paddr - kArenaBase;
        const std::size_t avail = static_cast<std::size_t>(std::min<std::uint64_t>(plen, guest.size() - off));
        return {guest.data() + off, avail};
    }

    void ObtainBuffer(bool is_written) {
        const std::uint32_t epoch = T8::SubmitEpoch();
        auto span = [&](std::uint64_t a, std::uint64_t n) { return GuestSpan(a, n); };
        tracker.CheckRange(
            kArenaBase, kBufSize, epoch,
            [&](std::uint64_t a, std::size_t) { return gpu_modified[(a - kArenaBase) / kPageSize]; },
            [&](std::uint64_t a, std::size_t) { cpu_dirty[(a - kArenaBase) / kPageSize] = true; },
            [&](std::uint64_t a, std::size_t) { gpu_modified[(a - kArenaBase) / kPageSize] = false; },
            span);
        // Simulate SynchronizeBuffer: upload every CpuDirty page.
        for (std::size_t p = 0; p < 4; ++p) {
            if (cpu_dirty[p]) {
                std::memcpy(gpu.data() + p * kPageSize, guest.data() + p * kPageSize, kPageSize);
                cpu_dirty[p] = false;
                ++upload_pages;
            }
        }
        if (is_written) {
            for (std::size_t p = 0; p < 4; ++p) gpu_modified[p] = true;
            tracker.SnapshotGpuModified(kArenaBase, kBufSize, epoch, span);
        }
    }
};

} // namespace

int main() {
    // Verify epoch starts at 1 and skips 0 on wraparound.
    assert(T8::SubmitEpoch() == 1);
    T8::g_vc_epoch.store(0xffffffffu, std::memory_order_release);
    assert(T8::NextSubmitEpoch() == 1u);
    assert(T8::SubmitEpoch() == 1u);

    SimBufferCache sim;

    // Initial submit (epoch 1): uploads all 4 pages (64 KiB) to GPU.
    sim.ObtainBuffer(false);
    assert(sim.upload_pages == 4);
    assert(sim.gpu == sim.guest);

    // Case (a): mutate page 2 (offset 32 KiB) directly in guest memory WITHOUT lift_vc_invalidate_memory.
    sim.guest[2 * kPageSize + 123] = 0xAB;
    sim.guest[2 * kPageSize + 124] = 0xCD;

    // Same epoch (1): cached epoch skips rehash.
    sim.ObtainBuffer(false);
    assert(sim.upload_pages == 4);

    // New submit (epoch 2): detects only page 2 changed and uploads it to GPU.
    assert(T8::NextSubmitEpoch() == 2u);
    sim.ObtainBuffer(false);
    assert(sim.upload_pages == 5);
    assert(sim.gpu[2 * kPageSize + 123] == 0xAB && sim.gpu[2 * kPageSize + 124] == 0xCD);
    assert(sim.gpu == sim.guest);

    // Case (b): UAV/SSBO write marks buffer GpuModified and takes guest CPU hash snapshot.
    sim.ObtainBuffer(true);
    assert(sim.upload_pages == 5);
    // Simulate GPU writing 0x77 into device buffer while guest CPU memory still holds old bytes.
    std::fill(sim.gpu.begin(), sim.gpu.end(), 0x77);

    // New submit (epoch 3) WITHOUT CPU mutation: GPU data MUST NOT be overwritten by stale CPU bytes.
    assert(T8::NextSubmitEpoch() == 3u);
    sim.ObtainBuffer(false);
    assert(sim.upload_pages == 5);
    assert(sim.gpu[0] == 0x77 && sim.gpu[2 * kPageSize + 123] == 0x77);

    // New submit (epoch 4) WITH CPU mutation on page 1: detects CPU write, clears GpuModified on page 1, uploads page 1.
    sim.guest[1 * kPageSize + 7] = 0xEF;
    assert(T8::NextSubmitEpoch() == 4u);
    sim.ObtainBuffer(false);
    assert(sim.upload_pages == 6);
    assert(sim.gpu[1 * kPageSize + 7] == 0xEF);
    assert(sim.gpu[0] == 0x77); // untouched GPU-modified page 0 preserved!

    // Case (c): ImageDirtyTracker rechecks once per epoch for <= 1 MiB images.
    T8::ImageDirtyTracker img;
    assert(img.ShouldRecheck(42, 4u) == true);
    assert(img.ShouldRecheck(42, 4u) == false);
    assert(img.ShouldRecheck(42, 5u) == true);
    img.Erase(42);
    assert(img.ShouldRecheck(42, 5u) == true);

    std::printf("PASS dirty_check_o2: 64KiB direct CPU write detected without invalidate; GpuModified UAV preserved; epoch wrap skips 0\n");
    return 0;
}
