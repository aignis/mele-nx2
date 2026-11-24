// Test-only geometry and BDA descriptor window, shared by driver entry and test.
#pragma once
#include <cstdint>
namespace T8DmaTest {
inline constexpr std::uint64_t GuestBase = 0x4000000;
inline constexpr std::uint64_t ArenaBytes = 0x800000;
inline constexpr std::uint32_t JoinBytes = 0x20000;
inline constexpr std::uint32_t InnerOffset = 0x8000;
inline constexpr std::uint32_t InnerBytes = 0x10000;
inline constexpr std::uint32_t ControlOffset = 0x40000;
inline constexpr std::uint32_t ControlBytes = 0x10000;
inline constexpr std::uint32_t PageBits = 14;
inline constexpr std::uint64_t DescriptorOffset = 0;
inline constexpr std::uint64_t DescriptorBytes = 0x10000;
inline constexpr std::uint64_t EntryBytes = 8;
inline constexpr std::uint64_t GuestCoverageEnd = (DescriptorBytes / EntryBytes) << PageBits;
static_assert(DescriptorOffset == 0 && DescriptorBytes % EntryBytes == 0);
static_assert(GuestBase + ArenaBytes <= GuestCoverageEnd);
static_assert(JoinBytes <= ArenaBytes && ControlOffset + ControlBytes <= ArenaBytes);
static_assert(InnerOffset + InnerBytes <= JoinBytes && InnerBytes % (64 * 4) == 0);
}
