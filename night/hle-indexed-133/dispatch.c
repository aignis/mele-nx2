#if !defined(LIFT_HLE_INDEX133) || !LIFT_HLE_INDEX133
#include "lift_terminal_runtime.h"
#include "lift_videocore_invalidate.h"
#ifdef LIFT_VIDEOCORE
#include "lift_videocore_bridge.h"
#endif
#include "lift_diag.h"
#include "hle_call.h"
#ifdef ME1_AUDIO
#include "lift_audio_diag.h"
#include "lift_audio_timing.h"
#endif
#include "lift_wait_graph.h"
#include "lift_hle_observer_impl.h"
/* Dispatch layer for the lifted corpus, shared by the NRO and the host bench.
 * Replaces what runtime/bare/pd3_entry.c does around trampoline.S (not edited):
 *   host_shim_hit  : name resolution + hle_dispatch + visible HOST_HLE_CALL trace
 *   me1_dispatch_external_c : indirect call to an address with no lifted code (visible)
 *   lift_patch_imports      : GOT slots -> PLT identity / shim, object cells, stack guard
 *   Incomplete CPU helpers terminate through lift_cpu_fault.c (independent of DIAG).
 * recomp_lookup_guest (binary search over the sorted corpus table) comes from the
 * generated dispatch_gen.c. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <stdlib.h>
#include "lift_guest_arena.h"
#include "import_map.h"
#ifdef LIFT_SHEPARD_TRACE
#include "lift_hle_io.h"
#endif

typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } import_slot;
extern const import_slot import_slots[];
extern const unsigned import_slots_len;
typedef struct { const char *name; void *fn; } shim_entry;
extern const shim_entry shim_table[];
extern const unsigned shim_table_len;
typedef struct { uint64_t vaddr; const char *name; } obj_slot;
extern const obj_slot me1_object_slots[];
extern const unsigned me1_object_slot_count;
extern const char *me1_name_for(uint64_t site);
extern uint64_t me1_identity_for(uint64_t slot_vaddr);
extern uint64_t hle_dispatch(const char *name, const uint64_t *a);
extern int me1_current_slot(void);

extern void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b);
extern void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret);
#define LIFT_DATA_CELLS_OFF 0x03000000u
#ifndef LIFT_TRACE_MAX
#define LIFT_TRACE_MAX 48u
#endif

unsigned lift_hle_calls;           /* crossings through hle_dispatch */
const char *lift_last_shim;        /* last shim name (diagnostics) */
uint64_t lift_last_site;
unsigned lift_fast_trace_left = LIFT_TRACE_MAX;
static unsigned g_sync_trace_count;
static unsigned g_wait_trace_count;

#ifdef ME1_HLE_HISTORY
#define HOST_HLE_HISTORY_CAP 128u
typedef struct {
    volatile uint64_t seq;
    uint64_t site, a0, a1, a2, ret;
    int slot;
    const char *name;
} HostHleHistory;
static HostHleHistory g_host_hle_history[HOST_HLE_HISTORY_CAP];
static volatile uint64_t g_host_hle_history_seq;

static void host_hle_history_record(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    uint64_t seq = __atomic_add_fetch(&g_host_hle_history_seq, 1, __ATOMIC_RELAXED);
    HostHleHistory *r = &g_host_hle_history[(seq - 1u) % HOST_HLE_HISTORY_CAP];
    __atomic_store_n(&r->seq, 0, __ATOMIC_RELAXED);
    r->site = site; r->a0 = a[5]; r->a1 = a[4]; r->a2 = a[3];
    r->ret = ret; r->slot = me1_current_slot(); r->name = name;
    __atomic_store_n(&r->seq, seq, __ATOMIC_RELEASE);
}

void lift_host_hle_history_dump(void) {
    uint64_t end = __atomic_load_n(&g_host_hle_history_seq, __ATOMIC_ACQUIRE);
    uint64_t start = end > HOST_HLE_HISTORY_CAP ? end - HOST_HLE_HISTORY_CAP + 1u : 1u;
    for (uint64_t seq = start; seq <= end; ++seq) {
        HostHleHistory *r = &g_host_hle_history[(seq - 1u) % HOST_HLE_HISTORY_CAP];
        if (__atomic_load_n(&r->seq, __ATOMIC_ACQUIRE) != seq) continue;
        uint64_t site = r->site, a0 = r->a0, a1 = r->a1, a2 = r->a2, ret = r->ret;
        int slot = r->slot;
        const char *name = r->name;
        if (__atomic_load_n(&r->seq, __ATOMIC_ACQUIRE) == seq)
            printf("HOST_HLE_HISTORY seq=%llu slot=%d name=%s site=0x%llx a0=0x%llx a1=0x%llx a2=0x%llx ret=0x%llx\n",
                   (unsigned long long)seq, slot, name ? name : "?", (unsigned long long)site,
                   (unsigned long long)a0, (unsigned long long)a1, (unsigned long long)a2,
                   (unsigned long long)ret);
    }
    fflush(stdout);
}
#endif

static const char *last_shim_load(void) {
    return __atomic_load_n(&lift_last_shim, __ATOMIC_RELAXED);
}

extern void lift_quota_tick(void);
#ifdef LIFT_SHEPARD_TRACE
/* Only the guest scheduler thread writes this state. Sample the polling fiber's
 * indirect targets after each press and release; other fibers can run between them. */
extern uint64_t lift_render_flips(void) __attribute__((weak));
enum { SHEPARD_PATH_LIMIT = 64 };
static unsigned shepard_poll, shepard_edge, shepard_left;
static int shepard_slot;
static uint32_t shepard_buttons;
static uint64_t shepard_path[8];

static uint64_t shepard_flip(void) {
    return lift_render_flips ? lift_render_flips() : 0;
}

static void shepard_path_note(uint64_t block) {
    unsigned index = (SHEPARD_PATH_LIMIT - shepard_left--) % 8;
    shepard_path[index] = block;
    if (index == 7) {
        LIFT_DIAG_PRINTF("SHEPARD_PATH edge=%u first=%u rip=%llx,%llx,%llx,%llx,%llx,%llx,%llx,%llx\n",
               shepard_edge, SHEPARD_PATH_LIMIT - shepard_left - 8,
               (unsigned long long)shepard_path[0], (unsigned long long)shepard_path[1],
               (unsigned long long)shepard_path[2], (unsigned long long)shepard_path[3],
               (unsigned long long)shepard_path[4], (unsigned long long)shepard_path[5],
               (unsigned long long)shepard_path[6], (unsigned long long)shepard_path[7]);
    }
}

static uint64_t shepard_guest_return(uint64_t sp) {
    uint64_t rip = 0;
    if (sp && sp <= LIFT_GUEST_SIZE - sizeof rip) memcpy(&rip, guest + sp, sizeof rip);
    return rip;
}

static void shepard_pad_note(const char *name, const uint64_t *a, uint64_t ret) {
    static unsigned errors;
    uint64_t dst = a[4];
    unsigned poll = ++shepard_poll;
    if (ret != (strcmp(name, "scePadRead") == 0 ? 1u : 0u) ||
        !dst || dst > LIFT_GUEST_SIZE - 88) {
        if (++errors <= 16)
            fprintf(stderr, "SHEPARD_READ_ERROR poll=%u api=%s ret=0x%llx caller=0x%llx\n",
                   poll, name, (unsigned long long)ret, (unsigned long long)shepard_guest_return(a[7]));
        return;
    }
    uint32_t buttons;
    memcpy(&buttons, guest + dst, sizeof buttons);
    if (shepard_edge && buttons == shepard_buttons) return;
    /* The shared OrbisPadData HLE writes connected@76 and timestamp@80. */
    uint64_t usec;
    memcpy(&usec, guest + dst + 80, sizeof usec);
    shepard_slot = me1_current_slot();
    LIFT_DIAG_PRINTF("SHEPARD_READ edge=%u poll=%u us=%llu flip=%llu slot=%d api=%s caller=0x%llx from=0x%x to=0x%x connected=%u\n",
           ++shepard_edge, poll, (unsigned long long)usec, (unsigned long long)shepard_flip(),
           shepard_slot, name, (unsigned long long)shepard_guest_return(a[7]), shepard_buttons,
           buttons, (unsigned)guest[dst + 76]);
    shepard_left = ((buttons ^ shepard_buttons) & (ME1_PAD_CROSS | ME1_PAD_CIRCLE)) ? SHEPARD_PATH_LIMIT : 0;
    shepard_buttons = buttons;
}
#endif
/* Returns its argument: the host bench's unpatched dispatch_guest.S feeds x0 straight to recomp_lookup_guest after this call
 * (the NRO copy reloads x0 itself), and lift_quota_tick may yield and clobber it. */
