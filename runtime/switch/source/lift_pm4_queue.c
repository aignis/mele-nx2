/* Cooperative PM4 queue for the platform walker.  Queue ordering and the IB frame stack
 * follow out/lift/runtime/modules/libSceGnmDriver/ps4_gnm_metal.mm (GfxSubmit / GfxStream).
 * The guest thread never blocks on a host primitive. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "lift_pm4_queue.h"
#include "lift_sync.h"
static LiftMutex g_pm4_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_PM4);
extern void lift_render_note_pm4(uint64_t addr, uint32_t dwords) __attribute__((weak));   /* lift_render_job.c */
#ifdef LIFT_PM4_TEST
extern uint8_t *guest;
#define PM4_GUEST_SIZE (64u * 1024u * 1024u)
extern uint64_t lift_pm4_test_now_ns(void);
#else
#include "lift_guest_arena.h"
#define PM4_GUEST_SIZE LIFT_GUEST_SIZE
#endif
extern void me1_yield(void);
extern int me1_has_runnable_other(void);
extern int lift_videoout_label_pending(uint64_t address);
extern void lift_pm4_execute_packet(uint64_t address, uint64_t dwords);
#define FRAME_MAX 5u
#define PM4_WAIT 0x3cu
#define PM4_IB 0x3fu
#define NS_MS 1000000ull

