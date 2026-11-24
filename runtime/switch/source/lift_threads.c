#include "lift_cpu_budget.h"
#include "guest_context.h"
#include "lift_diag.h"
#include "lift_hle_observer.h"
/* Cooperative guest threads (fibers) for the lifted corpus: NRO + host bench.
 * Replaces runtime/bare/threads.c (not edited). Same model: every guest thread owns a host
 * stack and a guest stack, and blocking HLE calls hand the CPU to the next runnable one.
 * Differences from bare: (1) no timer-IRQ preemption, (2) me1_thread_create publishes a
 * complete context and the host shim calls me1_switch_to only after pthread_create returns,
 * (3) deterministic
 * round-robin, so host logs are reproducible, (4) every first start / finish is logged
 * (LIFT_THREAD ...). ctx_switch / call_guest_thread come from bare/threads.S (assembled
 * from a sed copy). Guest memory is `guest` (arena pointer). */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lift_guest_arena.h"

#define THREAD_MAX 48
#ifdef LIFT_CPU_BUDGET
_Static_assert(THREAD_MAX + 1 == LIFT_CPU_BUDGET_SLOTS, "budget slot coverage");
#endif
#ifdef LIFT_HLE_OBSERVER
_Static_assert(THREAD_MAX + 1 == LIFT_HLE_OBSERVER_SLOTS, "observer slot coverage");
#endif
#ifndef HOST_STACK_SIZE
#define HOST_STACK_SIZE (256u * 1024u)
#endif
#define GUEST_STACK_SIZE 0x100000u
#define GUEST_STACK_BASE 0x06000000u
#define TLS_BLOCK 0x200u
enum { TH_FREE, TH_RUNNABLE, TH_RUNNING, TH_DONE };

typedef struct { uint64_t gpr[12], sp, nzcv, vec[64], fpcr, fpsr; } ThreadCtx;
_Static_assert(offsetof(ThreadCtx, sp)==96, "stack ABI");
_Static_assert(offsetof(ThreadCtx, nzcv)==104, "nzcv ABI");
_Static_assert(offsetof(ThreadCtx, vec)==112, "vector ABI");
_Static_assert(offsetof(ThreadCtx, fpcr)==624, "fpcr ABI");
_Static_assert(offsetof(ThreadCtx, fpsr)==632, "fpsr ABI");
_Static_assert(sizeof(ThreadCtx)==640, "context ABI");
typedef struct {
    ThreadCtx ctx;
    LiftGuestContext cpu;
    uint64_t guest_fn, guest_arg, guest_sp, tls_off, result;
    unsigned run_count;
    int state, detached;
    char host_stack[HOST_STACK_SIZE] __attribute__((aligned(16)));
} Thread;

void me1_yield(void);
static int has_runnable_other(int cur);
extern void ctx_switch(ThreadCtx *from, ThreadCtx *to);
extern uint64_t call_guest_thread(uint64_t fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t arg);
extern void *recomp_lookup_guest(uint64_t rip);

static Thread g_threads[THREAD_MAX];
static ThreadCtx g_main_ctx;
static LiftGuestContext g_main_cpu;
static uint64_t g_tls_base;
static int g_started, g_current_idx = -1, g_main_state = TH_RUNNING;
unsigned lift_thread_switches;
static unsigned g_thread_events;
static uint64_t g_last_time_value;
static unsigned g_time_calls, g_time_same, g_time_yields;

/* Dispatch quota (cooperative scheduler fairness).  The guest scheduler is cooperative: a guest thread that
 * spins on a condition another fiber must change (UE3 FlushAsyncLoading: _fn_0x73ffe0 polls [R12+0x78] while
 * the loader workers are RUNNABLE) never gives the CPU away, because it calls no blocking HLE.  Every
 * lift_yield_quota indirect dispatches (me1_diag_block / lift_diag_block call lift_quota_tick) the running fiber
 * yields if another one is RUNNABLE.  Off (0) unless -DLIFT_YIELD_QUOTA=N or ME1_YIELD_QUOTA=N (host).  It never
 * yields while the fiber is inside an HLE (lift_hle_enter/leave around host_shim_hit: a guest callback made by
 * an HLE may sit under runtime locks); after resuming nothing carries over from before the yield: the dispatch
 * SAVE frame (x8-x15, v0-v31, NZCV, RIP) lives on the fiber's own host stack, and HLE activation frames are only
 * read between the trampoline and its HLE, never across a dispatch. */
