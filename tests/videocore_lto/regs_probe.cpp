// AArch64 Linux syscall fixture. Regs::SetDefaults is linked from Switch objects.
#include <cstddef>
#include "video_core/amdgpu/regs.h"

static AmdGpu::Regs regs;
static unsigned int previous[AmdGpu::Regs::NumRegs];

extern "C" void* memset(void* dst, int value, std::size_t count) {
    auto p = static_cast<volatile unsigned char*>(dst);
    while (count--) *p++ = static_cast<unsigned char>(value);
    return dst;
}
extern "C" void* memcpy(void* dst, const void* src, std::size_t count) {
    auto p = static_cast<volatile unsigned char*>(dst);
    auto q = static_cast<const volatile unsigned char*>(src);
    while (count--) *p++ = *q++;
    return dst;
}
static long syscall3(long number, long a, long b, long c) {
    register long x0 asm("x0") = a;
    register long x1 asm("x1") = b;
    register long x2 asm("x2") = c;
    register long x8 asm("x8") = number;
    asm volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory");
    return x0;
}
// Forced guest-memory headers retain an unused vector destructor. Allocations,
// static constructors and destruction are outside this freestanding fixture.
void operator delete(void*, std::size_t) noexcept {
    syscall3(93, 4, 0, 0);
    __builtin_unreachable();
}
extern "C" void _start() {
    for (auto& word : regs.reg_array) word = 0x12345678;
    regs.SetDefaults();
    for (unsigned i = 0; i < AmdGpu::Regs::NumRegs; ++i) {
        previous[i] = regs.reg_array[i];
        regs.reg_array[i] = 0xfedcba98;
    }
    regs.SetDefaults();
    for (unsigned i = 0; i < AmdGpu::Regs::NumRegs; ++i) {
        if (previous[i] != regs.reg_array[i]) syscall3(93, 2, 0, 0);
    }
    auto data = reinterpret_cast<const unsigned char*>(regs.reg_array.data());
    long remaining = sizeof(regs.reg_array);
    while (remaining) {
        long size = syscall3(64, 1, reinterpret_cast<long>(data), remaining);
        if (size <= 0 || size > remaining) syscall3(93, 3, 0, 0);
        data += size;
        remaining -= size;
    }
    syscall3(93, 0, 0, 0);
    __builtin_unreachable();
}
