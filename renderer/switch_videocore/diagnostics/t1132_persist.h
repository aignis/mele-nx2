// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include "t1125_dispatch.h"

namespace T1132 {
constexpr size_t WriteLimit = 65536;
constexpr size_t HeaderSpace = 96;

// A partial or unsynced copy can remain on the primary descriptor.
inline uint32_t Checksum(const char* data, size_t size) {
    uint32_t h = 2166136261u;
    for (size_t i = 0; i < size; ++i) h = (h ^ static_cast<unsigned char>(data[i])) * 16777619u;
    return h;
}

// The producer builds its text at storage + HeaderSpace. Headers reuse space
// preceding the remaining text, only after its previous write has returned.
// Offsets allow reconstruction across both sinks after a mid-dump failure.
template<size_t N, class Write>
bool Flush(char (&storage)[N], size_t used, Write write) {
    static_assert(N > HeaderSpace);
    if (used > N - HeaderSpace) return false;
    char* payload = storage + HeaderSpace;
    if (used <= WriteLimit) return write(payload, used);
    size_t offset = 0;
    bool complete = true;
    while (offset < used) {
        size_t count = std::min(WriteLimit - HeaderSpace, used - offset);
        // All producer records fit in one fragment. Keep each line intact.
        if (offset + count < used) {
            while (count && payload[offset + count - 1] != '\n') --count;
            if (!count) return false;
        }
        char header[HeaderSpace];
        const int n = std::snprintf(header, sizeof(header),
            "T1132_CHUNK offset=%zu bytes=%zu total=%zu fnv1a32=%08x\n",
            offset, count, used, Checksum(payload+offset, count));
        if (n <= 0 || size_t(n) >= sizeof(header)) return false;
        char* frame = payload + offset - n;
        std::memcpy(frame, header, size_t(n));
        if (!write(frame, size_t(n) + count)) complete = false;
        offset += count;
    }
    return complete;
}

// Called only by the two waits in the opt-in isolation path. This record is
// durable before entering Finish if either preopened sink can write and sync.
template<class Write, class Finish>
void CheckpointAndFinish(Write write, Finish finish) {
    const auto packed = T1125::progress.load(std::memory_order_acquire);
    char line[112];
    const int n = std::snprintf(line, sizeof(line),
        "T1132_BEFORE_FINISH ordinal=%llu phase=%s cs=d0b46c74\n",
        static_cast<unsigned long long>(packed >> 2), T1125::Name(packed));
    if (n > 0 && size_t(n) < sizeof(line)) (void)write(line, size_t(n));
    finish();
}
}
