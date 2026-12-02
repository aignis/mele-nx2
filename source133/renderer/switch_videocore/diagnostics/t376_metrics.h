#pragma once
#include "t1030_stat_counter.h"
#include <atomic>
#include <cstdint>
namespace T376 {
inline T1030::Counter flushes{}, flush_bytes{}, read_memory_calls{}, invalidates{};
}