#ifndef LIFT_YIELD_QUOTA
#define LIFT_YIELD_QUOTA 4096u
#endif
unsigned lift_yield_quota = LIFT_YIELD_QUOTA;
#ifdef LIFT_STACK_PROBE
/* High-water mark of every worker fibre's host stack (painted 0xA5 at creation): bytes used, 0 = never touched. */
void lift_stack_report(void) {
    unsigned maxused = 0; int maxslot = -1;
    for (int i = 0; i < THREAD_MAX; i++) {
        if (g_threads[i].state == TH_FREE) continue;
        const unsigned char *b = (const unsigned char *)g_threads[i].host_stack;
        unsigned off = 0;
        while (off < HOST_STACK_SIZE && b[off] == 0xA5) off++;
        unsigned used = HOST_STACK_SIZE - off;
        if (used > maxused) { maxused = used; maxslot = i; }
        LIFT_DIAG_PRINTF("LIFT_STACK slot=%d used=%u of=%u\n", i, used, (unsigned)HOST_STACK_SIZE);
    }
    LIFT_DIAG_PRINTF("LIFT_STACK_MAX slot=%d used=%u of=%u\n", maxslot, maxused, (unsigned)HOST_STACK_SIZE);
}
#endif
unsigned long long lift_quota_yields, lift_quota_skipped_hle;
/* Same cooperative-scheduler counter consumed by indirect dispatch and spin ticks.
 * Hidden for direct PIE addressing on Linux/Horizon; not a new per-fiber quota.
 * A native-thread scheduler must migrate this counter together with its C users. */
unsigned lift_quota_left __attribute__((visibility("hidden"))) = 0xffffffffu;
#ifdef LIFT_SPIN_BENCH_COUNTERS
/* Diagnostic only; no stores on the production fast path. Slow calls count
 * quota exhaustion, not necessarily an actual yield (guards still apply). */
unsigned long long lift_spin_fast_hits __attribute__((visibility("hidden")));
unsigned long long lift_spin_slow_calls __attribute__((visibility("hidden")));
#endif
static unsigned g_hle_depth[THREAD_MAX + 1];
void lift_hle_enter(void) { int s = g_current_idx + 1; if (s >= 0 && s <= THREAD_MAX) g_hle_depth[s]++; }
void lift_hle_leave(void) { int s = g_current_idx + 1; if (s >= 0 && s <= THREAD_MAX && g_hle_depth[s]) g_hle_depth[s]--; }
void lift_quota_tick(void) {
    if (__builtin_expect(lift_quota_left > 1u, 1)) { lift_quota_left--; return; }
    lift_quota_left = lift_yield_quota ? lift_yield_quota : 0xffffffffu;
    if (!lift_yield_quota || !g_started) return;
    int s = g_current_idx + 1;
    if (s < 0 || s > THREAD_MAX) return;
    if (g_hle_depth[s]) { lift_quota_skipped_hle++; return; }
    if (!has_runnable_other(g_current_idx)) return;
    lift_quota_yields++;
#ifdef LIFT_STACK_PROBE
    if ((lift_quota_yields & 0x3fffu) == 0) lift_stack_report();
#endif
    if (lift_quota_yields <= 16u || (lift_quota_yields & 0xffffu) == 0)
        LIFT_DIAG_PRINTF("LIFT_QUOTA_YIELD n=%llu slot=%d\n", lift_quota_yields, g_current_idx);
    me1_yield();
}

static void thread_event(const char *kind, int slot, int aux) {
    if (g_thread_events < 4096u)
        LIFT_DIAG_PRINTF("HOST_THREAD_EVENT n=%u kind=%s slot=%d aux=%d\n", ++g_thread_events, kind, slot, aux);
}

static int has_runnable_other(int cur) {
    if (cur != -1 && g_main_state == TH_RUNNABLE) return 1;
    for (int i = 0; i < THREAD_MAX; i++)
        if (i != cur && g_threads[i].state == TH_RUNNABLE) return 1;
    return 0;
}

/* lift_equeue.c: an infinite wait with no other runnable fiber can never be released. */
int me1_has_runnable_other(void) { return g_started && has_runnable_other(g_current_idx); }

/* Bind the scheduler main CPU on the OS thread which actually runs guest code.
 * Initialization may happen on the UI thread; TLS activation does not migrate. */
void me1_threads_activate_main(void) {
    lift_guest_context_activate(&g_main_cpu);
}