typedef struct { uint64_t addr; uint32_t count, pc; } Frame;
typedef struct Job { Frame frames[FRAME_MAX]; unsigned depth; uint64_t started; int waiting; struct Job *next; } Job;
static Job *head, *tail;
static int pumping;
static uint64_t now_ns(void) {
#ifdef LIFT_PM4_TEST
    return lift_pm4_test_now_ns();
#else
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
#endif
}
static int valid(uint64_t p, uint64_t n) { return p && p < PM4_GUEST_SIZE && n <= PM4_GUEST_SIZE - p; }
static uint32_t word(uint64_t p) { uint32_t v; memcpy(&v, guest + p, 4); return v; }
static int condition(unsigned fn, uint32_t v, uint32_t ref) {
    switch (fn) { case 1:return v<ref; case 2:return v<=ref; case 3:return v==ref;
    case 4:return v!=ref; case 5:return v>=ref; case 6:return v>ref; default:return 1; }
}
static int wait_ready(uint64_t packet, uint32_t n, uint64_t *poll) {
    if (n < 5) return 1;
    uint32_t control = word(packet + 4), low = word(packet + 8), high = word(packet + 12);
    if (!(control & 0x10)) return 1; /* register waits are not modelled */
    uint64_t addr = ((uint64_t)(high & 0xffffu) << 32) | (low & ~3u);
    *poll = addr;
    if (!valid(addr, 4)) { fprintf(stderr, "[pm4] invalid WAIT_REG_MEM address=0x%llx\n", (unsigned long long)addr); return 1; }
    uint32_t value = __atomic_load_n((uint32_t *)(void *)(guest + addr), __ATOMIC_ACQUIRE);
    /* POLL_ADDRESS_LO[1:0] selects byte swap (AMD PM4 WAIT_REG_MEM). */
    switch (low & 3u) {
    case 1: value = ((value & 0x00ff00ffu) << 8) | ((value & 0xff00ff00u) >> 8); break;
    case 2: value = __builtin_bswap32(value); break;
    case 3: value = (value << 16) | (value >> 16); break;
    default: break;
    }
    return condition(control & 7u, value & word(packet + 20), word(packet + 16));
}
/* Called by Submit, a released flip label, and the cooperative scheduler. */
void lift_pm4_resume(void) {
    lift_mutex_lock(&g_pm4_lock);
    if (pumping) { lift_mutex_unlock(&g_pm4_lock); return; }
    pumping = 1;
    while (head) {
        Job *job = head;
        if (!job->depth) { head = job->next; if (!head) tail = NULL; free(job); continue; }
        Frame *f = &job->frames[job->depth - 1];
        if (f->pc >= f->count) { job->depth--; continue; }
        uint64_t p = f->addr + 4ull * f->pc;
        if (!valid(p, 4)) { job->depth = 0; continue; }
        uint32_t header = word(p), type = header >> 30;
        if (type == 2) { f->pc++; continue; }
        if (type != 3) {
            job->depth=0;
            lift_mutex_unlock(&g_pm4_lock); lift_sync_assert_unlocked();
            lift_pm4_execute_packet(p,1);
            lift_mutex_lock(&g_pm4_lock); continue;
        }
        uint32_t n = ((header >> 16) & 0x3fff) + 1, op = (header >> 8) & 0xff;
        if (n + 1 > f->count - f->pc || !valid(p, 4ull * (n + 1))) { job->depth = 0; continue; }
        if (op == PM4_WAIT) {
            uint64_t addr = 0;
            if (!wait_ready(p, n, &addr)) {
                uint64_t now = now_ns();
                int flip = lift_videoout_label_pending(addr);
                if (!job->waiting) { job->started = now; job->waiting = 1; }
                uint64_t limit = (flip ? 2000ull : 50ull) * NS_MS;
                if (now - job->started < limit) {
                    if (flip && (lift_wait_concurrent() || me1_has_runnable_other())) break;
                    lift_mutex_unlock(&g_pm4_lock); lift_sync_assert_unlocked();
                    me1_yield();
                    lift_mutex_lock(&g_pm4_lock);
                    continue;
                }
                fprintf(stderr, "[pm4] WAIT_REG_MEM timeout addr=0x%llx pc=0x%llx\n", (unsigned long long)addr, (unsigned long long)p);
            }
            job->waiting = 0;
            f->pc += n + 1;
        } else if (op == PM4_IB && n >= 3) {
            uint64_t child = word(p + 4) | ((uint64_t)(word(p + 8) & 0xffffu) << 32);
            uint32_t words = word(p + 12) & 0xfffffu;
            f->pc += n + 1;
            if (job->depth < FRAME_MAX && valid(child, 4ull * words))
                job->frames[job->depth++] = (Frame){child, words, 0};
        } else {
            f->pc += n + 1;
            lift_mutex_unlock(&g_pm4_lock); lift_sync_assert_unlocked();
            lift_pm4_execute_packet(p,n+1);
            lift_mutex_lock(&g_pm4_lock);
        }
    }
    pumping = 0;
    lift_mutex_unlock(&g_pm4_lock);
}
int lift_pm4_batch_prepare(LiftPm4Batch *batch, uint64_t addr, uint32_t dwords) {
    if (!valid(addr, 4ull * dwords)) return -1;
    Job *j = calloc(1, sizeof *j);
    if (!j) { fprintf(stderr, "[pm4] cannot allocate queued submit\n"); return -1; }
    j->depth = 1; j->frames[0] = (Frame){addr, dwords, 0};
    if (batch->tail) ((Job *)batch->tail)->next = j; else batch->head = j;
    batch->tail = j;
    return 0;
}
void lift_pm4_batch_discard(LiftPm4Batch *batch) {
    Job *j = batch->head;
    while (j) { Job *next = j->next; free(j); j = next; }
    batch->head = batch->tail = NULL;
}
void lift_pm4_batch_commit_next(LiftPm4Batch *batch) {
    Job *j = batch->head;
    if (!j) return;
    batch->head = j->next;
    if (!batch->head) batch->tail = NULL;
    j->next = NULL;
    if (lift_render_note_pm4) lift_render_note_pm4(j->frames[0].addr, j->frames[0].count);   /* render job ring */
    lift_pm4_resume();
    lift_mutex_lock(&g_pm4_lock);
    if (tail) tail->next = j; else head = j;
    tail = j;
    lift_mutex_unlock(&g_pm4_lock);
    lift_pm4_resume();
}
int lift_pm4_enqueue(uint64_t addr, uint32_t dwords) {
    LiftPm4Batch batch = {0};
    if (lift_pm4_batch_prepare(&batch, addr, dwords)) return -1;
    lift_pm4_batch_commit_next(&batch);
    return 0;
}
