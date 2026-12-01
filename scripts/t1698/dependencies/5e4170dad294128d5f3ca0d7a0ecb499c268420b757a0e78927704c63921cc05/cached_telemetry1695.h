#pragma once
#include "telemetry-contract.h"
#include <atomic>
#include <mutex>
#include <cstring>
#include <unordered_map>
namespace CachedTelemetry1695 {
inline std::mutex mutex;
inline bool sealed{};
inline std::atomic<bool> requested{};
inline std::atomic<uint64_t> hash_bytes{};
inline Me1CachedTelemetry published{ME1_CACHED_ABI,0,0,0,ME1_CACHED_UNKNOWN,ME1_CACHED_UNKNOWN,ME1_CACHED_UNKNOWN,ME1_CACHED_UNKNOWN,0,0};
struct Types {
 bool seen{}, mixed{};
 uint32_t type=ME1_CACHED_UNKNOWN, flags=ME1_CACHED_UNKNOWN;
 void Add(uint32_t t,uint32_t f) {
  if(!seen) {seen=true;type=t;flags=f;}
  else if(type!=t || flags!=f) mixed=true;
 }
 uint32_t Type()const{return mixed ? ME1_CACHED_UNKNOWN:type;}
 uint32_t Flags()const{return mixed ? ME1_CACHED_UNKNOWN:flags;}
};
inline Types uploads,downloads;
inline bool all_uploads_cached=true;
inline int Configure(unsigned value) {
 if(value>1)return 0;
 std::lock_guard lock(mutex);
 if(sealed)return 0;
 requested.store(value!=0,std::memory_order_relaxed);
 published.requested=value;
 return 1;
}
inline void Seal() {std::lock_guard lock(mutex);sealed=true;}
inline bool Requested(){return requested.load(std::memory_order_relaxed);}
inline void Fallback(){std::lock_guard lock(mutex);published.fallback=1;}
inline void Allocation(bool upload,uint32_t type,uint32_t flags,bool host_cached) {
 std::lock_guard lock(mutex);
 auto& types=upload ? uploads:downloads;types.Add(type,flags);
 if(upload)all_uploads_cached=all_uploads_cached && host_cached;
 published.upload_type=uploads.Type();published.upload_flags=uploads.Flags();
 published.download_type=downloads.Type();published.download_flags=downloads.Flags();
 published.effective=published.requested && uploads.seen && all_uploads_cached;
}
// Allocation metadata is not evidence of a CPU read. Only Consumed publishes it.
struct UploadMetadata {uint32_t type,flags;bool cached,fallback;};
// Process-lifetime storage avoids static destruction order against renderer teardown.
inline auto& UploadMetadataMap() {
 static auto* map=new std::unordered_map<uintptr_t,UploadMetadata>;
 return *map;
}
inline void Track(uintptr_t key,uint32_t type,uint32_t flags,bool cached,bool fallback) {
 std::lock_guard lock(mutex);UploadMetadataMap()[key]={type,flags,cached,fallback};
}
inline void Forget(uintptr_t key){std::lock_guard lock(mutex);UploadMetadataMap().erase(key);}
inline void Consumed(uintptr_t key,uint64_t hashed_bytes) {
 if(!hashed_bytes)return;
 std::lock_guard lock(mutex);
 const auto it=UploadMetadataMap().find(key);
 const UploadMetadata m=it==UploadMetadataMap().end()
   ? UploadMetadata{ME1_CACHED_UNKNOWN,ME1_CACHED_UNKNOWN,false,false}:it->second;
 uploads.Add(m.type,m.flags);
 all_uploads_cached=all_uploads_cached && m.cached;
 published.upload_type=uploads.Type();published.upload_flags=uploads.Flags();
 published.effective=published.requested && uploads.seen && all_uploads_cached;
 if(m.fallback)published.fallback=1;
}
// Count only completed real hash calls, including the reference OFF path.
inline void Hashed(uint64_t bytes){hash_bytes.fetch_add(bytes,std::memory_order_relaxed);}
inline void FrameCompleted() {
 std::lock_guard lock(mutex);
 published.xxh3_bytes=hash_bytes.load(std::memory_order_relaxed);
 ++published.frames;
}
inline int Snapshot(Me1CachedTelemetry* out) {
 if(!out)return 0;
 std::lock_guard lock(mutex);
 const auto snapshot=published;
 std::memcpy(out,&snapshot,sizeof(snapshot));return 1;
}
}
