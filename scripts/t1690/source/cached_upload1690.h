#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <mutex>
#ifdef __SWITCH__
#include "lift_session.h"
#endif

// Configuration is immutable after BufferCache construction, before the guest.
// This policy does not change A/B, snapshots, downloads or driver internals.
namespace CachedUpload1690 {
inline std::once_flag freeze_once;
inline bool enabled{};
inline FILE* journal{};
inline std::mutex log_mutex;
inline bool Read(const char* path) {
    FILE* f=std::fopen(path,"rb");
    if (!f) return false;
    int a=std::fgetc(f), b=std::fgetc(f), c=EOF;
    if(b=='\r') { b=std::fgetc(f); if(b=='\n') c=std::fgetc(f); }
    else if(b=='\n') c=std::fgetc(f);
    std::fclose(f);
    return a=='1' && (b==EOF || (b=='\n' && c==EOF));
}
inline void Record(const char* event, uint32_t type, uint32_t flags, int result=0) {
    std::lock_guard lock(log_mutex);
    std::fprintf(stderr,"CACHED_UPLOAD1690 enabled=%u event=%s memory_type=%u flags=0x%x result=%d\n",enabled,event,type,flags,result);
    if(journal) {
        std::fprintf(journal,"CACHED_UPLOAD1690 enabled=%u event=%s memory_type=%u flags=0x%x result=%d\n",enabled,event,type,flags,result);
        std::fflush(journal);
    }
}
inline void Freeze(const char* path="sdmc:/me1/cached-upload-on133.flag") {
    std::call_once(freeze_once,[&] {
#ifdef __SWITCH__
        char p[1024];
        if(lift_session_path(p,sizeof(p),"cached-upload1690.log")) journal=std::fopen(p,"wb");
#endif
        enabled=Read(path);
        Record(enabled ? "frozen_on" : "frozen_off",UINT32_MAX,0);
    });
}
// All Vulkan nonCoherentAtomSize/minAlignment values are powers of two.
inline uint64_t Alignment(uint64_t requested,uint64_t atom) { return std::max(requested,atom); }
inline uint64_t Padded(uint64_t size,uint64_t atom) { return (size+atom-1)&~(atom-1); }
inline bool Use(bool has_scanner) { return enabled && has_scanner; }
inline constexpr uint64_t RingBytes=16ull*1024*1024;
}