void me1_threads_init(uint64_t tls_base) {
    lift_guest_context_reset(&g_main_cpu);
    me1_threads_activate_main();
#ifdef LIFT_HLE_OBSERVER
    for (int slot = -1; slot < THREAD_MAX; ++slot) lift_hle_observer_reset(slot);
#endif
#ifdef LIFT_CPU_BUDGET
    for (int slot = -1; slot < THREAD_MAX; ++slot) lift_cpu_budget_reset(slot);
#endif
    g_tls_base = tls_base; g_started = 1; g_current_idx = -1; g_main_state = TH_RUNNING; g_thread_events = 0;
    {
        const char *q = getenv("ME1_YIELD_QUOTA");
        if (q && *q) lift_yield_quota = (unsigned)strtoul(q, NULL, 0);
        lift_quota_left = lift_yield_quota ? lift_yield_quota : 0xffffffffu;
        LIFT_DIAG_PRINTF("LIFT_YIELD_QUOTA %u\n", lift_yield_quota);
    }
    for (int i = 0; i < THREAD_MAX; i++) g_threads[i].state = TH_FREE;
}
static ThreadCtx *slot_ctx(int idx) { return idx < 0 ? &g_main_ctx : &g_threads[idx].ctx; }

static void thread_start(void) {
    Thread *t = &g_threads[g_current_idx];
    t->run_count++;
    LIFT_DIAG_PRINTF("LIFT_THREAD start slot=%d run=%u fn=0x%llx arg=0x%llx\n", g_current_idx, t->run_count,
           (unsigned long long)t->guest_fn, (unsigned long long)t->guest_arg);
    t->state = TH_RUNNING;
    uint64_t host_fn = (uint64_t)(uintptr_t)recomp_lookup_guest(t->guest_fn);
    if (host_fn) t->result = call_guest_thread(host_fn, (uint64_t)(uintptr_t)guest, t->guest_sp, t->tls_off, t->guest_arg);
    else fprintf(stderr, "LIFT_THREAD no_lifted_code fn=0x%llx\n", (unsigned long long)t->guest_fn);
#ifdef LIFT_HLE_OBSERVER
    lift_hle_observer_retire(g_current_idx);
#endif
#ifdef LIFT_CPU_BUDGET
    lift_cpu_budget_reset(g_current_idx);
#endif
    t->state = t->detached ? TH_FREE : TH_DONE;
    LIFT_DIAG_PRINTF("LIFT_THREAD done slot=%d result=0x%llx\n", g_current_idx, (unsigned long long)t->result);
    for (;;) me1_yield();
}

void me1_yield(void) {
    extern void lift_pm4_resume(void) __attribute__((weak));
    if (lift_pm4_resume) lift_pm4_resume();
    if (!g_started) return;
    int cur = g_current_idx, next = -2;
    if (!has_runnable_other(cur)) {
        thread_event("yield_no_runnable", cur, -1);
        return;
    }
    for (int k = 1; k <= THREAD_MAX + 1; k++) {
        int c = ((cur + 1 + k) % (THREAD_MAX + 1)) - 1;
        if (c == cur) continue;
        if (c == -1 ? g_main_state == TH_RUNNABLE : g_threads[c].state == TH_RUNNABLE) { next = c; break; }
    }
    if (next == -2) { thread_event("yield_no_runnable", cur, -1); return; }
    if (cur == -1) g_main_state = TH_RUNNABLE;
    else if (g_threads[cur].state == TH_RUNNING) g_threads[cur].state = TH_RUNNABLE;
    if (next == -1) g_main_state = TH_RUNNING; else g_threads[next].state = TH_RUNNING;
    g_current_idx = next;
    __atomic_add_fetch(&lift_thread_switches, 1, __ATOMIC_RELAXED);
    thread_event("yield", cur, next);
    lift_guest_context_activate(next < 0 ? &g_main_cpu : &g_threads[next].cpu);
#ifdef LIFT_CPU_BUDGET
    lift_cpu_budget_switch(cur, next);
#endif
    ctx_switch(slot_ctx(cur), slot_ctx(next));
}

/* The worker is fully published by me1_thread_create before this call.  Switch now, as bare
 * does, but never expose a partially initialized context to the worker. */
