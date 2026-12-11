#include <cassert>
#include <cstdint>
#include <unordered_set>
#include <vector>

#include "common/slot_vector.h"

namespace {

struct NonMovable {
    static inline int live_count = 0;

    int value;
    std::uint64_t tag;

    NonMovable(int v, std::uint64_t t) : value(v), tag(t) {
        ++live_count;
    }
    NonMovable(const NonMovable&) = delete;
    NonMovable& operator=(const NonMovable&) = delete;
    NonMovable(NonMovable&&) = delete;
    NonMovable& operator=(NonMovable&&) = delete;
    ~NonMovable() {
        --live_count;
    }
};

void TestPointerStabilityAndNonMovable() {
    assert(NonMovable::live_count == 0);
    {
        Common::SlotVector<NonMovable> sv;
        assert(sv.size() == 0);
        assert(!sv.is_allocated(Common::SlotId{}));
        assert(!sv.is_allocated(Common::SlotId{0}));

        constexpr int kCount = 12000;
        std::vector<Common::SlotId> ids;
        std::vector<const NonMovable*> ptrs;
        ids.reserve(kCount);
        ptrs.reserve(kCount);

        for (int i = 0; i < kCount; ++i) {
            auto id = sv.insert(i, static_cast<std::uint64_t>(i) * 17ULL + 3ULL);
            ids.push_back(id);
            ptrs.push_back(&sv[id]);
            assert(sv.is_allocated(id));
        }

        assert(sv.size() == static_cast<std::size_t>(kCount));
        assert(NonMovable::live_count == kCount);

        // Verify all pointers and values remained completely stable across 12,000 insertions (>46 chunks).
        for (int i = 0; i < kCount; ++i) {
            assert(&sv[ids[i]] == ptrs[i]);
            assert(sv[ids[i]].value == i);
            assert(sv[ids[i]].tag == static_cast<std::uint64_t>(i) * 17ULL + 3ULL);
        }
    }
    assert(NonMovable::live_count == 0);
}

void TestEraseRecycleAndIterationWithHoles() {
    assert(NonMovable::live_count == 0);
    {
        Common::SlotVector<NonMovable> sv;
        constexpr int kInitial = 1100; // > 4 chunks (256 * 4 = 1024)
        std::vector<Common::SlotId> ids;
        std::vector<const NonMovable*> ptrs;
        for (int i = 0; i < kInitial; ++i) {
            auto id = sv.insert(i, static_cast<std::uint64_t>(i));
            ids.push_back(id);
            ptrs.push_back(&sv[id]);
        }

        // Erase chunk boundaries (0, 255, 256, 511, 512) and every 3rd element.
        std::unordered_set<std::uint32_t> erased_indices;
        for (int i = 0; i < kInitial; ++i) {
            if (i % 3 == 0 || i == 255 || i == 256 || i == 511 || i == 512) {
                erased_indices.insert(ids[i].index);
                sv.erase(ids[i]);
                assert(!sv.is_allocated(ids[i]));
            }
        }

        const std::size_t expected_after_erase =
            static_cast<std::size_t>(kInitial) - erased_indices.size();
        assert(sv.size() == expected_after_erase);
        assert(NonMovable::live_count == static_cast<int>(expected_after_erase));

        // Non-erased pointers must still be identical.
        for (int i = 0; i < kInitial; ++i) {
            if (!erased_indices.contains(ids[i].index)) {
                assert(sv.is_allocated(ids[i]));
                assert(&sv[ids[i]] == ptrs[i]);
                assert(sv[ids[i]].value == i);
            }
        }

        // Iterate with holes (mutable and const).
        std::size_t iter_count = 0;
        for (auto& item : sv) {
            assert(item.value >= 0 && item.value < kInitial);
            assert(!erased_indices.contains(ids[item.value].index));
            ++iter_count;
        }
        assert(iter_count == expected_after_erase);

        const auto& csv = sv;
        std::size_t const_iter_count = 0;
        for (auto it = csv.cbegin(); it != csv.cend(); ++it) {
            assert(it->value >= 0 && it->value < kInitial);
            ++const_iter_count;
        }
        assert(const_iter_count == expected_after_erase);

        // Recycle all erased SlotIds.
        std::unordered_set<std::uint32_t> recycled;
        for (std::size_t k = 0; k < erased_indices.size(); ++k) {
            auto new_id = sv.insert(10000 + static_cast<int>(k), 999ULL);
            assert(erased_indices.contains(new_id.index));
            recycled.insert(new_id.index);
            assert(sv.is_allocated(new_id));
        }
        assert(recycled == erased_indices);
        assert(sv.size() == static_cast<std::size_t>(kInitial));
        assert(NonMovable::live_count == kInitial);
    }
    assert(NonMovable::live_count == 0);
}

} // namespace

int main() {
    TestPointerStabilityAndNonMovable();
    TestEraseRecycleAndIterationWithHoles();
    return 0;
}