#ifdef LIFT_SHEPARD_TRACE
uint64_t me1_diag_block(uint64_t block) {
    if (shepard_left && me1_current_slot() == shepard_slot) shepard_path_note(block);
    lift_quota_tick();
    return block;
}
#else
uint64_t me1_diag_block(uint64_t block) { lift_quota_tick(); return block; }
#endif
void recomp_note_target(uint64_t rip, unsigned long calls) { (void)rip; (void)calls; }

/* Bench controls (host main sets them): stop at the first placeholder / after N HLE crossings. */
int lift_stop_on_placeholder;
unsigned lift_hle_limit;
void lift_placeholder_hit(const char *what) {
    const char *last = last_shim_load();
    fprintf(stderr, "LIFT_PLACEHOLDER_HIT %s last_shim=%s\n", what, last ? last : "-");
    fflush(stdout);
    if (lift_stop_on_placeholder) { lift_terminal_values("placeholder_exit_requested",40,0,0,0); printf("HOST_STOP_AT_PLACEHOLDER %s\n", what); fflush(stdout); _exit(40); }
}

static const char *resolve_name(const void *shim, uint64_t site, const char **nid) {
    const char *name = NULL;
    for (unsigned i = 0; i < import_slots_len; i++)
        if ((const void *)import_slots[i].fn == shim) { name = import_slots[i].name; break; }
    for (unsigned i = 0; !name && i < shim_table_len; i++)
        if (shim_table[i].fn == shim) name = shim_table[i].name;
    const Me1Import *imp = me1_import_by_entry(site);
    if (imp) { *nid = imp->nid; if (imp->resolved_name) name = imp->resolved_name; }
    const char *t = me1_name_for(site);
    if (t) name = t;
    return name;
}

extern void lift_hle_enter(void);
extern void lift_hle_leave(void);
static void host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call);
/* Called from trampoline.S (_recomp_call_shim): x0 = shim, x1 = guest site.  The depth counter tells the dispatch
 * quota (lift_threads.c) that this fiber is inside an HLE and must not be preempted by it. */
