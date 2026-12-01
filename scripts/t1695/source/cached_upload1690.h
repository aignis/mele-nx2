#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <mutex>
#include "cached_telemetry1695.h"
#ifdef __SWITCH__
#include "lift_session.h"
#endif

// Configuration comes from the boot selector and seals before renderer init.
// This policy does not change A/B, snapshots, downloads or driver internals.
namespace CachedUpload1690 {
inline FILE* journal{};
inline std::mutex log_mutex;
inline void Record(const char* event, uint32_t type, uint32_t flags, int result=0) {
    std::lock_guard lock(log_mutex);
    std::fprintf(stderr,"CACHED_UPLOAD1690 enabled=%u event=%s memory_type=%u flags=0x%x result=%d\n",CachedTelemetry1695::Requested(),event,type,flags,result);
    if(journal) {
        std::fprintf(journal,"CACHED_UPLOAD1690 enabled=%u event=%s memory_type=%u flags=0x%x result=%d\n",CachedTelemetry1695::Requested(),event,type,flags,result);
        std::fflush(journal);
    }
}
inline void StartJournal() {
#ifdef __SWITCH__
    char p[1024];
    if(lift_session_path(p,sizeof(p),"cached-upload1690.log")) journal=std::fopen(p,"wb");
#endif
    Record(CachedTelemetry1695::Requested() ? "configured_on" : "configured_off",UINT32_MAX,0);
}
// All Vulkan nonCoherentAtomSize/minAlignment values are powers of two.
inline uint64_t Alignment(uint64_t requested,uint64_t atom) { return std::max(requested,atom); }
inline uint64_t Padded(uint64_t size,uint64_t atom) { return (size+atom-1)&~(atom-1); }
inline bool Use(bool has_scanner) { return CachedTelemetry1695::Requested() && has_scanner; }
inline constexpr uint64_t RingBytes=16ull*1024*1024;
}