void me1_switch_to(int idx) {
    int cur = g_current_idx;
    if (!g_started || idx < 0 || idx >= THREAD_MAX) return;
    if (g_threads[idx].state != TH_RUNNABLE) return;
    if (cur == -1) g_main_state = TH_RUNNABLE;
    else if (g_threads[cur].state == TH_RUNNING) g_threads[cur].state = TH_RUNNABLE;
    g_threads[idx].state = TH_RUNNING;
    g_current_idx = idx;
    thread_event("switch_to", cur, idx);
    __atomic_add_fetch(&lift_thread_switches, 1, __ATOMIC_RELAXED);
    lift_guest_context_activate(&g_threads[idx].cpu);
#ifdef LIFT_CPU_BUDGET
    lift_cpu_budget_switch(cur, idx);
#endif
    ctx_switch(slot_ctx(cur), &g_threads[idx].ctx);
}

int me1_thread_create(uint64_t fn, uint64_t arg) {
    if (!g_started) return -1;
    for (int i = 0; i < THREAD_MAX; i++) {
        Thread *t = &g_threads[i];
        if (t->state != TH_FREE) continue;
        uint64_t gsp = GUEST_STACK_BASE + (uint64_t)i * GUEST_STACK_SIZE + GUEST_STACK_SIZE - 0x200;
        uint64_t tls = g_tls_base + (uint64_t)(i + 1) * TLS_BLOCK;
        if (gsp + 0x1000 > LIFT_GUEST_SIZE || tls + 0x400 > LIFT_GUEST_SIZE) return -1;
        memset(guest + tls, 0, TLS_BLOCK);
        *(uint64_t *)(void *)(guest + tls) = tls;             /* FS:[0] TCB self pointer */
        *(uint64_t *)(void *)(guest + tls + 0x70) = tls;
        memset(&t->ctx, 0, sizeof t->ctx);
        lift_guest_context_reset(&t->cpu);
#ifdef LIFT_STACK_PROBE
        memset(t->host_stack, 0xA5, sizeof t->host_stack);
#endif
        t->guest_fn = fn; t->guest_arg = arg; t->guest_sp = gsp; t->tls_off = tls; t->result = 0; t->detached = 0;
        t->run_count = 0;
        t->ctx.gpr[11] = (uint64_t)(uintptr_t)thread_start;
        t->ctx.sp = (uint64_t)(uintptr_t)(t->host_stack + HOST_STACK_SIZE - 16);
        t->ctx.gpr[8] = tls;
        t->ctx.gpr[9] = (uint64_t)(uintptr_t)guest;
#ifdef LIFT_HLE_OBSERVER
        lift_hle_observer_reset(i);
#endif
#ifdef LIFT_CPU_BUDGET
        lift_cpu_budget_reset(i);
#endif
        t->state = TH_RUNNABLE;
        LIFT_DIAG_PRINTF("LIFT_THREAD created slot=%d fn=0x%llx\n", i, (unsigned long long)fn);
        thread_event("created", i, (int)(fn & 0x7fffffff));
        return i;
    }
    fprintf(stderr, "LIFT_THREAD create_failed no free slot\n");
    return -1;
}

int me1_thread_join(int idx) {
    if (idx < 0 || idx >= THREAD_MAX) return -1;
    Thread *t = &g_threads[idx];
    for (int guard = 0; t->state != TH_DONE && guard < 100000; guard++) me1_yield();
    int rc = (int)t->result;
    t->state = TH_FREE;
    return rc;
}
int me1_thread_detach(int idx) {
    if (idx < 0 || idx >= THREAD_MAX) return -1;
    if (g_threads[idx].state == TH_DONE) g_threads[idx].state = TH_FREE; else g_threads[idx].detached = 1;
    return 0;
}
int me1_current_slot(void) { return g_current_idx; }
uint64_t me1_threads_current_guest_fn(void) {
    return g_current_idx < 0 ? UINT64_C(0x80) : g_threads[g_current_idx].guest_fn;
}
int me1_thread_count(void) { int n = 0; for (int i = 0; i < THREAD_MAX; i++) n += g_threads[i].state != TH_FREE; return n; }

/* Host and NRO cooperative equivalent of the bare timer preemption around
 * tight time-poll loops.  Yield periodically even when CNTVCT advances, and
 * immediately after a few unchanged reads. */
void me1_time_yield(uint64_t value) {
    if (!has_runnable_other(g_current_idx)) return;
    if (value == g_last_time_value) g_time_same++; else g_time_same = 0;
    g_last_time_value = value;
    g_time_calls++;
    if ((g_time_calls & 63u) == 0 || g_time_same >= 4u) {
        if (g_time_yields < 16u)
            LIFT_DIAG_PRINTF("HOST_TIME_YIELD n=%u slot=%d value=0x%llx same=%u\n", ++g_time_yields,
                   me1_current_slot(), (unsigned long long)value, g_time_same);
        me1_yield();
    }
}

