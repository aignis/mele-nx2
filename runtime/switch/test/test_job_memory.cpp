// Link with lift_job_memory.c, lift_nro_io.c and the production libounce/wrap flags.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <malloc.h>
#include <new>
#include <switch.h>
#include "lift_diag.h"
#include "lift_job_memory.h"
#include "lift_guest_timing.h"

static constexpr auto partial = "sdmc:/job-memory-test.partial";
static constexpr uint64_t cache_bytes = (UINT64_C(1) << 32) + 128;

static void check_mallinfo() {
    const auto m = mallinfo();
    static_assert(sizeof m.arena == 8 && sizeof m.uordblks == 8 && sizeof m.fordblks == 8);
    assert(!m.arena && !m.uordblks && !m.fordblks);
}

int main() {
    fsdevMountSdmc();
    assert(!lift_diag_enabled());
    check_mallinfo();
    LiftMemorySample start, held, released;
    LiftJobFailure none{};
    lift_memory_sample(&start);
    void *p = std::malloc(12345);
    assert(p);
    const auto usable = malloc_usable_size(p);
    assert(usable >= 12345);
    lift_memory_vk_alloc(1, 9, 64, LIFT_VK_STAGING);
    lift_memory_vk_alloc(1, 10, cache_bytes, LIFT_VK_GUEST_CACHE);
    lift_memory_vk_free(1, 9);
    lift_job_memory_close(1, 101, LIFT_JOB_OK, false, &start, &none);
    check_mallinfo();
    lift_memory_sample(&held);
    assert(held.heap.allocated - start.heap.allocated == usable);
    assert(held.heap.freed == start.heap.freed);
    assert(held.vk[LIFT_VK_STAGING].allocated == 64 && held.vk[LIFT_VK_STAGING].freed == 64);
    assert(held.vk[LIFT_VK_GUEST_CACHE].allocated == cache_bytes && !held.vk[LIFT_VK_GUEST_CACHE].freed);

    volatile size_t impossible = SIZE_MAX - 4095;
    void *replacement = std::realloc(p, impossible);
    assert(!replacement);
    lift_memory_sample(&released);
    assert(released.heap_failures - held.heap_failures == 1);
    assert(released.heap.allocated == held.heap.allocated && released.heap.freed == held.heap.freed);

    std::free(p);
    lift_memory_vk_free(1, 10);
    lift_job_memory_close(2, 102, LIFT_JOB_OK, false, &held, &none);
    lift_memory_sample(&released);
    assert(released.heap.freed - start.heap.freed == usable);
    assert(released.vk[LIFT_VK_GUEST_CACHE].freed == cache_bytes);
    assert(!released.vk_unknown_free && !released.vk_untracked);
    check_mallinfo();

    // This libounce's realloc(p, 0) returns an owned minimum-size block.
    p = std::calloc(1, 256);
    assert(p);
    const auto old_usable = malloc_usable_size(p);
    LiftMemorySample before_zero, after_zero;
    lift_memory_sample(&before_zero);
    replacement = std::realloc(p, 0);
    assert(replacement);
    const auto zero_usable = malloc_usable_size(replacement);
    lift_memory_sample(&after_zero);
    assert(after_zero.heap.allocated - before_zero.heap.allocated == zero_usable);
    assert(after_zero.heap.freed - before_zero.heap.freed == old_usable);
    std::free(replacement);

    // Both keys hash to the same slot. Removing the first must preserve the second.
    lift_memory_vk_alloc(1, 7, 256, LIFT_VK_UPLOAD_POOL);
    lift_memory_vk_alloc(2, 4, 512, LIFT_VK_COMPUTE_CACHE);
    lift_memory_vk_free(1, 7);
    lift_memory_vk_destroy(2);
    lift_memory_sample(&released);
    assert(released.vk[LIFT_VK_UPLOAD_POOL].freed == 256);
    assert(released.vk[LIFT_VK_COMPUTE_CACHE].freed == 512 && released.vk_device_release == 512);

    LiftJobFailure failure{};
    try {
        throw std::bad_alloc{};
    } catch (const std::exception& error) {
        lift_job_failure_note(&failure, "replay.draw_shaders", error.what());
    }
    lift_job_failure_note(&failure, "replay.simple", "fallback must not replace the first exception");
    lift_job_memory_close(3, 103, LIFT_JOB_FAILED, true, &released, &failure);

    LiftJobFailure later{};
    lift_job_failure_note(&later, "replay.chain", "later failure");
    for (uint64_t attempt = 4; attempt <= 22; ++attempt)
        lift_job_memory_close(attempt, 100 + attempt, LIFT_JOB_FAILED, false, &released, &later);
    LiftRenderJob job{};
    job.flip_id = 123;
    job.buffer_addr = 0x56420000;
    const uint64_t begin = lift_guest_timing_begin();
    lift_guest_ceiling_sink(&job, nullptr);
    lift_guest_timing_end(&job, begin);
    FILE *f = std::fopen(partial, "r");
    assert(!f);
    lift_incident_backoff(122, later.phase, later.cause);
    lift_incident_dump();
    lift_perf_dump();

    f = std::fopen(partial, "r");
    assert(f);
    static char log[LIFT_JOB_MEMORY_DUMP_SIZE + LIFT_GUEST_TIMING_DUMP_SIZE];
    std::fread(log, 1, sizeof log - 1, f);
    std::fclose(f);
    assert(std::strstr(log, "first_backoff flip=122 phase=replay.chain"));
    assert(std::strstr(log, "GUEST_TIMING mode=immediate total=1 retained=1"));
    assert(std::strstr(log, "GUEST_FLIP flip=123"));
    assert(std::strstr(log, "JOB_FIRST_EXCEPTION flip=103 phase=replay.draw_shaders cause="));
    assert(std::strstr(log, "JOB_STREAK_EXCEPTION flip=103 phase=replay.draw_shaders cause="));
    assert(!std::strstr(log, "JOB_STREAK_EXCEPTION flip=104"));
    assert(std::strstr(log, "flip=101 result=ok edge=before") && std::strstr(log, "flip=101 result=ok edge=after"));
    assert(std::strstr(log, "guest_cache=4294967424/0") && std::strstr(log, "guest_cache=4294967424/4294967424"));
    f = std::fopen("sdmc:/job-memory-test.ok", "w");
    assert(f);
    std::fprintf(f, "mallinfo size=%zu arena=0 inuse=0 free=0\n", sizeof(struct mallinfo));
    std::fprintf(f, "mimalloc held=%zu released=%zu failed_realloc=1\n", usable, usable);
    std::fprintf(f, "vk staging=64 cache=%llu first_exception=103 backoff=122 DIAG=off\n",
                 (unsigned long long)cache_bytes);
    std::fclose(f);
}
