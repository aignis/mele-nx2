#include <algorithm>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <mutex>
#include <ranges>
#include <shared_mutex>
#include <thread>
#include <unordered_map>
#include <vector>

#include "common/slot_vector.h"

namespace {

using u64 = std::uint64_t;
using u32 = std::uint32_t;
using VAddr = u64;
using ImageId = Common::SlotId;

constexpr u64 PageBits = 20;
constexpr u64 PageSize = 1ULL << PageBits;

struct PageTableEntry {
    ImageId image_id;
    VAddr cpu_addr;
    std::size_t size;

    bool operator==(const PageTableEntry& other) const noexcept {
        return image_id == other.image_id;
    }
};

struct MockImage {
    VAddr guest_address;
    std::size_t guest_size;
    u32 flags{0};
    std::mutex mutex;
    u64 deref_guard{0xCAFEBABE12345678ULL};

    MockImage(VAddr addr, std::size_t sz) : guest_address(addr), guest_size(sz) {}
    MockImage(MockImage&&) = delete;
    MockImage& operator=(MockImage&&) = delete;
};

class MockPageTable {
public:
    template <typename Func>
    static void ForEachPage(VAddr addr, std::size_t size, Func&& func) {
        const u64 page_end = (addr + size - 1) >> PageBits;
        for (u64 page = addr >> PageBits; page <= page_end; ++page) {
            func(page);
        }
    }

    ImageId Insert(VAddr addr, std::size_t size) {
        std::unique_lock lk{page_table_mutex};
        const ImageId id = slot_images.insert(addr, size);
        ForEachPage(addr, size, [this, id, addr, size](u64 page) {
            buckets[page].push_back(PageTableEntry{id, addr, size});
        });
        return id;
    }

    void Unregister(ImageId id) {
        std::unique_lock lk{page_table_mutex};
        const auto& img = slot_images[id];
        ForEachPage(img.guest_address, img.guest_size, [this, id](u64 page) {
            auto it = buckets.find(page);
            assert(it != buckets.end());
            auto& vec = it->second;
            auto found = std::ranges::find(vec, id, &PageTableEntry::image_id);
            assert(found != vec.end());
            vec.erase(found);
        });
        slot_images.erase(id);
    }

    template <bool MatchAddress = false, typename Func>
    void ForEachInRegion(VAddr cpu_addr, std::size_t size, Func&& func,
                         u64* slot_derefs = nullptr) {
        std::shared_lock lk{page_table_mutex};
        const u64 first_page = cpu_addr >> PageBits;
        ForEachPage(cpu_addr, MatchAddress ? 1 : size, [&](u64 page) {
            auto it = buckets.find(page);
            if (it == buckets.end()) {
                return;
            }
            for (const auto& entry : it->second) {
                const u64 base_page = entry.cpu_addr >> PageBits;
                if (page != std::max(first_page, base_page)) {
                    continue;
                }
                if constexpr (MatchAddress) {
                    if (entry.cpu_addr != cpu_addr) {
                        continue;
                    }
                }
                if (!(entry.cpu_addr < cpu_addr + size &&
                      cpu_addr < entry.cpu_addr + entry.size)) {
                    continue;
                }
                if (slot_derefs) {
                    ++(*slot_derefs);
                }
                MockImage& img = slot_images[entry.image_id];
                assert(img.deref_guard == 0xCAFEBABE12345678ULL);
                func(entry.image_id, img);
            }
        });
    }

    MockImage& Get(ImageId id) {
        return slot_images[id];
    }

private:
    Common::SlotVector<MockImage> slot_images;
    std::unordered_map<u64, std::vector<PageTableEntry>> buckets;
    std::shared_mutex page_table_mutex;
};

void TestBucketLookupAndInvalidation() {
    MockPageTable pt;

    // Two non-overlapping images in the same 1 MiB page, and one multi-page image.
    const ImageId id1 = pt.Insert(0x10000000ULL, 0x4000);
    const ImageId id2 = pt.Insert(0x10010000ULL, 0x4000);
    const ImageId id3 = pt.Insert(0x10080000ULL, PageSize + 0x10000);

    // Querying id2's range should only dereference slot_images once (skipping id1 and id3 via bucket metadata).
    u64 derefs = 0;
    std::vector<ImageId> hits;
    pt.ForEachInRegion(
        0x10010000ULL, 0x4000,
        [&](ImageId id, MockImage&) { hits.push_back(id); }, &derefs);
    assert(derefs == 1);
    assert(hits.size() == 1 && hits[0] == id2);

    // Multi-page image id3 should be visited exactly once when querying across both pages.
    derefs = 0;
    hits.clear();
    pt.ForEachInRegion(
        0x10080000ULL, PageSize + 0x10000,
        [&](ImageId id, MockImage&) { hits.push_back(id); }, &derefs);
    assert(derefs == 1);
    assert(hits.size() == 1 && hits[0] == id3);

    // MatchAddress=true should only match exact base address.
    hits.clear();
    pt.ForEachInRegion<true>(0x10011000ULL, 0x1000,
                             [&](ImageId id, MockImage&) { hits.push_back(id); });
    assert(hits.empty());

    // Unregister id2 and verify it is removed from bucket without affecting id1/id3.
    pt.Unregister(id2);
    hits.clear();
    pt.ForEachInRegion(0x10000000ULL, 0x200000,
                       [&](ImageId id, MockImage&) { hits.push_back(id); });
    assert(hits.size() == 2);
    assert(hits[0] == id1 && hits[1] == id3);

    pt.Unregister(id1);
    pt.Unregister(id3);
}

void TestPerImageMutexConcurrent() {
    MockPageTable pt;
    std::vector<ImageId> ids;
    for (int i = 0; i < 64; ++i) {
        ids.push_back(pt.Insert(0x20000000ULL + static_cast<u64>(i) * 0x10000ULL, 0x4000));
    }

    std::atomic<bool> stop{false};
    std::thread invalidator([&] {
        while (!stop.load(std::memory_order_relaxed)) {
            pt.ForEachInRegion(0x20000000ULL, 64 * 0x10000ULL, [](ImageId, MockImage& img) {
                std::scoped_lock lk{img.mutex};
                img.flags |= 1u;
            });
        }
    });

    for (int iter = 0; iter < 500; ++iter) {
        for (const ImageId id : ids) {
            MockImage& img = pt.Get(id);
            std::scoped_lock lk{img.mutex};
            img.flags &= ~1u;
        }
    }

    stop.store(true, std::memory_order_release);
    invalidator.join();

    for (const ImageId id : ids) {
        pt.Unregister(id);
    }
}

} // namespace

int main() {
    TestBucketLookupAndInvalidation();
    TestPerImageMutexConcurrent();
    return 0;
}