/* TLS keys */
#define KEY_MAX 64
static uint64_t g_tls_values[THREAD_MAX + 1][KEY_MAX];
static int g_key_next = 1;
int me1_key_create(void) { return g_key_next >= KEY_MAX ? -1 : g_key_next++; }
void me1_key_set(int key, uint64_t v) { if (key > 0 && key < KEY_MAX) g_tls_values[g_current_idx < 0 ? THREAD_MAX : g_current_idx][key] = v; }
uint64_t me1_key_get(int key) { return (key > 0 && key < KEY_MAX) ? g_tls_values[g_current_idx < 0 ? THREAD_MAX : g_current_idx][key] : 0; }

/* Semaphores: consume a token or yield and retry; never blocks forever. */
#define SEMA_MAX 512
static struct { int count, used; } g_semas[SEMA_MAX];
int me1_sema_create(int initial) {
    for (int i = 1; i < SEMA_MAX; i++) if (!g_semas[i].used) {
        g_semas[i].used = 1; g_semas[i].count = initial;
        thread_event("sema_create", me1_current_slot(), i);
        return i;
    }
    { static unsigned fails; if (fails++ < 5) fprintf(stderr, "LIFT_SEMA create_failed table full (SEMA_MAX=%d)\n", SEMA_MAX); }
    return -1;
}
int me1_sema_signal(int id) { if (id <= 0 || id >= SEMA_MAX || !g_semas[id].used) return -1; g_semas[id].count++; thread_event("sema_signal", me1_current_slot(), id); return 0; }
int me1_sema_wait(int id, int tries) {
    if (id <= 0 || id >= SEMA_MAX || !g_semas[id].used) return -1;
    /* The guest HLE contract uses this PS4 error for an unsatisfied finite wait.  A
     * successful return here makes callers continue as if a producer signalled and can
     * leave all workers parked on the same empty semaphore. */
    const int timeout = (int)0x8002003c;
    for (int k = 0; k < tries; k++) {
        if (g_semas[id].count > 0) { g_semas[id].count--; thread_event("sema_wait_ok", me1_current_slot(), id); return 0; }
        thread_event("sema_wait_yield", me1_current_slot(), id);
        me1_yield();
    }
    thread_event("sema_wait_timeout", me1_current_slot(), id);
    return timeout;
}

/* Generic read-loop backedges share the indirect-dispatch quota and HLE guard. */
void lift_spin_yield_c(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    (void)g; (void)rsp; (void)site; (void)rdi;
#ifdef LIFT_SPIN_BENCH_COUNTERS
    if (lift_quota_left > 1u) lift_spin_fast_hits++;
    else lift_spin_slow_calls++;
#endif
    lift_quota_tick();
}

/* scePthreadExit/pthread_exit never return in the guest; the bare stub returned 0 and the guest ran off the end of the
 * thread function into garbage (HOST_INDIRECT_UNMAPPED ... last_shim=scePthreadExit).  Finish the fiber like thread_start
 * does when the entry function returns.  Main (slot -1) cannot exit this way: ignore. */
void me1_thread_exit(uint64_t result) {
    if (g_current_idx < 0 || !g_started) return;
    Thread *t = &g_threads[g_current_idx];
    t->result = result;
#ifdef LIFT_HLE_OBSERVER
    lift_hle_observer_retire(g_current_idx);
#endif
#ifdef LIFT_CPU_BUDGET
    lift_cpu_budget_reset(g_current_idx);
#endif
    t->state = t->detached ? TH_FREE : TH_DONE;
    LIFT_DIAG_PRINTF("LIFT_THREAD exit slot=%d result=0x%llx\n", g_current_idx, (unsigned long long)result);
    for (;;) me1_yield();
}

/* sceKernelDeleteSema was an unhandled stub: handles were never recycled, the table filled up, sceKernelCreateSema failed and
 * the guest spun on sceKernelWaitSema(-1) without ever yielding (long2: slot 29, all other fibers RUNNABLE but starved). */
int me1_sema_delete(int id) {
    if (id <= 0 || id >= SEMA_MAX || !g_semas[id].used) return -1;
    g_semas[id].used = 0; g_semas[id].count = 0;
    return 0;
}
