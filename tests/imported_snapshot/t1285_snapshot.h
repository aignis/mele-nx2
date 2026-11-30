#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>

// Single recording owner. No descriptors/offsets survive a BindBuffers call.
namespace T1285 {
struct Range { uint64_t address, size; };
inline bool enabled{}, frozen{}, consumer{}, uncertain{};
inline std::vector<Range> writes;
struct Counters {
    uint64_t considered{}, copied{}, bytes{}, excluded{}, dirty{}, image{}, pressure{};
    uint64_t high_offset{}, max_copy{}, submits{};
};
inline Counters counts;
inline bool Overlap(Range a, Range b) {
    return a.size && b.size && (a.address <= b.address ? b.address-a.address < a.size
                                                       : a.address-b.address < b.size);
}
inline void Written(uint64_t a, uint64_t n) {
    if (!enabled || !n || uncertain) return;
    if (n > UINT64_MAX-a || writes.size() >= 4096) { uncertain=true; return; }
    Range r{a,n};
    for (auto it=writes.begin();it!=writes.end();) {
        if (Overlap(*it,r)) {
            const auto end=std::max(it->address+it->size,r.address+r.size);
            r.address=std::min(it->address,r.address); r.size=end-r.address;
            it=writes.erase(it);
        } else ++it;
    }
    writes.push_back(r);
}
inline bool Untouched(uint64_t a, uint64_t n) {
    return !uncertain && std::none_of(writes.begin(),writes.end(),[&](Range r){return Overlap(r,{a,n});});
}
inline void Freeze(const char* path) {
    if (frozen) return;
    frozen=true;
    if (FILE* f=std::fopen(path,"rb")) { enabled=std::fgetc(f)=='1'; std::fclose(f); }
    std::printf("T1285 frozen enabled=%d snapshot_pool_limit=4194304 lazy=1 restart_required=1\n",enabled);
}
}
