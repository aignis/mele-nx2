// Host compile adapter for the one Switch-only T8::GuestCast call in rasterizer.
// Matches the identity-mapped host branch's reinterpret_cast; does not alter guard.
#pragma once
#include <cstdint>
namespace T8 {
template<class T> inline T GuestCast(std::uint64_t address) {
    return reinterpret_cast<T>(address);
}
}
