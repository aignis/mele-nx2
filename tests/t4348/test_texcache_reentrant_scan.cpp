#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <mutex>
#include <shared_mutex>
#include <sys/mman.h>
#include <thread>
#include <unordered_map>
#include <vector>

#include "common/slot_vector.h"
#include "t8_dirty_scanner.h"

#undef assert
#define assert(expr)                                                                               \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            std::fprintf(stderr, "ASSERT FAIL line %d: %s\n", __LINE__, #expr);                    \
            std::abort();                                                                          \
        }                                                                                          \
    } while (false)

namespace Vulkan {
class Rasterizer {
public:
    void* env{};
};
} // namespace Vulkan

namespace {

constexpr VAddr kMemBase = 0x50000000ULL;
constexpr u64 kMemBytes = 4ULL * 1024 * 1024;
constexpr u64 kPageBits = 20;

} // namespace

bool Core::MemoryManager::IsValidMapping(VAddr addr, u64 size) {
    const u64 sz = size ? size : 1;
    return addr >= kMemBase && sz <= kMemBytes && addr + sz <= kMemBase + kMemBytes;
}

namespace {

enum ImageFlags : u32 {
    Registered = 1u << 0,
    CpuDirty = 1u << 1,
    GpuDirty = 1u << 2,
    GpuModified = 1u << 3,
    GpuContentWritten = 1u << 4,
    Dirty = CpuDirty | GpuDirty,
};

struct MockImage {
    VAddr guest_address{};
    u64 guest_size{};
    u32 flags{Dirty};
    u32 depth_id{};
    u64 track_addr{};
    u64 track_addr_end{};
    u64 lru_touched_tick{};
    u64 last_scan_frame{};
    u64 last_scan_write_epoch{};
    mutable std::unique_ptr<std::mutex> mutex = std::make_unique<std::mutex>();
};

using ImageId = Common::SlotId;

struct PageTableEntry {
    ImageId image_id;
    VAddr cpu_addr;
    u64 size;
};

// Mirrors the T8_TEXCACHE_OPT locking protocol in texture_cache.h / texture_cache.cpp.
struct TextureCacheHarness {
    Vulkan::Rasterizer raster;
    VideoCore::DirtyScanner scanner;
    Common::SlotVector<MockImage> slot_images;
    std::shared_mutex page_table_mutex;
    std::unordered_map<u64, std::vector<PageTableEntry>> page_table;
    std::thread::id cp_thread = std::this_thread::get_id();
    u64 gc_tick = 1;

    std::atomic<u64> has_gpu_modified_calls{0};
    std::atomic<u64> invalidate_calls{0};
    std::atomic<u64> uploads{0};
    std::atomic<bool> holding_image_mutex{false};
    std::atomic<bool> holding_pt_unique{false};

    TextureCacheHarness() {
        raster.env = this;
        scanner.Bind(
            &raster,
            [](Vulkan::Rasterizer* r, VAddr a, u64 n) {
                static_cast<TextureCacheHarness*>(r->env)->InvalidateMemory(a, n);
                return true;
            },
            [](Vulkan::Rasterizer*, VAddr, u64) { return false; },
            this,
            [](const void* ctx) {
                return static_cast<const TextureCacheHarness*>(ctx)->cp_thread ==
                       std::this_thread::get_id();
            },
            [](Vulkan::Rasterizer* r, VAddr a, u64 n) {
                return static_cast<TextureCacheHarness*>(r->env)->HasGpuModifiedImageInRegion(a, n);
            });
    }

    static u32 LoadFlags(const MockImage& img) {
        return std::atomic_ref<u32>(const_cast<u32&>(img.flags))
            .load(std::memory_order_acquire);
    }

