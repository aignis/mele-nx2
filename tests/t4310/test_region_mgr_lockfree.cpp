// Unit test for T4310: lock-free RegionManager fast-path (shadPS4 PR #5277)

#include <atomic>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <thread>
#include <vector>

#include "video_core/buffer_cache/memory_tracker.h"

namespace {

using namespace VideoCore;

constexpr VAddr kBaseAddr = 0x10000000ULL;
constexpr u64 kPageSize = TRACKER_BYTES_PER_PAGE; // 4096

} // namespace

int main() {
    // 1. Bypass sin lock (fast-path)
    {
        PageManager pm;
        MemoryTracker tracker{pm};

        // Initial state: cpu = all 1s, gpu = all 0s.
        // Calling IsRegionCpuModified creates the region (takes no lock for IsRegionModified?
        // Actually HasModified sees 1s, so it takes lock once).
        assert(tracker.IsRegionCpuModified(kBaseAddr, kPageSize * 4));
        const u64 locks_after_init = LockType::total_locks.load();

        // MarkRegionAsCpuModified when cpu is already all 1s -> HasEffect<CPU, true> == false -> no lock!
        tracker.MarkRegionAsCpuModified(kBaseAddr, kPageSize * 4);
        assert(LockType::total_locks.load() == locks_after_init);

        // IsRegionGpuModified when gpu is all 0s -> HasModified<GPU> == false -> no lock!
        assert(!tracker.IsRegionGpuModified(kBaseAddr, kPageSize * 4));
        assert(LockType::total_locks.load() == locks_after_init);

        // UnmarkRegionAsGpuModified when gpu is all 0s -> HasEffect<GPU, false> == false -> no lock!
        tracker.UnmarkRegionAsGpuModified(kBaseAddr, kPageSize * 4);
        assert(LockType::total_locks.load() == locks_after_init);

        // InvalidateRegion when gpu is 0 and cpu is 1 -> no lock!
        bool flushed = false;
        tracker.InvalidateRegion(kBaseAddr, kPageSize * 4, [&] { flushed = true; });
        assert(!flushed);
        assert(LockType::total_locks.load() == locks_after_init);

        // ForEachDownloadRange when gpu is 0 -> no lock!
        int dl_calls = 0;
        tracker.ForEachDownloadRange<true>(kBaseAddr, kPageSize * 4, [&](VAddr, u64) { ++dl_calls; });
        assert(dl_calls == 0);
        assert(LockType::total_locks.load() == locks_after_init);

        // Upload range clears cpu bits (takes lock).
        int ul_calls = 0;
        tracker.ForEachUploadRange(
            kBaseAddr, kPageSize * 4, false, [&](VAddr, u64) { ++ul_calls; }, [] {});
        assert(ul_calls == 1);
        const u64 locks_after_upload = LockType::total_locks.load();
        assert(locks_after_upload > locks_after_init);

        // Now cpu is 0: IsRegionCpuModified and ForEachUploadRange(is_written=false) skip lock!
        assert(!tracker.IsRegionCpuModified(kBaseAddr, kPageSize * 4));
        assert(LockType::total_locks.load() == locks_after_upload);

        ul_calls = 0;
        tracker.ForEachUploadRange(
            kBaseAddr, kPageSize * 4, false, [&](VAddr, u64) { ++ul_calls; }, [] {});
        assert(ul_calls == 0);
        assert(LockType::total_locks.load() == locks_after_upload);
    }

    // 2. Orden watcher -> bits (UpdatePageWatchersForRegion called BEFORE bits are written)
    {
        PageManager pm;
        MemoryTracker tracker{pm};

        // Ensure region exists with cpu=1
        assert(tracker.IsRegionCpuModified(kBaseAddr, kPageSize));

        // Obtain RegionManager pointer via friend/hook or check in PageManager callback:
        // On ForEachUploadRange (cpu 1 -> 0, track=true, is_read=false), watcher runs while cpu bit is still 1.
        pm.on_watcher_update = [&](bool track, bool is_read, VAddr addr, const RegionBits& mask) {
            assert(addr == kBaseAddr);
            assert(mask.Any());
            pm.watcher_events.push_back({track, is_read, pm.bound_mgr->template IsRegionModified<Type::CPU>(0, kPageSize),
                                         pm.bound_mgr->template IsRegionModified<Type::GPU>(0, kPageSize)});
        };
        // Bind manager via a small upload with is_written=true (also exercises GPU marking)
        // First, let's get the manager pointer by inspecting PageManager hook or using RegionManager directly.
        RegionManager mgr(&pm, kBaseAddr);
        pm.bound_mgr = &mgr;
        pm.watcher_events.clear();

        // CPU 1 -> 0: watcher must see cpu_modified == true
        {
            std::scoped_lock lk{mgr.lock};
            mgr.ForEachModifiedRange<Type::CPU, true>(kBaseAddr, kPageSize, [](VAddr, u64) {});
        }
        assert(pm.watcher_events.size() == 1);
        assert(pm.watcher_events[0].track == true);
        assert(pm.watcher_events[0].is_read == false);
        assert(pm.watcher_events[0].cpu_modified_during_call == true);
        assert(!mgr.HasModified<Type::CPU>(kBaseAddr, kPageSize));

        // CPU 0 -> 1: watcher must see cpu_modified == false
        pm.watcher_events.clear();
        {
            std::scoped_lock lk{mgr.lock};
            mgr.ChangeRegionState<Type::CPU, true>(kBaseAddr, kPageSize);
        }
        assert(pm.watcher_events.size() == 1);
        assert(pm.watcher_events[0].track == false);
        assert(pm.watcher_events[0].is_read == false);
        assert(pm.watcher_events[0].cpu_modified_during_call == false);
        assert(mgr.HasModified<Type::CPU>(kBaseAddr, kPageSize));

        // GPU 0 -> 1 (Precise): watcher must see gpu_modified == false
        EmulatorSettings.SetReadbacksMode(GpuReadbacksMode::Precise);
        pm.watcher_events.clear();
        {
            std::scoped_lock lk{mgr.lock};
            mgr.ChangeRegionState<Type::GPU, true>(kBaseAddr, kPageSize);
        }
        assert(pm.watcher_events.size() == 1);
        assert(pm.watcher_events[0].track == true);
        assert(pm.watcher_events[0].is_read == true);
        assert(pm.watcher_events[0].gpu_modified_during_call == false);
        assert(mgr.HasModified<Type::GPU>(kBaseAddr, kPageSize));

        // GPU 1 -> 0: watcher must see gpu_modified == true
        pm.watcher_events.clear();
        {
            std::scoped_lock lk{mgr.lock};
            mgr.ForEachModifiedRange<Type::GPU, true>(kBaseAddr, kPageSize, [](VAddr, u64) {});
        }
        assert(pm.watcher_events.size() == 1);
        assert(pm.watcher_events[0].track == false);
        assert(pm.watcher_events[0].is_read == true);
        assert(pm.watcher_events[0].gpu_modified_during_call == true);
        assert(!mgr.HasModified<Type::GPU>(kBaseAddr, kPageSize));
    }

    // 3. Concurrencia básica 2 hilos
    {
        PageManager pm;
        MemoryTracker tracker{pm};
        assert(tracker.IsRegionCpuModified(kBaseAddr, kPageSize * 8));

        std::atomic<bool> stop{false};
        std::thread writer([&] {
            for (int i = 0; i < 2000; ++i) {
                tracker.ForEachUploadRange(
                    kBaseAddr, kPageSize * 8, false, [](VAddr, u64) {}, [] {});
                tracker.MarkRegionAsCpuModified(kBaseAddr, kPageSize * 8);
            }
            stop.store(true, std::memory_order_release);
        });

        std::thread reader([&] {
            while (!stop.load(std::memory_order_acquire)) {
                (void)tracker.IsRegionCpuModified(kBaseAddr, kPageSize * 8);
                (void)tracker.IsRegionGpuModified(kBaseAddr, kPageSize * 8);
                tracker.MarkRegionAsCpuModified(kBaseAddr, kPageSize * 4);
            }
        });

        writer.join();
        reader.join();
        assert(tracker.IsRegionCpuModified(kBaseAddr, kPageSize * 8));
    }

    std::cout << "PASS test_region_mgr_lockfree\n";
    return 0;
}
