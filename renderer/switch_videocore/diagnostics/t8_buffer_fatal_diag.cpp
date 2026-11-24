// SPDX-License-Identifier: GPL-2.0-or-later
// Embedded exactly once in the generated buffer.cpp, alongside pristine 053c7d1f.
#include "t8_buffer_fatal_diag.h"
#include <cstdlib>
#ifndef __SWITCH__
#include <time.h>
extern "C" uint64_t t8_oom_test_tick() {
    timespec ts{}; clock_gettime(CLOCK_MONOTONIC, &ts);
    return uint64_t(ts.tv_sec) * 1000000000ULL + uint64_t(ts.tv_nsec);
}
extern "C" uint64_t t8_oom_test_tick_freq() { return 1000000000ULL; }
#endif
#include "t8_oom_diag.cpp"
namespace {
int buffer_fatal_fd = -1;
struct FatalLine {
    char data[768]{}; size_t n = 0;
    void add(const char* s) { while (*s && n < sizeof(data)) data[n++] = *s++; }
    void num(uint64_t v) {
        char digits[20]; unsigned count = 0;
        do { digits[count++] = char('0' + v % 10); v /= 10; } while (v);
        while (count && n < sizeof(data)) data[n++] = digits[--count];
    }
};
bool persist_fatal(const char* data, size_t size) {
    unsigned attempts = 0;
    while (size && attempts++ < 1024) {
        const ssize_t written = write(buffer_fatal_fd, data, size);
        if (written < 0 && errno == EINTR) continue;
        if (written <= 0) return false;
        data += written; size -= size_t(written);
    }
    if (size) return false;
    for (unsigned i = 0; i < 16; ++i) {
        if (fsync(buffer_fatal_fd) == 0) return true;
        if (errno != EINTR) return false;
    }
    return false;
}
}
extern "C" void t8_buffer_diag_init(VmaAllocator allocator, VkDevice device, int budget,
                                      VmaAllocatorCreateFlags flags,
                                      PFN_vkGetDeviceBufferMemoryRequirements query) {
    t8_oom_init(allocator, device, budget, flags, query);
    if (buffer_fatal_fd >= 0) close(buffer_fatal_fd);
    buffer_fatal_fd = -1;
    if (!copy_id(build_id, lift_session_build()) || !copy_id(run_id, lift_session_run())) return;
    buffer_fatal_fd = open("sdmc:/me1/t8-buffer-fatal.log", O_WRONLY | O_CREAT | O_APPEND, 0666);
}
[[noreturn]] void t8_buffer_fatal(VmaAllocator allocator, const VkBufferCreateInfo* buffer,
                                const VmaAllocationCreateInfo* alloc,
                                T8BufferFailure cause, VkResult result) {
    // Preserve the accepted rich VMA report, with its actual VkResult. The separate
    // preopened terminal journal needs no OOM-writer lock or shared scratch buffer.
    if (cause == T8_BUFFER_VMA_FAILURE) t8_oom_report(allocator, buffer, alloc, result);
    FatalLine line;
    line.add("T8_BUFFER_FATAL schema=1 build="); line.add(build_id);
    line.add(" run="); line.add(run_id); line.add(" tick="); line.num(oom_tick());
    line.add(" cause="); line.add(cause == T8_BUFFER_VMA_FAILURE ? "vma_create" : "bda_zero");
    line.add(" vk_result_available="); line.num(cause == T8_BUFFER_VMA_FAILURE);
    if (cause == T8_BUFFER_VMA_FAILURE) {
        line.add(" vk_result=");
        int64_t value = result;
        if (value < 0) { line.add("-"); value = -value; }
        line.num(uint64_t(value));
    }
    line.add(" size="); line.num(buffer->size);
    line.add(" fresh_allocation_released="); line.num(cause == T8_BUFFER_BDA_ZERO);
    line.add(" ownership_published=0 allocation_retries=0 stop=abort\n");
    // An I/O failure cannot be made persistent by assertion/exception handling.
    // Regardless of persistence outcome, returning an empty Buffer is forbidden.
    if (buffer_fatal_fd >= 0) (void)persist_fatal(line.data, line.n);
    std::abort();
}
