#include "lift_guest_timing.h"
#include <stdio.h>
#include <time.h>

#ifndef LIFT_GUEST_CEILING
#define LIFT_GUEST_CEILING 0
#endif

enum { SAMPLES = 1024 };
typedef struct {
    uint64_t flip, begin, end, interval, outside_sink, buffer, arg;
    uint32_t spans;
} FlipTiming;
static FlipTiming samples[SAMPLES];
static uint64_t written, first_begin, last_begin, last_end;
static unsigned char timing_lock;
static void lock(void) { while (__atomic_test_and_set(&timing_lock, __ATOMIC_ACQUIRE)) {} }
static void unlock(void) { __atomic_clear(&timing_lock, __ATOMIC_RELEASE); }

void lift_guest_ceiling_sink(const LiftRenderJob *job, void *user) {
    (void)job;
    (void)user;
}

uint64_t lift_guest_timing_begin(void) {
    struct timespec time;
    clock_gettime(CLOCK_MONOTONIC, &time);
    return (uint64_t)time.tv_sec * 1000000000ull + (uint64_t)time.tv_nsec;
}

void lift_guest_timing_end(const LiftRenderJob *job, uint64_t begin) {
    const uint64_t end = lift_guest_timing_begin();
    lock();
    if (!written) first_begin = begin;
    samples[written++ % SAMPLES] = (FlipTiming){
        job->flip_id, begin, end, last_begin ? begin - last_begin : 0,
        last_end ? begin - last_end : 0, job->buffer_addr, (uint64_t)job->flip_arg, job->span_count
    };
    last_begin = begin;
    last_end = end;
    unlock();
}

size_t lift_guest_timing_format(char *out, size_t capacity) {
    char *const base = out;
    lock();
    int n = snprintf(out, capacity, "LIFT_PERF GUEST_TIMING mode=%s total=%llu retained=%llu first_ns=%llu last_ns=%llu\n",
                     LIFT_GUEST_CEILING ? "immediate" : "render",
                     (unsigned long long)written, (unsigned long long)(written < SAMPLES ? written : SAMPLES),
                     (unsigned long long)first_begin, (unsigned long long)last_begin);
    if (n < 0 || (size_t)n >= capacity) { unlock(); return 0; }
    out += n; capacity -= (size_t)n;
    const uint64_t first = written > SAMPLES ? written - SAMPLES : 0;
    for (uint64_t i = first; i < written; ++i) {
        const FlipTiming *s = &samples[i % SAMPLES];
        n = snprintf(out, capacity,
                     "LIFT_PERF GUEST_FLIP flip=%llu begin_ns=%llu interval_ns=%llu outside_sink_ns=%llu sink_ns=%llu buffer=0x%llx arg=%llu spans=%u\n",
                     (unsigned long long)s->flip, (unsigned long long)s->begin, (unsigned long long)s->interval,
                     (unsigned long long)s->outside_sink, (unsigned long long)(s->end - s->begin),
                     (unsigned long long)s->buffer, (unsigned long long)s->arg, s->spans);
        if (n < 0 || (size_t)n >= capacity) break;
        out += n; capacity -= (size_t)n;
    }
    unlock();
    return (size_t)(out - base);
}
