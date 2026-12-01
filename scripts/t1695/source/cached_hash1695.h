#pragma once
#include <xxhash.h>
#include "cached_telemetry1695.h"
namespace CachedTelemetry1695 {
inline uint64_t Hash(const void* pointer,size_t bytes) {
 const auto result=XXH3_64bits(pointer,bytes);
 Hashed(bytes);
 return result;
}
}