void host_shim_hit(const void *shim, uint64_t site, LiftHleCall *call) {
#ifdef LIFT_WG_ENABLED
    LiftWgFrame wg_bridge;uint64_t wg_ret=0,sp=call->args[7];if(sp<LIFT_GUEST_SIZE-8)memcpy(&wg_ret,guest+sp,8);lift_wg_enter("bridge",call->args,wg_ret,&wg_bridge);
#endif
#ifdef LIFT_HLE_OBSERVER
    LiftHleFrame observed;
    lift_hle_observer_enter(me1_current_slot(), (uint64_t)(uintptr_t)shim, site, &observed);
#endif
    lift_hle_enter();
    host_shim_hit_inner(shim, site, call);
    lift_hle_leave();
#ifdef LIFT_WG_ENABLED
    lift_wg_leave(&wg_bridge);
#endif
#ifdef LIFT_HLE_OBSERVER
    /* Captured slot + stack-local previous frame survive yields and callbacks. */
    lift_hle_observer_leave(&observed);
#endif
}
static void host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call) {
    const uint64_t *A = call->args;
    const char *nid = "?";
    static _Thread_local uint64_t nc_site[4096];
    static _Thread_local const void *nc_shim[4096];
    static _Thread_local const char *nc_name[4096], *nc_nid[4096];
    /* perf1: everything that depends only on the name is decided once per call site (cache miss) instead of
     * strcmp/strstr chains on every HLE crossing. */
    enum { F_STK = 1, F_PEXIT = 2, F_SEMADEL = 4, F_USLEEP = 8, F_WAIT = 16, F_SYNC = 32,
           F_MEMCPY = 64, F_MEMSET = 128, F_MEMMOVE = 256, F_PAD_READ = 512, F_IME = 1024, F_AUDIO_EVENT = 2048 };
    static _Thread_local unsigned short nc_flags[4096];
#ifdef ME1_AUDIO
    static _Thread_local unsigned short nc_audio[4096];
    static _Thread_local unsigned char nc_audio_timing[4096];
#endif
    unsigned h = (unsigned)((site >> 4) ^ (site >> 16)) & 4095u;
    const char *name;
    unsigned fl;
    if (nc_site[h] == site && nc_shim[h] == shim) { name = nc_name[h]; nid = nc_nid[h]; fl = nc_flags[h]; }
    else {
        name = resolve_name(shim, site, &nid);
#ifdef ME1_AUDIO
        nc_audio[h] = (unsigned short)lift_audio_import_index(name);
        nc_audio_timing[h] = (unsigned char)lift_audio_timing_op(name);
#endif
        fl = 0;
#ifdef ME1_AUDIO
        if(name && (!strcmp(name,"sceAudio3dInitialize") || !strcmp(name,"sceAudioOutInit") || !strcmp(name,"sceAudioOutClose") || !strcmp(name,"sceAudioOutSetVolume"))) fl |= F_AUDIO_EVENT;
#endif
        if (name) {
            if (!strcmp(name, "__stack_chk_fail")) fl |= F_STK;
            if (!strcmp(name, "scePthreadExit") || !strcmp(name, "pthread_exit")) fl |= F_PEXIT;
            if (!strcmp(name, "sceKernelDeleteSema")) fl |= F_SEMADEL;
            if (!strcmp(name, "sceKernelUsleep")) fl |= F_USLEEP;
            if (strstr(name, "Usleep") || strstr(name, "Sleep") || strstr(name, "str_eq")) fl |= F_WAIT;
            if (strstr(name, "Pthread") || strstr(name, "pthread") || strstr(name, "Sema") || strstr(name, "Futex") ||
                strstr(name, "futex") || strstr(name, "Cond") || strstr(name, "cond") || strstr(name, "Usleep") ||
                strstr(name, "Sleep")) fl |= F_SYNC;
            if (!strcmp(name, "memcpy")) fl |= F_MEMCPY;
            if (!strcmp(name, "memset")) fl |= F_MEMSET;
            if (!strcmp(name, "memmove")) fl |= F_MEMMOVE;
#ifdef LIFT_SHEPARD_TRACE
            if (!strcmp(name, "scePadReadState") || !strcmp(name, "scePadRead")) fl |= F_PAD_READ;
            if (!strncmp(name, "sceIme", 6)) fl |= F_IME;
#endif
        }
        nc_site[h] = site; nc_shim[h] = shim; nc_name[h] = name; nc_nid[h] = nid; nc_flags[h] = (unsigned short)fl;
    }
#ifdef ME1_AUDIO
    const unsigned audio_index = nc_audio[h];
    const unsigned audio_timing_op = nc_audio_timing[h];
#endif
#ifdef LIFT_HLE_OBSERVER
    lift_hle_observer_resolve(me1_current_slot(), !name ? LIFT_HLE_UNRESOLVED :
        (fl & F_MEMCPY) ? LIFT_HLE_MEMCPY : (fl & F_MEMMOVE) ? LIFT_HLE_MEMMOVE :
        (fl & F_MEMSET) ? LIFT_HLE_MEMSET : LIFT_HLE_GENERIC);
#endif
#ifdef LIFT_WG_ENABLED
    lift_wg_name(name);
#endif
    unsigned calls = __atomic_add_fetch(&lift_hle_calls, 1, __ATOMIC_RELAXED);
    lift_terminal_hle_enter(name,site,A,guest,LIFT_GUEST_SIZE);
    __atomic_store_n(&lift_last_shim, name, __ATOMIC_RELAXED);
    __atomic_store_n(&lift_last_site,site,__ATOMIC_RELAXED);
    lift_trace("HLE", name ? name : "(unresolved)", site, A[5]);   /* before the call: last line = culprit */
    if (fl & F_STK) {
        /* The corpus uses an imported global guard, not FS:0x28.  Capture
         * both sides of the comparison while x25/RBP and x26/RSP are still
         * the guest registers from the failing frame. */
        uint64_t rbp = A[6], rsp = A[7], fs = A[18], local = 0, guardp = 0, guard = 0, ret = 0;
        if (rbp >= 0x30 && rbp - 0x30 + 8 <= LIFT_GUEST_SIZE) local = *(uint64_t *)(void *)(guest + rbp - 0x30);
        if (UINT64_C(0x259ab00) + 8 <= LIFT_GUEST_SIZE) guardp = *(uint64_t *)(void *)(guest + 0x259ab00);
        if (guardp + 8 <= LIFT_GUEST_SIZE) guard = *(uint64_t *)(void *)(guest + guardp);
        if (rsp + 8 <= LIFT_GUEST_SIZE) ret = *(uint64_t *)(void *)(guest + rsp);
        fprintf(stderr, "LIFT_STACK_CHK site=0x%llx rbp=0x%llx rsp=0x%llx x27=0x%llx local=0x%llx guardp=0x%llx guard=0x%llx ret=0x%llx slot=%d\n",
               (unsigned long long)site, (unsigned long long)rbp, (unsigned long long)rsp,
               (unsigned long long)fs, (unsigned long long)local, (unsigned long long)guardp,
               (unsigned long long)guard, (unsigned long long)ret, me1_current_slot());
        fflush(stdout);
#ifdef ME1_HLE_HISTORY
        /* This is a controlled guest termination, not necessarily a host signal.
         * Dump here as well as from host_fault(), while the 128 records still
         * describe the code immediately preceding the failed frame. */
        lift_host_hle_history_dump();
#endif
    }
    if (!name) {
        fprintf(stderr, "HOST_HLE_UNRESOLVED site=0x%llx shim=%p\n", (unsigned long long)site, shim);
        fflush(stdout);
        lift_placeholder_hit("HLE_UNRESOLVED");
        call->result.value = 0;
        return;
    }
    if (lift_hle_limit && calls > lift_hle_limit) {
#ifdef ME1_HLE_HISTORY
        lift_host_hle_history_dump();
#endif
        lift_terminal_values("hle_limit",calls,lift_hle_limit,site,0);
        printf("HOST_HLE_LIMIT calls=%u last_shim=%s\n", calls, name); fflush(stdout); _exit(41);
    }
    if (fl & F_PEXIT) {
        extern void me1_thread_exit(uint64_t);
        me1_thread_exit(A[5]);   /* returns only on the main thread */
    }
#ifdef LIFT_VIDEOCORE
    int vc_capture = lift_vc_bridge_capture_submit(name, A, guest, LIFT_GUEST_SIZE);
    if (vc_capture < 0) { fprintf(stderr, "LIFT_VC_CAPTURE_FAILED %s\n", name); call->result.value = (uint64_t)-1; return; }
#endif
#ifdef ME1_AUDIO
    LiftAudioTiming audio_timing;
    if(audio_timing_op)lift_audio_timing_dispatch_begin(&audio_timing,(unsigned)A[5],audio_timing_op,site);
#endif
    if (fl & (F_MEMCPY | F_MEMSET | F_MEMMOVE)) {
        /* same semantics as the bare shims (range check on both sides, then the native ARM64 routine) without
         * walking the name chains of heap/videoout/equeue/libm/libc first */
        uint64_t d = A[5], n = A[3];
        if (d >= LIFT_GUEST_SIZE || n > LIFT_GUEST_SIZE - d) call->result.value = 0;
        else if (fl & F_MEMSET) { memset(guest + d, (int)(uint8_t)A[4], (size_t)n); call->result.value = d; }
        else {
            uint64_t sr = A[4];
            if (sr >= LIFT_GUEST_SIZE || n > LIFT_GUEST_SIZE - sr) call->result.value = 0;
            else { memmove(guest + d, guest + sr, (size_t)n); call->result.value = d; }
        }
    } else
    {   /* libSceVideoOut + sceGnmInsertWaitFlipDone (lift_videoout.c) and the kernel equeues /
         * VideoOut events (lift_equeue.c), outside runtime/bare */
        extern int lift_videoout_dispatch(const char *, const uint64_t *, uint64_t *);
        extern int lift_equeue_dispatch(const char *, const uint64_t *, uint64_t *);
        extern int lift_heap_dispatch(const char *, const uint64_t *, uint64_t *) __attribute__((weak));
        uint64_t vo_ret;
        /* malloc family: lift_heap.c (split/coalescing allocator) in front of bare's bump+first-fit heap */
        extern int me1_sema_delete(int);
        if (fl & F_SEMADEL) call->result.value = me1_sema_delete((int)A[5]) ? 0x80020003u : 0;
        else if (lift_heap_dispatch && lift_heap_dispatch(name, A, &vo_ret)) call->result.value = vo_ret;
        else if (lift_videoout_dispatch(name, A, &vo_ret) || lift_equeue_dispatch(name, A, &vo_ret)) call->result.value = vo_ret;
        else call->result.value = hle_dispatch_frame(name, A, &call->result);
    }
#ifdef ME1_AUDIO
    if(audio_timing_op)lift_audio_timing_dispatch_end(&audio_timing);
    if (audio_index) lift_audio_import_record(audio_index,call->result.value);
    if(fl & F_AUDIO_EVENT) lift_audio_diag_lifecycle(name,site,A,call->result.value);
#endif
#ifdef LIFT_VIDEOCORE
    if (vc_capture && call->result.value) lift_vc_bridge_submit_failed();
    if ((fl & (F_MEMCPY | F_MEMMOVE | F_MEMSET)) && call->result.value == A[5] &&
        A[5] < LIFT_GUEST_SIZE && A[3] <= LIFT_GUEST_SIZE - A[5] &&
        ((fl & F_MEMSET) || (A[4] < LIFT_GUEST_SIZE && A[3] <= LIFT_GUEST_SIZE - A[4])))
        lift_vc_invalidate_checked(A[5], A[3]);
    lift_vc_note_hle_result(name, A, call->result.value);
#endif
#ifdef LIFT_SHEPARD_TRACE
    if ((fl & F_PAD_READ) && lift_diag_enabled()) shepard_pad_note(name, A, call->result.value);
    if (fl & F_IME)
        LIFT_DIAG_PRINTF("SHEPARD_IME edge=%u poll=%u flip=%llu slot=%d api=%s caller=0x%llx ret=0x%llx\n",
               shepard_edge, shepard_poll, (unsigned long long)shepard_flip(), me1_current_slot(), name,
               (unsigned long long)shepard_guest_return(A[7]), (unsigned long long)call->result.value);
#endif
    {   /* malloc-family diagnostics (lift_heap.c, weak: absent unless linked) */
        extern int lift_heap_stats_on __attribute__((weak));
        extern void lift_heap_observe(const char *, const uint64_t *, uint64_t) __attribute__((weak));
        if (&lift_heap_stats_on && lift_heap_observe && lift_heap_stats_on) lift_heap_observe(name, A, call->result.value);
    }
    {   /* polling sleeps: after yielding to the other fibers, really sleep 100 us (NRO only) */
        extern void lift_usleep_pause(void) __attribute__((weak));
        if (lift_usleep_pause && (fl & F_USLEEP) && A[5] <= 1000u) {
            extern void me1_yield(void);
            /* Return state belongs to this activation even across a yield. */
            me1_yield();            /* usleep(0) has a zero-tick deadline in bare and never yielded */
            lift_usleep_pause();
        }
    }
    lift_terminal_hle_leave(name,site,A,call->result.value,guest,LIFT_GUEST_SIZE);
    lift_trace_hle(name, site, A, call->result.value);
#ifdef ME1_HLE_HISTORY
    host_hle_history_record(name, site, A, call->result.value);
#endif
    if ((fl & F_WAIT) && lift_diag_enabled()) {
        unsigned n = __atomic_add_fetch(&g_wait_trace_count, 1, __ATOMIC_RELAXED);
        if (n <= 64u || (n & 4095u) == 0) {
            uint64_t sp = A[7], ret = 0;
            if (sp + 8u <= LIFT_GUEST_SIZE) ret = *(uint64_t *)(void *)(guest + sp);
            LIFT_DIAG_PRINTF("HOST_WAIT_TRACE n=%u name=%s site=0x%llx slot=%d guest_sp=0x%llx guest_ret=0x%llx arg0=0x%llx ret=0x%llx\n",
                   n, name, (unsigned long long)site, me1_current_slot(),
                   (unsigned long long)sp, (unsigned long long)ret,
                   (unsigned long long)A[5], (unsigned long long)call->result.value);
            fflush(stdout);
        }
    }
    if ((fl & F_SYNC) && lift_diag_enabled()) {
        unsigned n = __atomic_add_fetch(&g_sync_trace_count, 1, __ATOMIC_RELAXED);
        if (n <= 64u || (n & 4095u) == 0) {
            LIFT_DIAG_PRINTF("HOST_SYNC_HLE n=%u slot=%d name=%s ret=0x%llx\n", n, me1_current_slot(), name,
                   (unsigned long long)call->result.value);
            fflush(stdout);
        }
    }
    unsigned remaining = __atomic_load_n(&lift_fast_trace_left, __ATOMIC_RELAXED);
    while (remaining && !__atomic_compare_exchange_n(&lift_fast_trace_left, &remaining, remaining - 1,
                                                      0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) { }
    if (remaining && lift_diag_enabled()) {
        LIFT_DIAG_PRINTF("HOST_HLE_CALL %s nid=%s site=0x%llx rdi=0x%llx rsi=0x%llx rdx=0x%llx -> 0x%llx\n",
               name, nid, (unsigned long long)site, (unsigned long long)A[5], (unsigned long long)A[4],
               (unsigned long long)A[3], (unsigned long long)call->result.value);
        fflush(stdout);
    }
}

/* Indirect branch to a guest RIP that has no lifted function (trampoline.S). */
void me1_dispatch_external_c(uint64_t rip, uint64_t gsp, LiftHleCall *call) {
#ifdef ME1_HLE_HISTORY
    lift_host_hle_history_dump();
#endif
    unsigned origin_valid = gsp <= LIFT_GUEST_SIZE && LIFT_GUEST_SIZE - gsp >= 8;
    uint64_t from = 0; if (origin_valid) memcpy(&from, guest + gsp, 8);
    const char *last = last_shim_load();
    lift_terminal_indirect("indirect_unmapped",rip,from,gsp,origin_valid,!!lift_stop_on_placeholder,last);
    fprintf(stderr, "HOST_INDIRECT_UNMAPPED rip=0x%llx from=0x%llx last_shim=%s\n", (unsigned long long)rip,
           (unsigned long long)from, last ? last : "-");
    fflush(stdout);
    lift_placeholder_hit("INDIRECT_UNMAPPED");
    call->result.value = 0;
    lift_terminal_indirect("indirect_return_zero",rip,from,gsp,origin_valid,0,last);
}

typedef uint64_t (*FastHleFn)(uint8_t *, uint64_t, uint64_t, uint64_t);
extern uint64_t lift_fast_memcpy(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memmove(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memset(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_wcscmp(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_malloc(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern uint64_t lift_fast_heap_free(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern int lift_heap_stats_on __attribute__((weak));
extern uint64_t lift_fast_threadid(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_timecounter(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memcmp(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_strlen(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_wcslen(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_realloc(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern uint64_t lift_fast_heap_calloc(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
#define FAST_TABLE_SIZE 8192u
uintptr_t lift_fast_tbl[FAST_TABLE_SIZE];
uint64_t lift_fast_plt_base, lift_fast_tbl_count;
unsigned lift_fast_hle_enabled, lift_fast_hle_calls, lift_fast_diag_block;
int *lift_fast_heap_stats_ptr;
static void lift_fast_init(void) {
    memset(lift_fast_tbl,0,sizeof lift_fast_tbl);
#if defined(__SWITCH__)
    lift_fast_diag_block=lift_diag_enabled();
#else
    lift_fast_diag_block=0;
#endif
    lift_fast_tbl_count=0; lift_fast_plt_base=UINT64_MAX;
    for (size_t i=0;i<me1_import_map_count;i++)
        if (me1_import_map[i].guest_entry < lift_fast_plt_base)
            lift_fast_plt_base=me1_import_map[i].guest_entry;
    if (lift_fast_plt_base == UINT64_MAX || (lift_fast_plt_base & 15)) return;
    const char *tier2_env=getenv("ME1_FAST_TIER2");
    int tier2=tier2_env && tier2_env[0]=='1' && !tier2_env[1];
    for (size_t i=0;i<me1_import_map_count;i++) {
        const Me1Import *m=&me1_import_map[i];
        if (m->guest_entry < lift_fast_plt_base || ((m->guest_entry-lift_fast_plt_base)&15)) continue;
        uint64_t index=(m->guest_entry-lift_fast_plt_base)>>4;
        if(index>=FAST_TABLE_SIZE || !m->resolved_name) continue;
        FastHleFn f=0; uintptr_t heap=0;
        if (!strcmp(m->resolved_name,"memcpy")) f=lift_fast_memcpy;
        else if (!strcmp(m->resolved_name,"memmove")) f=lift_fast_memmove;
        else if (!strcmp(m->resolved_name,"memset")) f=lift_fast_memset;
        else if (!strcmp(m->resolved_name,"wcscmp")) f=lift_fast_wcscmp;
        else if (!strcmp(m->resolved_name,"malloc")) {f=lift_fast_heap_malloc; heap=1;}
        else if (!strcmp(m->resolved_name,"free")) {f=lift_fast_heap_free; heap=1;}
        else if (tier2 && (!strcmp(m->resolved_name,"scePthreadGetthreadid") || !strcmp(m->resolved_name,"pthread_getthreadid_np"))) {f=lift_fast_threadid; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"sceKernelGetProcessTimeCounter")) {f=lift_fast_timecounter; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"realloc")) {f=lift_fast_heap_realloc; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"calloc")) {f=lift_fast_heap_calloc; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"memcmp")) f=lift_fast_memcmp;
        else if (tier2 && !strcmp(m->resolved_name,"strlen")) {f=lift_fast_strlen; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"wcslen")) f=lift_fast_wcslen;
        if (f && !((uintptr_t)f & 3)) lift_fast_tbl[index]=(uintptr_t)f|heap;
        if (index+1>lift_fast_tbl_count) lift_fast_tbl_count=index+1;
    }
    const char *enabled=getenv("ME1_FAST_HLE");
#if defined(__SWITCH__) && defined(ME1_FAST_HLE) && ME1_FAST_HLE
    if (!enabled) enabled="1";
#endif
    lift_fast_hle_enabled=enabled && *enabled=='1' && !enabled[1];
#if defined(ME1_HLE_HISTORY) || (defined(__SWITCH__) && (!defined(LIFT_NOLOG) || !defined(LIFT_TRACE_RING) || LIFT_TRACE_RING))
    /* The Switch return trace writes the ring even while the diagnostic UI is off. */
    lift_fast_hle_enabled=0;
#endif
    lift_fast_heap_stats_ptr = &lift_heap_stats_on;
    if (lift_fast_heap_stats_ptr && *lift_fast_heap_stats_ptr) lift_fast_hle_enabled=0;
#if defined(__SWITCH__)
    lift_fast_diag_block=lift_diag_enabled();
#else
    lift_fast_diag_block=0;
#endif
}

/* GOT/slot patching, same policy as pd3_entry.c patch_imports(). */
int lift_patch_imports(void) {
    lift_fast_init();
    for (unsigned i = 0; i < import_slots_len; i++) {
        if (import_slots[i].type != 7) continue;
        uint64_t v = import_slots[i].vaddr;
        if (v + 8 > LIFT_GUEST_SIZE) continue;
        uint64_t ident = me1_identity_for(v);
        *(uint64_t *)(void *)(guest + v) = ident ? ident : (uint64_t)(uintptr_t)import_slots[i].fn;
    }
    int rc = me1_apply_function_imports(guest, LIFT_GUEST_SIZE);
    for (unsigned i = 0; i < me1_object_slot_count; i++) {
        uint64_t cell = LIFT_DATA_CELLS_OFF + (uint64_t)i * 64u;
        memset(guest + cell, 0, 64);
        *(uint64_t *)(void *)(guest + me1_object_slots[i].vaddr) = cell;
        if (strcmp(me1_object_slots[i].name, "__stack_chk_guard") == 0)
            *(uint64_t *)(void *)(guest + cell) = 0x5A5A5A5Aull;
    }
    return rc;
}

const char *lift_terminal_resolve_fast(uint64_t site) {const char *name=me1_name_for(site);if(name)return name;const Me1Import *imp=me1_import_by_entry(site);return imp?imp->resolved_name:NULL;}

#else
#include "lift_terminal_runtime.h"
#include "lift_videocore_invalidate.h"
#ifdef LIFT_VIDEOCORE
#include "lift_videocore_bridge.h"
#endif
#include "lift_diag.h"
#include "hle_call.h"
#ifdef ME1_AUDIO
#include "lift_audio_diag.h"
#include "lift_audio_timing.h"
#endif
#include "lift_wait_graph.h"
#include "lift_hle_observer_impl.h"
/* Dispatch layer for the lifted corpus, shared by the NRO and the host bench.
 * Replaces what runtime/bare/pd3_entry.c does around trampoline.S (not edited):
 *   host_shim_hit  : name resolution + hle_dispatch + visible HOST_HLE_CALL trace
 *   me1_dispatch_external_c : indirect call to an address with no lifted code (visible)
 *   lift_patch_imports      : GOT slots -> PLT identity / shim, object cells, stack guard
 *   Incomplete CPU helpers terminate through lift_cpu_fault.c (independent of DIAG).
 * recomp_lookup_guest (binary search over the sorted corpus table) comes from the
 * generated dispatch_gen.c. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <stdlib.h>
#include "lift_guest_arena.h"
#include "import_map.h"
#ifdef LIFT_SHEPARD_TRACE
#include "lift_hle_io.h"
#endif

typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } import_slot;
extern const import_slot import_slots[];
extern const unsigned import_slots_len;
typedef struct { const char *name; void *fn; } shim_entry;
extern const shim_entry shim_table[];
extern const unsigned shim_table_len;
typedef struct { uint64_t vaddr; const char *name; } obj_slot;
extern const obj_slot me1_object_slots[];
extern const unsigned me1_object_slot_count;
extern const char *me1_name_for(uint64_t site);
extern uint64_t me1_identity_for(uint64_t slot_vaddr);
extern uint64_t hle_dispatch(const char *name, const uint64_t *a);
extern int me1_current_slot(void);

extern void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b);
extern void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret);
#define LIFT_DATA_CELLS_OFF 0x03000000u
#ifndef LIFT_TRACE_MAX
#define LIFT_TRACE_MAX 48u
#endif

unsigned lift_hle_calls;           /* crossings through hle_dispatch */
const char *lift_last_shim;        /* last shim name (diagnostics) */
uint64_t lift_last_site;
unsigned lift_fast_trace_left = LIFT_TRACE_MAX;
static unsigned g_sync_trace_count;
static unsigned g_wait_trace_count;

#ifdef ME1_HLE_HISTORY
#define HOST_HLE_HISTORY_CAP 128u
typedef struct {
    volatile uint64_t seq;
    uint64_t site, a0, a1, a2, ret;
    int slot;
    const char *name;
} HostHleHistory;
static HostHleHistory g_host_hle_history[HOST_HLE_HISTORY_CAP];
static volatile uint64_t g_host_hle_history_seq;

static void host_hle_history_record(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    uint64_t seq = __atomic_add_fetch(&g_host_hle_history_seq, 1, __ATOMIC_RELAXED);
    HostHleHistory *r = &g_host_hle_history[(seq - 1u) % HOST_HLE_HISTORY_CAP];
    __atomic_store_n(&r->seq, 0, __ATOMIC_RELAXED);
    r->site = site; r->a0 = a[5]; r->a1 = a[4]; r->a2 = a[3];
    r->ret = ret; r->slot = me1_current_slot(); r->name = name;
    __atomic_store_n(&r->seq, seq, __ATOMIC_RELEASE);
}

void lift_host_hle_history_dump(void) {
    uint64_t end = __atomic_load_n(&g_host_hle_history_seq, __ATOMIC_ACQUIRE);
    uint64_t start = end > HOST_HLE_HISTORY_CAP ? end - HOST_HLE_HISTORY_CAP + 1u : 1u;
    for (uint64_t seq = start; seq <= end; ++seq) {
        HostHleHistory *r = &g_host_hle_history[(seq - 1u) % HOST_HLE_HISTORY_CAP];
        if (__atomic_load_n(&r->seq, __ATOMIC_ACQUIRE) != seq) continue;
        uint64_t site = r->site, a0 = r->a0, a1 = r->a1, a2 = r->a2, ret = r->ret;
        int slot = r->slot;
        const char *name = r->name;
        if (__atomic_load_n(&r->seq, __ATOMIC_ACQUIRE) == seq)
            printf("HOST_HLE_HISTORY seq=%llu slot=%d name=%s site=0x%llx a0=0x%llx a1=0x%llx a2=0x%llx ret=0x%llx\n",
                   (unsigned long long)seq, slot, name ? name : "?", (unsigned long long)site,
                   (unsigned long long)a0, (unsigned long long)a1, (unsigned long long)a2,
                   (unsigned long long)ret);
    }
    fflush(stdout);
}
#endif

static const char *last_shim_load(void) {
    return __atomic_load_n(&lift_last_shim, __ATOMIC_RELAXED);
}

extern void lift_quota_tick(void);
#ifdef LIFT_SHEPARD_TRACE
/* Only the guest scheduler thread writes this state. Sample the polling fiber's
 * indirect targets after each press and release; other fibers can run between them. */
extern uint64_t lift_render_flips(void) __attribute__((weak));
enum { SHEPARD_PATH_LIMIT = 64 };
static unsigned shepard_poll, shepard_edge, shepard_left;
static int shepard_slot;
static uint32_t shepard_buttons;
static uint64_t shepard_path[8];

static uint64_t shepard_flip(void) {
    return lift_render_flips ? lift_render_flips() : 0;
}

static void shepard_path_note(uint64_t block) {
    unsigned index = (SHEPARD_PATH_LIMIT - shepard_left--) % 8;
    shepard_path[index] = block;
    if (index == 7) {
        LIFT_DIAG_PRINTF("SHEPARD_PATH edge=%u first=%u rip=%llx,%llx,%llx,%llx,%llx,%llx,%llx,%llx\n",
               shepard_edge, SHEPARD_PATH_LIMIT - shepard_left - 8,
               (unsigned long long)shepard_path[0], (unsigned long long)shepard_path[1],
               (unsigned long long)shepard_path[2], (unsigned long long)shepard_path[3],
               (unsigned long long)shepard_path[4], (unsigned long long)shepard_path[5],
               (unsigned long long)shepard_path[6], (unsigned long long)shepard_path[7]);
    }
}

static uint64_t shepard_guest_return(uint64_t sp) {
    uint64_t rip = 0;
    if (sp && sp <= LIFT_GUEST_SIZE - sizeof rip) memcpy(&rip, guest + sp, sizeof rip);
    return rip;
}

static void shepard_pad_note(const char *name, const uint64_t *a, uint64_t ret) {
    static unsigned errors;
    uint64_t dst = a[4];
    unsigned poll = ++shepard_poll;
    if (ret != (strcmp(name, "scePadRead") == 0 ? 1u : 0u) ||
        !dst || dst > LIFT_GUEST_SIZE - 88) {
        if (++errors <= 16)
            fprintf(stderr, "SHEPARD_READ_ERROR poll=%u api=%s ret=0x%llx caller=0x%llx\n",
                   poll, name, (unsigned long long)ret, (unsigned long long)shepard_guest_return(a[7]));
        return;
    }
    uint32_t buttons;
    memcpy(&buttons, guest + dst, sizeof buttons);
    if (shepard_edge && buttons == shepard_buttons) return;
    /* The shared OrbisPadData HLE writes connected@76 and timestamp@80. */
    uint64_t usec;
    memcpy(&usec, guest + dst + 80, sizeof usec);
    shepard_slot = me1_current_slot();
    LIFT_DIAG_PRINTF("SHEPARD_READ edge=%u poll=%u us=%llu flip=%llu slot=%d api=%s caller=0x%llx from=0x%x to=0x%x connected=%u\n",
           ++shepard_edge, poll, (unsigned long long)usec, (unsigned long long)shepard_flip(),
           shepard_slot, name, (unsigned long long)shepard_guest_return(a[7]), shepard_buttons,
           buttons, (unsigned)guest[dst + 76]);
    shepard_left = ((buttons ^ shepard_buttons) & (ME1_PAD_CROSS | ME1_PAD_CIRCLE)) ? SHEPARD_PATH_LIMIT : 0;
    shepard_buttons = buttons;
}
#endif
/* Returns its argument: the host bench's unpatched dispatch_guest.S feeds x0 straight to recomp_lookup_guest after this call
 * (the NRO copy reloads x0 itself), and lift_quota_tick may yield and clobber it. */
#ifdef LIFT_SHEPARD_TRACE
uint64_t me1_diag_block(uint64_t block) {
    if (shepard_left && me1_current_slot() == shepard_slot) shepard_path_note(block);
    lift_quota_tick();
    return block;
}
#else
uint64_t me1_diag_block(uint64_t block) { lift_quota_tick(); return block; }
#endif
void recomp_note_target(uint64_t rip, unsigned long calls) { (void)rip; (void)calls; }

/* Bench controls (host main sets them): stop at the first placeholder / after N HLE crossings. */
int lift_stop_on_placeholder;
unsigned lift_hle_limit;
void lift_placeholder_hit(const char *what) {
    const char *last = last_shim_load();
    fprintf(stderr, "LIFT_PLACEHOLDER_HIT %s last_shim=%s\n", what, last ? last : "-");
    fflush(stdout);
    if (lift_stop_on_placeholder) { lift_terminal_values("placeholder_exit_requested",40,0,0,0); printf("HOST_STOP_AT_PLACEHOLDER %s\n", what); fflush(stdout); _exit(40); }
}

static const char *resolve_name(const void *shim, uint64_t site, const char **nid) {
    const char *name = NULL;
    for (unsigned i = 0; i < import_slots_len; i++)
        if ((const void *)import_slots[i].fn == shim) { name = import_slots[i].name; break; }
    for (unsigned i = 0; !name && i < shim_table_len; i++)
        if (shim_table[i].fn == shim) name = shim_table[i].name;
    const Me1Import *imp = me1_import_by_entry(site);
    if (imp) { *nid = imp->nid; if (imp->resolved_name) name = imp->resolved_name; }
    const char *t = me1_name_for(site);
    if (t) name = t;
    return name;
}

extern void lift_hle_enter(void);
extern void lift_hle_leave(void);
static void host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call);
/* Called from trampoline.S (_recomp_call_shim): x0 = shim, x1 = guest site.  The depth counter tells the dispatch
 * quota (lift_threads.c) that this fiber is inside an HLE and must not be preempted by it. */
void host_shim_hit(const void *shim, uint64_t site, LiftHleCall *call) {
#ifdef LIFT_WG_ENABLED
    LiftWgFrame wg_bridge;uint64_t wg_ret=0,sp=call->args[7];if(sp<LIFT_GUEST_SIZE-8)memcpy(&wg_ret,guest+sp,8);lift_wg_enter("bridge",call->args,wg_ret,&wg_bridge);
#endif
#ifdef LIFT_HLE_OBSERVER
    LiftHleFrame observed;
    lift_hle_observer_enter(me1_current_slot(), (uint64_t)(uintptr_t)shim, site, &observed);
#endif
    lift_hle_enter();
    host_shim_hit_inner(shim, site, call);
    lift_hle_leave();
#ifdef LIFT_WG_ENABLED
    lift_wg_leave(&wg_bridge);
#endif
#ifdef LIFT_HLE_OBSERVER
    /* Captured slot + stack-local previous frame survive yields and callbacks. */
    lift_hle_observer_leave(&observed);
#endif
}

extern unsigned hle_resolve133(const char *);
extern uint64_t hle_dispatch_index133(const char *,const uint64_t *,LiftHleResult *,unsigned);
static void host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call) {
    const uint64_t *A = call->args;
    const char *nid = "?";
    static _Thread_local uint64_t nc_site[4096];
    static _Thread_local const void *nc_shim[4096];
    static _Thread_local const char *nc_name[4096], *nc_nid[4096];
    /* perf1: everything that depends only on the name is decided once per call site (cache miss) instead of
     * strcmp/strstr chains on every HLE crossing. */
    enum { F_STK = 1, F_PEXIT = 2, F_SEMADEL = 4, F_USLEEP = 8, F_WAIT = 16, F_SYNC = 32,
           F_MEMCPY = 64, F_MEMSET = 128, F_MEMMOVE = 256, F_PAD_READ = 512, F_IME = 1024, F_AUDIO_EVENT = 2048 };
    static _Thread_local unsigned short nc_flags[4096];
#ifdef ME1_AUDIO
    static _Thread_local unsigned short nc_audio[4096];
    static _Thread_local unsigned char nc_audio_timing[4096];
#endif
    unsigned h = (unsigned)((site >> 4) ^ (site >> 16)) & 4095u;
    const char *name;
    unsigned fl;
    if (nc_site[h] == site && nc_shim[h] == shim) { name = nc_name[h]; nid = nc_nid[h]; fl = nc_flags[h]; }
    else {
        name = resolve_name(shim, site, &nid);
#ifdef ME1_AUDIO
        nc_audio[h] = (unsigned short)lift_audio_import_index(name);
        nc_audio_timing[h] = (unsigned char)lift_audio_timing_op(name);
#endif
        fl = 0;
#ifdef ME1_AUDIO
        if(name && (!strcmp(name,"sceAudio3dInitialize") || !strcmp(name,"sceAudioOutInit") || !strcmp(name,"sceAudioOutClose") || !strcmp(name,"sceAudioOutSetVolume"))) fl |= F_AUDIO_EVENT;
#endif
        if (name) {
            if (!strcmp(name, "__stack_chk_fail")) fl |= F_STK;
            if (!strcmp(name, "scePthreadExit") || !strcmp(name, "pthread_exit")) fl |= F_PEXIT;
            if (!strcmp(name, "sceKernelDeleteSema")) fl |= F_SEMADEL;
            if (!strcmp(name, "sceKernelUsleep")) fl |= F_USLEEP;
            if (strstr(name, "Usleep") || strstr(name, "Sleep") || strstr(name, "str_eq")) fl |= F_WAIT;
            if (strstr(name, "Pthread") || strstr(name, "pthread") || strstr(name, "Sema") || strstr(name, "Futex") ||
                strstr(name, "futex") || strstr(name, "Cond") || strstr(name, "cond") || strstr(name, "Usleep") ||
                strstr(name, "Sleep")) fl |= F_SYNC;
            if (!strcmp(name, "memcpy")) fl |= F_MEMCPY;
            if (!strcmp(name, "memset")) fl |= F_MEMSET;
            if (!strcmp(name, "memmove")) fl |= F_MEMMOVE;
#ifdef LIFT_SHEPARD_TRACE
            if (!strcmp(name, "scePadReadState") || !strcmp(name, "scePadRead")) fl |= F_PAD_READ;
            if (!strncmp(name, "sceIme", 6)) fl |= F_IME;
#endif
        }
        nc_site[h] = site; nc_shim[h] = shim; nc_name[h] = name; nc_nid[h] = nid; nc_flags[h] = (unsigned short)(fl |= hle_resolve133(name)<<12);
    }
#ifdef ME1_AUDIO
    const unsigned audio_index = nc_audio[h];
    const unsigned audio_timing_op = nc_audio_timing[h];
#endif
#ifdef LIFT_HLE_OBSERVER
    lift_hle_observer_resolve(me1_current_slot(), !name ? LIFT_HLE_UNRESOLVED :
        (fl & F_MEMCPY) ? LIFT_HLE_MEMCPY : (fl & F_MEMMOVE) ? LIFT_HLE_MEMMOVE :
        (fl & F_MEMSET) ? LIFT_HLE_MEMSET : LIFT_HLE_GENERIC);
#endif
#ifdef LIFT_WG_ENABLED
    lift_wg_name(name);
#endif
    unsigned calls = __atomic_add_fetch(&lift_hle_calls, 1, __ATOMIC_RELAXED);
    lift_terminal_hle_enter(name,site,A,guest,LIFT_GUEST_SIZE);
    __atomic_store_n(&lift_last_shim, name, __ATOMIC_RELAXED);
    __atomic_store_n(&lift_last_site,site,__ATOMIC_RELAXED);
    lift_trace("HLE", name ? name : "(unresolved)", site, A[5]);   /* before the call: last line = culprit */
    if (fl & F_STK) {
        /* The corpus uses an imported global guard, not FS:0x28.  Capture
         * both sides of the comparison while x25/RBP and x26/RSP are still
         * the guest registers from the failing frame. */
        uint64_t rbp = A[6], rsp = A[7], fs = A[18], local = 0, guardp = 0, guard = 0, ret = 0;
        if (rbp >= 0x30 && rbp - 0x30 + 8 <= LIFT_GUEST_SIZE) local = *(uint64_t *)(void *)(guest + rbp - 0x30);
        if (UINT64_C(0x259ab00) + 8 <= LIFT_GUEST_SIZE) guardp = *(uint64_t *)(void *)(guest + 0x259ab00);
        if (guardp + 8 <= LIFT_GUEST_SIZE) guard = *(uint64_t *)(void *)(guest + guardp);
        if (rsp + 8 <= LIFT_GUEST_SIZE) ret = *(uint64_t *)(void *)(guest + rsp);
        fprintf(stderr, "LIFT_STACK_CHK site=0x%llx rbp=0x%llx rsp=0x%llx x27=0x%llx local=0x%llx guardp=0x%llx guard=0x%llx ret=0x%llx slot=%d\n",
               (unsigned long long)site, (unsigned long long)rbp, (unsigned long long)rsp,
               (unsigned long long)fs, (unsigned long long)local, (unsigned long long)guardp,
               (unsigned long long)guard, (unsigned long long)ret, me1_current_slot());
        fflush(stdout);
#ifdef ME1_HLE_HISTORY
        /* This is a controlled guest termination, not necessarily a host signal.
         * Dump here as well as from host_fault(), while the 128 records still
         * describe the code immediately preceding the failed frame. */
        lift_host_hle_history_dump();
#endif
    }
    if (!name) {
        fprintf(stderr, "HOST_HLE_UNRESOLVED site=0x%llx shim=%p\n", (unsigned long long)site, shim);
        fflush(stdout);
        lift_placeholder_hit("HLE_UNRESOLVED");
        call->result.value = 0;
        return;
    }
    if (lift_hle_limit && calls > lift_hle_limit) {
#ifdef ME1_HLE_HISTORY
        lift_host_hle_history_dump();
#endif
        lift_terminal_values("hle_limit",calls,lift_hle_limit,site,0);
        printf("HOST_HLE_LIMIT calls=%u last_shim=%s\n", calls, name); fflush(stdout); _exit(41);
    }
    if (fl & F_PEXIT) {
        extern void me1_thread_exit(uint64_t);
        me1_thread_exit(A[5]);   /* returns only on the main thread */
    }
#ifdef LIFT_VIDEOCORE
    int vc_capture = lift_vc_bridge_capture_submit(name, A, guest, LIFT_GUEST_SIZE);
    if (vc_capture < 0) { fprintf(stderr, "LIFT_VC_CAPTURE_FAILED %s\n", name); call->result.value = (uint64_t)-1; return; }
#endif
#ifdef ME1_AUDIO
    LiftAudioTiming audio_timing;
    if(audio_timing_op)lift_audio_timing_dispatch_begin(&audio_timing,(unsigned)A[5],audio_timing_op,site);
#endif
    if (fl & (F_MEMCPY | F_MEMSET | F_MEMMOVE)) {
        /* same semantics as the bare shims (range check on both sides, then the native ARM64 routine) without
         * walking the name chains of heap/videoout/equeue/libm/libc first */
        uint64_t d = A[5], n = A[3];
        if (d >= LIFT_GUEST_SIZE || n > LIFT_GUEST_SIZE - d) call->result.value = 0;
        else if (fl & F_MEMSET) { memset(guest + d, (int)(uint8_t)A[4], (size_t)n); call->result.value = d; }
        else {
            uint64_t sr = A[4];
            if (sr >= LIFT_GUEST_SIZE || n > LIFT_GUEST_SIZE - sr) call->result.value = 0;
            else { memmove(guest + d, guest + sr, (size_t)n); call->result.value = d; }
        }
    } else
    {   /* libSceVideoOut + sceGnmInsertWaitFlipDone (lift_videoout.c) and the kernel equeues /
         * VideoOut events (lift_equeue.c), outside runtime/bare */
        extern int lift_videoout_dispatch(const char *, const uint64_t *, uint64_t *);
        extern int lift_equeue_dispatch(const char *, const uint64_t *, uint64_t *);
        extern int lift_heap_dispatch(const char *, const uint64_t *, uint64_t *) __attribute__((weak));
        uint64_t vo_ret;
        /* malloc family: lift_heap.c (split/coalescing allocator) in front of bare's bump+first-fit heap */
        extern int me1_sema_delete(int);
        if (fl & F_SEMADEL) call->result.value = me1_sema_delete((int)A[5]) ? 0x80020003u : 0;
        else if (lift_heap_dispatch && lift_heap_dispatch(name, A, &vo_ret)) call->result.value = vo_ret;
        else if (lift_videoout_dispatch(name, A, &vo_ret) || lift_equeue_dispatch(name, A, &vo_ret)) call->result.value = vo_ret;
        else call->result.value = hle_dispatch_index133(name, A, &call->result,fl>>12);
    }
#ifdef ME1_AUDIO
    if(audio_timing_op)lift_audio_timing_dispatch_end(&audio_timing);
    if (audio_index) lift_audio_import_record(audio_index,call->result.value);
    if(fl & F_AUDIO_EVENT) lift_audio_diag_lifecycle(name,site,A,call->result.value);
#endif
#ifdef LIFT_VIDEOCORE
    if (vc_capture && call->result.value) lift_vc_bridge_submit_failed();
    if ((fl & (F_MEMCPY | F_MEMMOVE | F_MEMSET)) && call->result.value == A[5] &&
        A[5] < LIFT_GUEST_SIZE && A[3] <= LIFT_GUEST_SIZE - A[5] &&
        ((fl & F_MEMSET) || (A[4] < LIFT_GUEST_SIZE && A[3] <= LIFT_GUEST_SIZE - A[4])))
        lift_vc_invalidate_checked(A[5], A[3]);
    lift_vc_note_hle_result(name, A, call->result.value);
#endif
#ifdef LIFT_SHEPARD_TRACE
    if ((fl & F_PAD_READ) && lift_diag_enabled()) shepard_pad_note(name, A, call->result.value);
    if (fl & F_IME)
        LIFT_DIAG_PRINTF("SHEPARD_IME edge=%u poll=%u flip=%llu slot=%d api=%s caller=0x%llx ret=0x%llx\n",
               shepard_edge, shepard_poll, (unsigned long long)shepard_flip(), me1_current_slot(), name,
               (unsigned long long)shepard_guest_return(A[7]), (unsigned long long)call->result.value);
#endif
    {   /* malloc-family diagnostics (lift_heap.c, weak: absent unless linked) */
        extern int lift_heap_stats_on __attribute__((weak));
        extern void lift_heap_observe(const char *, const uint64_t *, uint64_t) __attribute__((weak));
        if (&lift_heap_stats_on && lift_heap_observe && lift_heap_stats_on) lift_heap_observe(name, A, call->result.value);
    }
    {   /* polling sleeps: after yielding to the other fibers, really sleep 100 us (NRO only) */
        extern void lift_usleep_pause(void) __attribute__((weak));
        if (lift_usleep_pause && (fl & F_USLEEP) && A[5] <= 1000u) {
            extern void me1_yield(void);
            /* Return state belongs to this activation even across a yield. */
            me1_yield();            /* usleep(0) has a zero-tick deadline in bare and never yielded */
            lift_usleep_pause();
        }
    }
    lift_terminal_hle_leave(name,site,A,call->result.value,guest,LIFT_GUEST_SIZE);
    lift_trace_hle(name, site, A, call->result.value);
#ifdef ME1_HLE_HISTORY
    host_hle_history_record(name, site, A, call->result.value);
#endif
    if ((fl & F_WAIT) && lift_diag_enabled()) {
        unsigned n = __atomic_add_fetch(&g_wait_trace_count, 1, __ATOMIC_RELAXED);
        if (n <= 64u || (n & 4095u) == 0) {
            uint64_t sp = A[7], ret = 0;
            if (sp + 8u <= LIFT_GUEST_SIZE) ret = *(uint64_t *)(void *)(guest + sp);
            LIFT_DIAG_PRINTF("HOST_WAIT_TRACE n=%u name=%s site=0x%llx slot=%d guest_sp=0x%llx guest_ret=0x%llx arg0=0x%llx ret=0x%llx\n",
                   n, name, (unsigned long long)site, me1_current_slot(),
                   (unsigned long long)sp, (unsigned long long)ret,
                   (unsigned long long)A[5], (unsigned long long)call->result.value);
            fflush(stdout);
        }
    }
    if ((fl & F_SYNC) && lift_diag_enabled()) {
        unsigned n = __atomic_add_fetch(&g_sync_trace_count, 1, __ATOMIC_RELAXED);
        if (n <= 64u || (n & 4095u) == 0) {
            LIFT_DIAG_PRINTF("HOST_SYNC_HLE n=%u slot=%d name=%s ret=0x%llx\n", n, me1_current_slot(), name,
                   (unsigned long long)call->result.value);
            fflush(stdout);
        }
    }
    unsigned remaining = __atomic_load_n(&lift_fast_trace_left, __ATOMIC_RELAXED);
    while (remaining && !__atomic_compare_exchange_n(&lift_fast_trace_left, &remaining, remaining - 1,
                                                      0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) { }
    if (remaining && lift_diag_enabled()) {
        LIFT_DIAG_PRINTF("HOST_HLE_CALL %s nid=%s site=0x%llx rdi=0x%llx rsi=0x%llx rdx=0x%llx -> 0x%llx\n",
               name, nid, (unsigned long long)site, (unsigned long long)A[5], (unsigned long long)A[4],
               (unsigned long long)A[3], (unsigned long long)call->result.value);
        fflush(stdout);
    }
}

/* Indirect branch to a guest RIP that has no lifted function (trampoline.S). */
void me1_dispatch_external_c(uint64_t rip, uint64_t gsp, LiftHleCall *call) {
#ifdef ME1_HLE_HISTORY
    lift_host_hle_history_dump();
#endif
    unsigned origin_valid = gsp <= LIFT_GUEST_SIZE && LIFT_GUEST_SIZE - gsp >= 8;
    uint64_t from = 0; if (origin_valid) memcpy(&from, guest + gsp, 8);
    const char *last = last_shim_load();
    lift_terminal_indirect("indirect_unmapped",rip,from,gsp,origin_valid,!!lift_stop_on_placeholder,last);
    fprintf(stderr, "HOST_INDIRECT_UNMAPPED rip=0x%llx from=0x%llx last_shim=%s\n", (unsigned long long)rip,
           (unsigned long long)from, last ? last : "-");
    fflush(stdout);
    lift_placeholder_hit("INDIRECT_UNMAPPED");
    call->result.value = 0;
    lift_terminal_indirect("indirect_return_zero",rip,from,gsp,origin_valid,0,last);
}

typedef uint64_t (*FastHleFn)(uint8_t *, uint64_t, uint64_t, uint64_t);
extern uint64_t lift_fast_memcpy(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memmove(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memset(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_wcscmp(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_malloc(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern uint64_t lift_fast_heap_free(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern int lift_heap_stats_on __attribute__((weak));
extern uint64_t lift_fast_threadid(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_timecounter(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_memcmp(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_strlen(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_wcslen(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_realloc(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern uint64_t lift_fast_heap_calloc(uint8_t *,uint64_t,uint64_t,uint64_t) __attribute__((weak));
#define FAST_TABLE_SIZE 8192u
uintptr_t lift_fast_tbl[FAST_TABLE_SIZE];
uint64_t lift_fast_plt_base, lift_fast_tbl_count;
unsigned lift_fast_hle_enabled, lift_fast_hle_calls, lift_fast_diag_block;
int *lift_fast_heap_stats_ptr;
static void lift_fast_init(void) {
    memset(lift_fast_tbl,0,sizeof lift_fast_tbl);
#if defined(__SWITCH__)
    lift_fast_diag_block=lift_diag_enabled();
#else
    lift_fast_diag_block=0;
#endif
    lift_fast_tbl_count=0; lift_fast_plt_base=UINT64_MAX;
    for (size_t i=0;i<me1_import_map_count;i++)
        if (me1_import_map[i].guest_entry < lift_fast_plt_base)
            lift_fast_plt_base=me1_import_map[i].guest_entry;
    if (lift_fast_plt_base == UINT64_MAX || (lift_fast_plt_base & 15)) return;
    const char *tier2_env=getenv("ME1_FAST_TIER2");
    int tier2=tier2_env && tier2_env[0]=='1' && !tier2_env[1];
    for (size_t i=0;i<me1_import_map_count;i++) {
        const Me1Import *m=&me1_import_map[i];
        if (m->guest_entry < lift_fast_plt_base || ((m->guest_entry-lift_fast_plt_base)&15)) continue;
        uint64_t index=(m->guest_entry-lift_fast_plt_base)>>4;
        if(index>=FAST_TABLE_SIZE || !m->resolved_name) continue;
        FastHleFn f=0; uintptr_t heap=0;
        if (!strcmp(m->resolved_name,"memcpy")) f=lift_fast_memcpy;
        else if (!strcmp(m->resolved_name,"memmove")) f=lift_fast_memmove;
        else if (!strcmp(m->resolved_name,"memset")) f=lift_fast_memset;
        else if (!strcmp(m->resolved_name,"wcscmp")) f=lift_fast_wcscmp;
        else if (!strcmp(m->resolved_name,"malloc")) {f=lift_fast_heap_malloc; heap=1;}
        else if (!strcmp(m->resolved_name,"free")) {f=lift_fast_heap_free; heap=1;}
        else if (tier2 && (!strcmp(m->resolved_name,"scePthreadGetthreadid") || !strcmp(m->resolved_name,"pthread_getthreadid_np"))) {f=lift_fast_threadid; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"sceKernelGetProcessTimeCounter")) {f=lift_fast_timecounter; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"realloc")) {f=lift_fast_heap_realloc; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"calloc")) {f=lift_fast_heap_calloc; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"memcmp")) f=lift_fast_memcmp;
        else if (tier2 && !strcmp(m->resolved_name,"strlen")) {f=lift_fast_strlen; heap=1;}
        else if (tier2 && !strcmp(m->resolved_name,"wcslen")) f=lift_fast_wcslen;
        if (f && !((uintptr_t)f & 3)) lift_fast_tbl[index]=(uintptr_t)f|heap;
        if (index+1>lift_fast_tbl_count) lift_fast_tbl_count=index+1;
    }
    const char *enabled=getenv("ME1_FAST_HLE");
#if defined(__SWITCH__) && defined(ME1_FAST_HLE) && ME1_FAST_HLE
    if (!enabled) enabled="1";
#endif
    lift_fast_hle_enabled=enabled && *enabled=='1' && !enabled[1];
#if defined(ME1_HLE_HISTORY) || (defined(__SWITCH__) && (!defined(LIFT_NOLOG) || !defined(LIFT_TRACE_RING) || LIFT_TRACE_RING))
    /* The Switch return trace writes the ring even while the diagnostic UI is off. */
    lift_fast_hle_enabled=0;
#endif
    lift_fast_heap_stats_ptr = &lift_heap_stats_on;
    if (lift_fast_heap_stats_ptr && *lift_fast_heap_stats_ptr) lift_fast_hle_enabled=0;
#if defined(__SWITCH__)
    lift_fast_diag_block=lift_diag_enabled();
#else
    lift_fast_diag_block=0;
#endif
}

/* GOT/slot patching, same policy as pd3_entry.c patch_imports(). */
int lift_patch_imports(void) {
    lift_fast_init();
    for (unsigned i = 0; i < import_slots_len; i++) {
        if (import_slots[i].type != 7) continue;
        uint64_t v = import_slots[i].vaddr;
        if (v + 8 > LIFT_GUEST_SIZE) continue;
        uint64_t ident = me1_identity_for(v);
        *(uint64_t *)(void *)(guest + v) = ident ? ident : (uint64_t)(uintptr_t)import_slots[i].fn;
    }
    int rc = me1_apply_function_imports(guest, LIFT_GUEST_SIZE);
    for (unsigned i = 0; i < me1_object_slot_count; i++) {
        uint64_t cell = LIFT_DATA_CELLS_OFF + (uint64_t)i * 64u;
        memset(guest + cell, 0, 64);
        *(uint64_t *)(void *)(guest + me1_object_slots[i].vaddr) = cell;
        if (strcmp(me1_object_slots[i].name, "__stack_chk_guard") == 0)
            *(uint64_t *)(void *)(guest + cell) = 0x5A5A5A5Aull;
    }
    return rc;
}

const char *lift_terminal_resolve_fast(uint64_t site) {const char *name=me1_name_for(site);if(name)return name;const Me1Import *imp=me1_import_by_entry(site);return imp?imp->resolved_name:NULL;}

#endif
