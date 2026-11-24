#include <atomic>
#include <cstdint>
static_assert(sizeof(std::atomic<std::uint32_t>)==sizeof(std::uint32_t));
static_assert(alignof(std::atomic<std::uint32_t>)==alignof(std::uint32_t));