    template <typename Fn>
    void ForEachImageInRegion(VAddr addr, u64 size, Fn&& fn) {
        if (!size) {
            return;
        }
        const u64 first_page = addr >> kPageBits;
        const u64 last_page = (addr + size - 1) >> kPageBits;
        for (u64 page = first_page; page <= last_page; ++page) {
            auto it = page_table.find(page);
            if (it == page_table.end()) {
                continue;
            }
            for (const auto& entry : it->second) {
                const u64 base_page = entry.cpu_addr >> kPageBits;
                if (page != std::max(first_page, base_page)) {
                    continue;
                }
                if (!(entry.cpu_addr < addr + size && addr < entry.cpu_addr + entry.size)) {
                    continue;
                }
                if constexpr (std::is_same_v<std::invoke_result_t<Fn, ImageId, MockImage&>, bool>) {
                    if (fn(entry.image_id, slot_images[entry.image_id])) {
                        return;
                    }
                } else {
                    fn(entry.image_id, slot_images[entry.image_id]);
                }
            }
        }
    }

    void RegisterImageLocked(ImageId id) {
        const auto& img = slot_images[id];
        const u64 first = img.guest_address >> kPageBits;
        const u64 last = (img.guest_address + img.guest_size - 1) >> kPageBits;
        for (u64 p = first; p <= last; ++p) {
            page_table[p].push_back(PageTableEntry{id, img.guest_address, img.guest_size});
        }
        slot_images[id].flags |= Registered;
    }

    void UnregisterImageLocked(ImageId id) {
        const auto& img = slot_images[id];
        const u64 first = img.guest_address >> kPageBits;
        const u64 last = (img.guest_address + img.guest_size - 1) >> kPageBits;
        for (u64 p = first; p <= last; ++p) {
            auto& vec = page_table[p];
            std::erase_if(vec, [id](const PageTableEntry& e) { return e.image_id == id; });
        }
        slot_images[id].flags &= ~Registered;
    }

    ImageId InsertAndRegister(VAddr addr, u64 size, u32 init_flags = Dirty) {
        std::unique_lock pt_lock{page_table_mutex};
        const ImageId id = slot_images.insert();
        auto& img = slot_images[id];
        img.guest_address = addr;
        img.guest_size = size;
        img.flags = init_flags;
        img.track_addr = addr;
        img.track_addr_end = addr + size;
        RegisterImageLocked(id);
        return id;
    }

    bool HasGpuModifiedImageInRegion(VAddr addr, u64 size) {
        assert(!(std::this_thread::get_id() == cp_thread &&
                 holding_pt_unique.load(std::memory_order_acquire)));
        has_gpu_modified_calls.fetch_add(1, std::memory_order_relaxed);
        std::shared_lock lock{page_table_mutex};
        bool found = false;
        ForEachImageInRegion(addr, size, [&](ImageId, MockImage& img) {
            assert(!(std::this_thread::get_id() == cp_thread &&
                     holding_image_mutex.load(std::memory_order_acquire)));
            std::scoped_lock img_lock{*img.mutex};
            const u32 f = img.flags;
            if ((f & GpuModified) && (f & GpuContentWritten) &&
                img.guest_address < addr + size && addr < img.guest_address + img.guest_size) {
                found = true;
                return true;
            }
            return false;
        });
        return found;
    }

    void InvalidateMemory(VAddr addr, u64 size) {
        assert(!(std::this_thread::get_id() == cp_thread &&
                 holding_pt_unique.load(std::memory_order_acquire)));
        invalidate_calls.fetch_add(1, std::memory_order_relaxed);
        std::shared_lock lock{page_table_mutex};
        ForEachImageInRegion(addr, size, [&](ImageId, MockImage& img) {
            assert(!(std::this_thread::get_id() == cp_thread &&
                     holding_image_mutex.load(std::memory_order_acquire)));
            std::scoped_lock img_lock{*img.mutex};
            img.flags |= CpuDirty;
        });
    }

