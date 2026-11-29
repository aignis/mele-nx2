#pragma once
#include <cstdint>
namespace SlmTrial {
constexpr uint32_t Lanes=32, Words=64, Iterations=128;
constexpr uint64_t AdditionalLimit=32ull*1024*1024;
constexpr uint64_t TimeoutNs=5000000000ull;
inline uint32_t Step(uint32_t x) { return x*1664525u+1013904223u; }
inline uint32_t Expected(uint32_t x, bool private_work) {
    if (!private_work) { for (unsigned i=0;i<Iterations;++i) x=Step(x); return x; }
    uint32_t scratch[Words];
    for (auto& v:scratch) { x=Step(x); v=x; }
    for (unsigned i=0;i<Iterations;++i) {
        x=Step(scratch[x&63u]^x); scratch[(x>>8)&63u]=x+i;
    }
    for (auto v:scratch) x=Step(x^v);
    return x;
}
}
