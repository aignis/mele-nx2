#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifdef _WIN32
#include <process.h>
#include <windows.h>
typedef HANDLE TestThread;
#define THREAD_RET unsigned __stdcall
#define THREAD_CREATE(t, f, a) (((*(t) = (HANDLE)_beginthreadex(0, 0, (unsigned (__stdcall *)(void *))(f), (a), 0, 0)) != 0) ? 0 : -1)
#define THREAD_JOIN(t) do { WaitForSingleObject((t), INFINITE); CloseHandle(t); } while (0)
#else
#include <pthread.h>
typedef pthread_t TestThread;
#define THREAD_RET void *
#define THREAD_CREATE(t, f, a) pthread_create((t), 0, (f), (a))
#define THREAD_JOIN(t) pthread_join((t), 0)
#endif

#include "../runtime/switch/source/lift_trace_stats.h"
#include "../runtime/switch/source/lift_trace_ring.h"

#define WRITERS 8
#define ITERATIONS 100000u

static LiftTraceStats stats;
static volatile int running = 1;
static volatile int bad_snapshot;
#ifndef TRACE_STRESS_UNSAFE
#ifdef _WIN32
static CRITICAL_SECTION stats_lock;
static void lock_stats(void *ctx) { (void)ctx; EnterCriticalSection(&stats_lock); }
static void unlock_stats(void *ctx) { (void)ctx; LeaveCriticalSection(&stats_lock); }
#else
static pthread_mutex_t stats_lock = PTHREAD_MUTEX_INITIALIZER;
static void lock_stats(void *ctx) { (void)ctx; pthread_mutex_lock(&stats_lock); }
static void unlock_stats(void *ctx) { (void)ctx; pthread_mutex_unlock(&stats_lock); }
#endif
#else
static void lock_stats(void *ctx) { (void)ctx; }
static void unlock_stats(void *ctx) { (void)ctx; }
#endif

static LiftTraceRecord ring_records[2048];
static LiftTraceRing ring = { ring_records, 2048, 0, lock_stats, unlock_stats, 0 };

static const char *worker_name(unsigned i) {
    static const char *names[WRITERS] = {
        "worker-0", "worker-1", "worker-2", "worker-3",
        "worker-4", "worker-5", "worker-6", "worker-7"
    };
    return names[i];
}

typedef struct { unsigned seen; uint64_t last; int bad; } RingCheck;
static void ring_visit(const LiftTraceRecord *record, void *context) {
    RingCheck *check = (RingCheck *)context;
    if ((check->seen && record->seq != check->last + 1) || !record->text[0]) check->bad = 1;
    check->last = record->seq;
    check->seen++;
}

static THREAD_RET writer(void *arg) {
    unsigned i = (unsigned)(uintptr_t)arg;
    for (unsigned n = 0; n < ITERATIONS; n++) {
        lift_trace_stats_add(&stats, "sceFiosFHOpenSync", lock_stats, unlock_stats, 0);
        lift_trace_stats_add(&stats, worker_name(i), lock_stats, unlock_stats, 0);
        char line[48];
        int len = snprintf(line, sizeof line, "%u:%u\n", i, n);
        lift_trace_ring_push(&ring, line, (size_t)len, 0, 0);
    }
#ifdef _WIN32
    return 0;
#else
    return 0;
#endif
}

static THREAD_RET reader(void *arg) {
    (void)arg;
    LiftTraceNameCount snapshot[LIFT_TRACE_STATS_CAP];
    while (__atomic_load_n(&running, __ATOMIC_RELAXED)) {
        size_t n = lift_trace_stats_snapshot(&stats, snapshot, LIFT_TRACE_STATS_CAP,
                                             lock_stats, unlock_stats, 0);
        if (n > LIFT_TRACE_STATS_CAP) __atomic_store_n(&bad_snapshot, 1, __ATOMIC_RELAXED);
        for (size_t i = 0; i < n; i++) {
            if (!snapshot[i].name) __atomic_store_n(&bad_snapshot, 1, __ATOMIC_RELAXED);
            for (size_t j = i + 1; j < n; j++)
                if (snapshot[i].name && snapshot[j].name &&
                    strcmp(snapshot[i].name, snapshot[j].name) == 0)
                    __atomic_store_n(&bad_snapshot, 1, __ATOMIC_RELAXED);
        }
        RingCheck check = {0, 0, 0};
        unsigned expected = lift_trace_ring_visit(&ring, ring_visit, &check);
        if (check.seen != expected || check.bad)
            __atomic_store_n(&bad_snapshot, 1, __ATOMIC_RELAXED);
    }
#ifdef _WIN32
    return 0;
#else
    return 0;
#endif
}

static unsigned count_for(const LiftTraceNameCount *rows, size_t n, const char *name) {
    for (size_t i = 0; i < n; i++) if (strcmp(rows[i].name, name) == 0) return rows[i].count;
    return 0;
}

int main(void) {
#if defined(_WIN32) && !defined(TRACE_STRESS_UNSAFE)
    InitializeCriticalSection(&stats_lock);
#endif
    TestThread writers[WRITERS], read_thread;
    if (THREAD_CREATE(&read_thread, reader, 0)) return 2;
    for (unsigned i = 0; i < WRITERS; i++)
        if (THREAD_CREATE(&writers[i], writer, (void *)(uintptr_t)i)) return 3;
    for (unsigned i = 0; i < WRITERS; i++) THREAD_JOIN(writers[i]);
    __atomic_store_n(&running, 0, __ATOMIC_RELAXED);
    THREAD_JOIN(read_thread);

    LiftTraceNameCount rows[LIFT_TRACE_STATS_CAP];
    size_t n = lift_trace_stats_snapshot(&stats, rows, LIFT_TRACE_STATS_CAP,
                                         lock_stats, unlock_stats, 0);
    RingCheck ring_check = {0, 0, 0};
    unsigned ring_expected = lift_trace_ring_visit(&ring, ring_visit, &ring_check);
    unsigned common = count_for(rows, n, "sceFiosFHOpenSync");
    int ok = !__atomic_load_n(&bad_snapshot, __ATOMIC_RELAXED) &&
             ring_check.seen == ring_expected && !ring_check.bad &&
             n == WRITERS + 1 && common == WRITERS * ITERATIONS;
    for (unsigned i = 0; ok && i < WRITERS; i++)
        ok = count_for(rows, n, worker_name(i)) == ITERATIONS;
    if (!ok) fprintf(stderr,
        "trace_stats_stress: FAIL names=%zu common=%u expected=%u ring=%u/%u snapshot_bad=%d\n",
        n, common, WRITERS * ITERATIONS, ring_check.seen, ring_expected,
        __atomic_load_n(&bad_snapshot, __ATOMIC_RELAXED));
    else puts("trace_stats_stress: PASS");
#if defined(_WIN32) && !defined(TRACE_STRESS_UNSAFE)
    DeleteCriticalSection(&stats_lock);
#endif
    return ok ? 0 : 1;
}