    bool IsUpToDate(ImageId id) const {
        const auto& img = slot_images[id];
        const u32 f = LoadFlags(img);
        return (f & (Dirty | Registered)) == Registered && !img.depth_id &&
               img.track_addr == img.guest_address &&
               img.track_addr_end == img.guest_address + img.guest_size &&
               img.lru_touched_tick == gc_tick &&
               scanner.IsImageScanCurrent(img.last_scan_frame, img.last_scan_write_epoch);
    }

    void ScanImageIfNeeded(MockImage& image) {
        if (image.depth_id || image.guest_size == 0) {
            return;
        }
        const u32 f = LoadFlags(image);
        constexpr u32 GpuOwned = GpuModified | GpuContentWritten;
        if ((f & GpuOwned) == GpuOwned || (f & GpuDirty) != 0) {
            return;
        }
        assert(!holding_image_mutex.load(std::memory_order_acquire));
        assert(!holding_pt_unique.load(std::memory_order_acquire));
        scanner.ScanImage(image.guest_address, image.guest_size, image.last_scan_frame,
                          image.last_scan_write_epoch);
    }

    void RefreshImage(MockImage& image, bool allow_scan = true) {
        const u32 f = image.flags;
        const bool gpu_owned = (f & GpuModified) && (f & GpuContentWritten);
        if (gpu_owned && (f & (GpuDirty | CpuDirty)) == 0) {
            return;
        }
        if (allow_scan && !gpu_owned && (f & GpuDirty) == 0 && image.guest_size > 0) {
            assert(!holding_image_mutex.load(std::memory_order_acquire));
            assert(!holding_pt_unique.load(std::memory_order_acquire));
            scanner.ScanImage(image.guest_address, image.guest_size, image.last_scan_frame,
                              image.last_scan_write_epoch);
        }
        if ((image.flags & Dirty) == 0) {
            return;
        }
        uploads.fetch_add(1, std::memory_order_relaxed);
        image.flags &= ~Dirty;
    }

    void UpdateImage(ImageId id) {
        if (IsUpToDate(id)) {
            return;
        }
        MockImage& image = slot_images[id];
        ScanImageIfNeeded(image);
        std::scoped_lock lock{*image.mutex};
        holding_image_mutex.store(true, std::memory_order_release);
        image.lru_touched_tick = gc_tick;
        RefreshImage(image, false);
        holding_image_mutex.store(false, std::memory_order_release);
    }

    ImageId FindAndExpandImage(VAddr addr, u64 new_size, ImageId old_id) {
        std::unique_lock pt_lock{page_table_mutex};
        holding_pt_unique.store(true, std::memory_order_release);
        const ImageId new_id = slot_images.insert();
        auto& new_image = slot_images[new_id];
        new_image.guest_address = addr;
        new_image.guest_size = new_size;
        new_image.flags = Dirty;
        new_image.track_addr = addr;
        new_image.track_addr_end = addr + new_size;
        RegisterImageLocked(new_id);

        RefreshImage(new_image, false);

        UnregisterImageLocked(old_id);
        slot_images.erase(old_id);
        new_image.flags &= ~Dirty;
        holding_pt_unique.store(false, std::memory_order_release);
        return new_id;
    }
};

} // namespace

int main() {
    void* mem = ::mmap(reinterpret_cast<void*>(kMemBase), kMemBytes, PROT_READ | PROT_WRITE,
                       MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    assert(mem == reinterpret_cast<void*>(kMemBase));
    std::memset(mem, 0x11, kMemBytes);

    std::atomic<bool> done{false};
    std::thread watchdog([&] {
        for (int i = 0; i < 50; ++i) {
            if (done.load(std::memory_order_acquire)) {
                return;
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
        }
        if (!done.load(std::memory_order_acquire)) {
            std::fprintf(stderr, "DEADLOCK WATCHDOG TRIGGERED\n");
            std::abort();
        }
    });

    T8::Diag::options[T8_DIAG_HASH].store(T8_HASH_FULL, std::memory_order_relaxed);

    TextureCacheHarness tc;
    tc.scanner.AdvanceFrame();

    // 1. UpdateImage: DirtyScanner::ScanImage reenters HasGpuModifiedImageInRegion and
    //    InvalidateMemory before image.mutex is acquired; RefreshImage(image, false) skips rescan.
    const VAddr img1_addr = kMemBase + 0x10000;
    const u64 img1_size = 0x4000;
    const ImageId id1 = tc.InsertAndRegister(img1_addr, img1_size, 0);
    tc.UpdateImage(id1); // Initial scan populates KNOWN page hashes
    assert(tc.has_gpu_modified_calls.load() >= 1);

    // Mutate guest memory and advance frame so ScanImage detects CPU modification and calls
    // InvalidateMemory -> sets CpuDirty -> RefreshImage(image, false) uploads once.
    std::memset(reinterpret_cast<void*>(img1_addr), 0x22, img1_size);
    tc.scanner.AdvanceFrame();
    const u64 prev_inv = tc.invalidate_calls.load();
    const u64 prev_up = tc.uploads.load();
    tc.UpdateImage(id1);
    assert(tc.invalidate_calls.load() > prev_inv);
    assert(tc.uploads.load() == prev_up + 1);
    assert((tc.slot_images[id1].flags & Dirty) == 0);

    // 2. ExpandImage: called under unique_lock{page_table_mutex}; RefreshImage(new_image, false)
    //    must not call ScanImage (which would reenter shared_lock{page_table_mutex} and deadlock).
    const u64 prev_gpu_chk = tc.has_gpu_modified_calls.load();
    const ImageId id1_expanded = tc.FindAndExpandImage(img1_addr, 0x8000, id1);
    assert(tc.has_gpu_modified_calls.load() == prev_gpu_chk);
    assert(tc.uploads.load() == prev_up + 2);

    // 3. ScanImageIfNeeded skips GpuOwned and GpuDirty images.
    const VAddr img2_addr = kMemBase + 0x200000;
    const ImageId id2 = tc.InsertAndRegister(img2_addr, 0x2000, GpuModified | GpuContentWritten);
    tc.scanner.AdvanceFrame();
    const u64 gpu_chk_before = tc.has_gpu_modified_calls.load();
    tc.UpdateImage(id2);
    assert(tc.has_gpu_modified_calls.load() == gpu_chk_before);

    // 4. Concurrent fault/GPU-check thread + CP thread UpdateImage & ExpandImage stress.
    std::atomic<bool> stop_worker{false};
    std::thread worker([&] {
        while (!stop_worker.load(std::memory_order_acquire)) {
            tc.InvalidateMemory(img1_addr, 0x1000);
            (void)tc.HasGpuModifiedImageInRegion(img2_addr, 0x2000);
        }
    });

    ImageId active_id = id1_expanded;
    for (int iter = 0; iter < 400; ++iter) {
        std::memset(reinterpret_cast<void*>(img1_addr), static_cast<u8>(iter), 0x1000);
        tc.scanner.AdvanceFrame();
        tc.UpdateImage(active_id);
        if ((iter % 50) == 49) {
            active_id = tc.FindAndExpandImage(img1_addr, 0x8000 + (iter * 0x100), active_id);
        }
    }

    stop_worker.store(true, std::memory_order_release);
    worker.join();

    done.store(true, std::memory_order_release);
    watchdog.join();
    ::munmap(mem, kMemBytes);

    std::printf("ALL_T4348_TEXCACHE_REENTRANT_SCAN_TESTS_PASS (uploads=%llu, inv=%llu, gpu_chk=%llu)\n",
                static_cast<unsigned long long>(tc.uploads.load()),
                static_cast<unsigned long long>(tc.invalidate_calls.load()),
                static_cast<unsigned long long>(tc.has_gpu_modified_calls.load()));
    return 0;
}
