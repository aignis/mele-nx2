/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Included once by lift_dispatch.c so no new link object is introduced. */
#include "lift_diag_main_cpu.h"

#if LIFT_DIAG_MAIN_CPU

#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define LIFT_DIAG_HLE_TBL_CAP 512u
#define LIFT_DIAG_INDIRECT_TBL_CAP 512u
#define LIFT_DIAG_HLE_STACK_MAX 16u
#define LIFT_DIAG_TOP_K 16u

typedef struct {
    const char *name;
    uint64_t site;
    uint64_t calls;
    uint64_t ticks;
    uint8_t subsys;
    uint8_t used;
} LiftDiagHleEntry;

typedef struct {
    uint64_t block;
    uint64_t sampled_hits;
    uint8_t used;
} LiftDiagIndirectEntry;

typedef struct {
    uint64_t calls;
    uint64_t ticks;
} LiftDiagSubsysTotals;

typedef struct {
    uint64_t window_start_ticks;
    uint32_t seen_reset_seq;
    uint8_t initialized;
    uint8_t tramo_marked;
    uint8_t hle_depth;
    uint64_t hle_stack_children[LIFT_DIAG_HLE_STACK_MAX];

    LiftDiagSubsysTotals subsys[LIFT_DIAG_SUBSYS_COUNT];
    uint64_t hle_total_calls;
    uint64_t hle_total_ticks;
    uint64_t hle_overflow_calls;
    uint64_t hle_overflow_ticks;

    uint64_t indirect_calls;
    uint64_t indirect_sampled_calls;
    uint64_t indirect_sampled_ticks;
    uint64_t indirect_overflow_hits;

    LiftDiagHleEntry hle_tbl[LIFT_DIAG_HLE_TBL_CAP];
    LiftDiagIndirectEntry indirect_tbl[LIFT_DIAG_INDIRECT_TBL_CAP];
} LiftDiagMainCpuState;

static LiftDiagMainCpuState g_diag_main_cpu;
static uint32_t g_diag_reset_seq;
static uint64_t g_diag_mark_tick;

static const char *const g_diag_subsys_names[LIFT_DIAG_SUBSYS_COUNT] = {
    "gnm_submit",
    "sync_threads",
    "memory",
    "audio_pad_fs",
    "rest"
};

#ifdef LIFT_DIAG_MAIN_CPU_TEST_CLOCK
extern uint64_t lift_diag_test_tick(void);
extern uint64_t lift_diag_test_freq(void);
#endif

extern int me1_current_slot(void) __attribute__((weak));

static inline int lift_diag_is_main_guest_thread(void) {
    return !me1_current_slot || me1_current_slot() == -1;
}

uint64_t lift_diag_main_cpu_now_tick(void) {
#ifdef LIFT_DIAG_MAIN_CPU_TEST_CLOCK
    return lift_diag_test_tick();
#elif defined(__SWITCH__)
    uint64_t v = 0;
    __asm__ volatile("mrs %0, cntpct_el0" : "=r"(v));
    return v;
#else
    struct timespec ts;
#ifdef CLOCK_MONOTONIC_RAW
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &ts) == 0)
        return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
#endif
    if (clock_gettime(CLOCK_MONOTONIC, &ts) == 0)
        return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
    return 0;
#endif
}

uint64_t lift_diag_main_cpu_freq_hz(void) {
#ifdef LIFT_DIAG_MAIN_CPU_TEST_CLOCK
    return lift_diag_test_freq();
#elif defined(__SWITCH__)
    uint64_t v = 0;
    __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(v));
    return v;
#else
    return 1000000000ULL;
#endif
}

static uint64_t lift_diag_ticks_to_ns(uint64_t ticks, uint64_t freq) {
    if (!freq || !ticks) return 0;
    if (freq == 1000000000ULL) return ticks;
    uint64_t sec = ticks / freq;
    uint64_t rem = ticks % freq;
    if (freq <= 18000000000ULL)
        return sec * 1000000000ULL + (rem * 1000000000ULL) / freq;
    return (ticks / (freq / 1000000ULL)) * 1000ULL;
}

static uint64_t lift_diag_scale_u64(uint64_t num, uint64_t mul, uint64_t den) {
    if (!den || !num || !mul) return 0;
    uint64_t q = mul / den;
    uint64_t r = mul % den;
    return q * num + (r * num) / den;
}

static int lift_diag_starts_with(const char *s, const char *prefix) {
    size_t n = strlen(prefix);
    return strncmp(s, prefix, n) == 0;
}

static int lift_diag_in_list(const char *s, const char *const *list, size_t count) {
    for (size_t i = 0; i < count; i++) {
        if (strcmp(s, list[i]) == 0) return 1;
    }
    return 0;
}

LiftDiagSubsys lift_diag_main_cpu_classify(const char *name) {
    static const char *const sync_exact[] = {
        "sched_yield", "usleep", "nanosleep", "sleep",
        "sceKernelUsleep", "sceKernelSleep", "sceKernelNanosleep"
    };
    static const char *const mem_exact[] = {
        "memcpy", "memmove", "memset", "memcmp", "bzero", "bcopy",
        "malloc", "free", "realloc", "calloc", "memalign",
        "aligned_alloc", "posix_memalign", "malloc_usable_size", "reallocf",
        "_Znwm", "_Znam", "_ZdlPv", "_ZdaPv",
        "mmap", "munmap", "mprotect",
        "sceKernelMunmap", "sceKernelMprotect",
        "sceKernelAllocateDirectMemory", "sceKernelReleaseDirectMemory",
        "sceKernelMapDirectMemory", "sceKernelMapFlexibleMemory",
        "sceKernelReleaseFlexibleMemory", "sceKernelVirtualQuery",
        "sceKernelQueryMemoryProtection", "sceKernelReserveVirtualRange",
        "sceKernelAvailableDirectMemorySize", "sceKernelAvailableFlexibleMemorySize",
        "sceKernelCheckedReleaseDirectMemory"
    };
    static const char *const fs_exact[] = {
        "sceKernelOpen", "sceKernelClose", "sceKernelRead", "sceKernelPread",
        "sceKernelWrite", "sceKernelPwrite", "sceKernelLseek",
        "sceKernelFstat", "sceKernelStat", "sceKernelOpenDir",
        "sceKernelGetdents", "sceKernelMkdir", "sceKernelRmdir",
        "sceKernelUnlink", "sceKernelRename", "sceKernelFsync",
        "sceKernelChmod", "sceKernelSync", "sceKernelCheckReachability",
        "open", "close", "read", "pread", "write", "pwrite", "lseek",
        "stat", "fstat", "fopen", "fclose", "fread", "fwrite",
        "fseek", "ftell", "fflush", "opendir", "readdir", "closedir"
    };
    if (!name || !*name) return LIFT_DIAG_SUBSYS_REST;

    if (lift_diag_starts_with(name, "sceGnm") ||
        lift_diag_starts_with(name, "sceVideoOut"))
        return LIFT_DIAG_SUBSYS_GNM_SUBMIT;

    if (lift_diag_starts_with(name, "scePthread") ||
        lift_diag_starts_with(name, "pthread_") ||
        lift_diag_in_list(name, sync_exact, sizeof(sync_exact) / sizeof(sync_exact[0])))
        return LIFT_DIAG_SUBSYS_SYNC_THREADS;

    if (lift_diag_starts_with(name, "sceKernel")) {
        if (strstr(name, "Sema") || strstr(name, "EventFlag") ||
            strstr(name, "Equeue") || strstr(name, "UserEvent") ||
            strstr(name, "TimerEvent") || strstr(name, "Barrier") ||
            strstr(name, "Mutex") || strstr(name, "Cond") ||
            strstr(name, "Rwlock") || strstr(name, "Wait"))
            return LIFT_DIAG_SUBSYS_SYNC_THREADS;
        if (lift_diag_starts_with(name, "sceKernelMap") ||
            lift_diag_starts_with(name, "sceKernelUnmap"))
            return LIFT_DIAG_SUBSYS_MEMORY;
    }

    if (lift_diag_starts_with(name, "sceLibcMspace") ||
        lift_diag_starts_with(name, "__memcpy") ||
        lift_diag_starts_with(name, "__memset") ||
        lift_diag_starts_with(name, "__memmove") ||
        lift_diag_in_list(name, mem_exact, sizeof(mem_exact) / sizeof(mem_exact[0])))
        return LIFT_DIAG_SUBSYS_MEMORY;

    if (lift_diag_starts_with(name, "sceAudio") ||
        lift_diag_starts_with(name, "sceAjm") ||
        lift_diag_starts_with(name, "scePad") ||
        lift_diag_starts_with(name, "sceIme") ||
        lift_diag_starts_with(name, "sceMouse") ||
        lift_diag_starts_with(name, "sceKeyboard") ||
        lift_diag_starts_with(name, "sceFios") ||
        lift_diag_starts_with(name, "sceSaveData") ||
        lift_diag_in_list(name, fs_exact, sizeof(fs_exact) / sizeof(fs_exact[0])))
        return LIFT_DIAG_SUBSYS_AUDIO_PAD_FS;

    return LIFT_DIAG_SUBSYS_REST;
}

static void lift_diag_clear_state_locked(uint64_t start_tick, uint32_t seq, uint8_t tramo) {
    memset(&g_diag_main_cpu, 0, sizeof(g_diag_main_cpu));
    g_diag_main_cpu.window_start_ticks = start_tick;
    g_diag_main_cpu.seen_reset_seq = seq;
    g_diag_main_cpu.initialized = 1;
    g_diag_main_cpu.tramo_marked = tramo;
}

void lift_diag_main_cpu_session_reset(void) {
    uint64_t now = lift_diag_main_cpu_now_tick();
    uint32_t seq = __atomic_load_n(&g_diag_reset_seq, __ATOMIC_ACQUIRE);
    lift_diag_clear_state_locked(now, seq, 0);
}

void lift_diag_main_cpu_mark_tramo(unsigned tramo) {
    if (tramo != 1u) return;
    __atomic_store_n(&g_diag_mark_tick, lift_diag_main_cpu_now_tick(), __ATOMIC_RELAXED);
    __atomic_add_fetch(&g_diag_reset_seq, 1u, __ATOMIC_RELEASE);
}

static inline void lift_diag_apply_pending_reset(void) {
    uint32_t target = __atomic_load_n(&g_diag_reset_seq, __ATOMIC_ACQUIRE);
    if (__builtin_expect(!g_diag_main_cpu.initialized ||
                             g_diag_main_cpu.seen_reset_seq != target, 0)) {
        uint8_t marked = (target != 0u) ? 1u : 0u;
        uint64_t t0 = marked ? __atomic_load_n(&g_diag_mark_tick, __ATOMIC_RELAXED)
                             : lift_diag_main_cpu_now_tick();
        if (!t0) t0 = lift_diag_main_cpu_now_tick();
        lift_diag_clear_state_locked(t0, target, marked);
    }
}

static uint32_t lift_diag_hash_str(const char *s) {
    uint32_t h = 2166136261u;
    for (; *s; s++) {
        h ^= (uint8_t)*s;
        h *= 16777619u;
    }
    return h;
}

static uint32_t lift_diag_hash_u64(uint64_t x) {
    x ^= x >> 33;
    x *= 0xff51afd7ed558ccdULL;
    x ^= x >> 33;
    return (uint32_t)x;
}

static void lift_diag_record_hle_internal(uint64_t site, const char *name,
                                          LiftDiagSubsys subsys, uint64_t excl_ticks) {
    unsigned sidx = ((unsigned)subsys < LIFT_DIAG_SUBSYS_COUNT)
                        ? (unsigned)subsys
                        : (unsigned)LIFT_DIAG_SUBSYS_REST;
    g_diag_main_cpu.subsys[sidx].calls++;
    g_diag_main_cpu.subsys[sidx].ticks += excl_ticks;
    g_diag_main_cpu.hle_total_calls++;
    g_diag_main_cpu.hle_total_ticks += excl_ticks;

    const char *label = (name && *name) ? name : "unknown_hle";
    uint32_t mask = LIFT_DIAG_HLE_TBL_CAP - 1u;
    uint32_t idx = (name && *name) ? (lift_diag_hash_str(label) & mask)
                                   : (lift_diag_hash_u64(site) & mask);

    for (uint32_t probe = 0; probe < LIFT_DIAG_HLE_TBL_CAP; probe++) {
        LiftDiagHleEntry *e = &g_diag_main_cpu.hle_tbl[(idx + probe) & mask];
        if (!e->used) {
            e->used = 1;
            e->name = label;
            e->site = site;
            e->subsys = (uint8_t)sidx;
            e->calls = 1;
            e->ticks = excl_ticks;
            return;
        }
        if ((e->name == label) ||
            (name && *name && e->name && strcmp(e->name, label) == 0) ||
            ((!name || !*name) && e->site == site)) {
            e->calls++;
            e->ticks += excl_ticks;
            return;
        }
    }
    g_diag_main_cpu.hle_overflow_calls++;
    g_diag_main_cpu.hle_overflow_ticks += excl_ticks;
}

void lift_diag_main_cpu_hle_enter(LiftDiagHleFrame *frame) {
    if (!frame) return;
    frame->active = 0;
    if (!lift_diag_is_main_guest_thread()) return;
    lift_diag_apply_pending_reset();

    uint8_t depth = g_diag_main_cpu.hle_depth;
    if (depth < LIFT_DIAG_HLE_STACK_MAX) {
        g_diag_main_cpu.hle_stack_children[depth] = 0;
        frame->depth_idx = depth;
        g_diag_main_cpu.hle_depth = (uint8_t)(depth + 1u);
    } else {
        frame->depth_idx = LIFT_DIAG_HLE_STACK_MAX;
    }
    frame->reset_seq = g_diag_main_cpu.seen_reset_seq;
    frame->child_ticks = 0;
    frame->active = 1;
    frame->t0 = lift_diag_main_cpu_now_tick();
}

void lift_diag_main_cpu_hle_leave(const LiftDiagHleFrame *frame, uint64_t site,
                                  const char *name, LiftDiagSubsys subsys) {
    if (!frame || !frame->active) return;
    if (!lift_diag_is_main_guest_thread()) return;
    lift_diag_apply_pending_reset();

    if (frame->reset_seq != g_diag_main_cpu.seen_reset_seq) return;

    uint64_t t1 = lift_diag_main_cpu_now_tick();
    uint64_t gross = (t1 >= frame->t0) ? (t1 - frame->t0) : 0;
    uint64_t children = 0;

    if (frame->depth_idx < LIFT_DIAG_HLE_STACK_MAX && g_diag_main_cpu.hle_depth > 0) {
        g_diag_main_cpu.hle_depth--;
        children = g_diag_main_cpu.hle_stack_children[frame->depth_idx];
        if (g_diag_main_cpu.hle_depth > 0 &&
            g_diag_main_cpu.hle_depth <= LIFT_DIAG_HLE_STACK_MAX) {
            g_diag_main_cpu.hle_stack_children[g_diag_main_cpu.hle_depth - 1u] += gross;
        }
    }

    uint64_t excl = (gross > children) ? (gross - children) : 0;
    lift_diag_record_hle_internal(site, name, subsys, excl);
}

static void lift_diag_record_fast_resolved(uint64_t site, const char *name,
                                           LiftDiagSubsys subsys,
                                           uint64_t t0, uint64_t t1) {
    if (!lift_diag_is_main_guest_thread()) return;
    lift_diag_apply_pending_reset();
    if (t0 < g_diag_main_cpu.window_start_ticks) return;
    uint64_t dt = (t1 >= t0) ? (t1 - t0) : 0;
    if (g_diag_main_cpu.hle_depth > 0 &&
        g_diag_main_cpu.hle_depth <= LIFT_DIAG_HLE_STACK_MAX) {
        g_diag_main_cpu.hle_stack_children[g_diag_main_cpu.hle_depth - 1u] += dt;
    }
    lift_diag_record_hle_internal(site, name, subsys, dt);
}

int lift_diag_main_cpu_indirect_begin(uint64_t block, uint64_t *t0_out) {
    (void)block;
    if (!lift_diag_is_main_guest_thread()) return 0;
    lift_diag_apply_pending_reset();
    uint64_t call_idx = g_diag_main_cpu.indirect_calls++;
    if ((call_idx & LIFT_DIAG_INDIRECT_SAMPLE_MASK) == 0u) {
        if (t0_out) *t0_out = lift_diag_main_cpu_now_tick();
        return 1;
    }
    return 0;
}

void lift_diag_main_cpu_indirect_end(uint64_t block, uint64_t t0) {
    if (!lift_diag_is_main_guest_thread()) return;
    lift_diag_apply_pending_reset();
    if (t0 < g_diag_main_cpu.window_start_ticks) return;
    uint64_t t1 = lift_diag_main_cpu_now_tick();
    uint64_t dt = (t1 >= t0) ? (t1 - t0) : 0;
    g_diag_main_cpu.indirect_sampled_calls++;
    g_diag_main_cpu.indirect_sampled_ticks += dt;

    uint32_t mask = LIFT_DIAG_INDIRECT_TBL_CAP - 1u;
    uint32_t idx = lift_diag_hash_u64(block) & mask;
    for (uint32_t probe = 0; probe < LIFT_DIAG_INDIRECT_TBL_CAP; probe++) {
        LiftDiagIndirectEntry *e = &g_diag_main_cpu.indirect_tbl[(idx + probe) & mask];
        if (!e->used) {
            e->used = 1;
            e->block = block;
            e->sampled_hits = 1;
            return;
        }
        if (e->block == block) {
            e->sampled_hits++;
            return;
        }
    }
    g_diag_main_cpu.indirect_overflow_hits++;
}

typedef struct {
    int fd;
    char buf[1024];
    size_t pos;
    int err;
} LiftDiagWriter;

static void lift_diag_writer_flush(LiftDiagWriter *w) {
    if (w->err || !w->pos) return;
    size_t off = 0;
    while (off < w->pos) {
        ssize_t n = write(w->fd, w->buf + off, w->pos - off);
        if (n < 0) {
            if (errno == EINTR) continue;
            w->err = errno ? errno : EIO;
            return;
        }
        off += (size_t)n;
    }
    w->pos = 0;
}

static void lift_diag_writer_put(LiftDiagWriter *w, const char *s, size_t len) {
    if (w->err) return;
    while (len > 0) {
        size_t space = sizeof(w->buf) - w->pos;
        if (space == 0) {
            lift_diag_writer_flush(w);
            if (w->err) return;
            space = sizeof(w->buf);
        }
        size_t chunk = (len < space) ? len : space;
        memcpy(w->buf + w->pos, s, chunk);
        w->pos += chunk;
        s += chunk;
        len -= chunk;
    }
}

#define lift_diag_writer_lit(w, s) lift_diag_writer_put((w), (s), sizeof(s) - 1u)

static void lift_diag_writer_fmt(LiftDiagWriter *w, const char *fmt, ...) {
    char tmp[384];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(tmp, sizeof(tmp), fmt, ap);
    va_end(ap);
    if (n <= 0) return;
    size_t len = (size_t)n;
    if (len >= sizeof(tmp)) len = sizeof(tmp) - 1u;
    lift_diag_writer_put(w, tmp, len);
}

static void lift_diag_writer_json_str(LiftDiagWriter *w, const char *s) {
    lift_diag_writer_put(w, "\"", 1);
    if (s) {
        for (; *s; s++) {
            unsigned char c = (unsigned char)*s;
            if (c == '"' || c == '\\') {
                char esc[2] = {'\\', (char)c};
                lift_diag_writer_put(w, esc, 2);
            } else if (c < 0x20u) {
                char esc[7];
                snprintf(esc, sizeof(esc), "\\u%04x", (unsigned)c);
                lift_diag_writer_put(w, esc, 6);
            } else {
                lift_diag_writer_put(w, (const char *)&c, 1);
            }
        }
    }
    lift_diag_writer_put(w, "\"", 1);
}

static void lift_diag_select_top_hle(uint32_t *out_idx, uint32_t *out_count, int by_ticks) {
    uint32_t n = 0;
    for (uint32_t i = 0; i < LIFT_DIAG_HLE_TBL_CAP; i++) {
        if (!g_diag_main_cpu.hle_tbl[i].used) continue;
        uint64_t c = g_diag_main_cpu.hle_tbl[i].calls;
        uint64_t t = g_diag_main_cpu.hle_tbl[i].ticks;
        uint32_t pos = n;
        for (uint32_t j = 0; j < n; j++) {
            const LiftDiagHleEntry *cur = &g_diag_main_cpu.hle_tbl[out_idx[j]];
            int better = by_ticks
                ? (t > cur->ticks || (t == cur->ticks && c > cur->calls))
                : (c > cur->calls || (c == cur->calls && t > cur->ticks));
            if (better) {
                pos = j;
                break;
            }
        }
        if (pos < LIFT_DIAG_TOP_K) {
            uint32_t limit = (n < LIFT_DIAG_TOP_K) ? n : (LIFT_DIAG_TOP_K - 1u);
            for (uint32_t j = limit; j > pos; j--) out_idx[j] = out_idx[j - 1u];
            out_idx[pos] = i;
            if (n < LIFT_DIAG_TOP_K) n++;
        }
    }
    *out_count = n;
}

static void lift_diag_write_top_hle(LiftDiagWriter *w, const uint32_t *idx, uint32_t n, uint64_t freq) {
    for (uint32_t i = 0; i < n; i++) {
        const LiftDiagHleEntry *e = &g_diag_main_cpu.hle_tbl[idx[i]];
        uint64_t ens = lift_diag_ticks_to_ns(e->ticks, freq);
        lift_diag_writer_lit(w, "    {\"name\": ");
        lift_diag_writer_json_str(w, e->name);
        lift_diag_writer_fmt(w,
            ", \"subsys\": \"%s\", \"calls\": %llu, \"ticks\": %llu, \"ns\": %llu}%s\n",
            g_diag_subsys_names[e->subsys],
            (unsigned long long)e->calls,
            (unsigned long long)e->ticks,
            (unsigned long long)ens,
            (i + 1u < n) ? "," : "");
    }
}

static void lift_diag_select_top_indirect(uint32_t *out_idx, uint32_t *out_count) {
    uint32_t n = 0;
    for (uint32_t i = 0; i < LIFT_DIAG_INDIRECT_TBL_CAP; i++) {
        if (!g_diag_main_cpu.indirect_tbl[i].used) continue;
        uint64_t h = g_diag_main_cpu.indirect_tbl[i].sampled_hits;
        uint32_t pos = n;
        for (uint32_t j = 0; j < n; j++) {
            if (h > g_diag_main_cpu.indirect_tbl[out_idx[j]].sampled_hits) {
                pos = j;
                break;
            }
        }
        if (pos < LIFT_DIAG_TOP_K) {
            uint32_t limit = (n < LIFT_DIAG_TOP_K) ? n : (LIFT_DIAG_TOP_K - 1u);
            for (uint32_t j = limit; j > pos; j--) out_idx[j] = out_idx[j - 1u];
            out_idx[pos] = i;
            if (n < LIFT_DIAG_TOP_K) n++;
        }
    }
    *out_count = n;
}

int lift_diag_main_cpu_dump(const char *json_path, void (*log_fn)(const char *)) {
    if (!json_path || !*json_path) return 0;
    lift_diag_apply_pending_reset();

    uint64_t end_tick = lift_diag_main_cpu_now_tick();
    uint64_t freq = lift_diag_main_cpu_freq_hz();
    uint64_t start_tick = g_diag_main_cpu.initialized ? g_diag_main_cpu.window_start_ticks : end_tick;
    uint64_t window_ticks = (end_tick >= start_tick) ? (end_tick - start_tick) : 0;
    uint64_t window_ns = lift_diag_ticks_to_ns(window_ticks, freq);

    uint64_t hle_ticks = g_diag_main_cpu.hle_total_ticks;
    uint64_t hle_ns = lift_diag_ticks_to_ns(hle_ticks, freq);

    uint64_t ind_calls = g_diag_main_cpu.indirect_calls;
    uint64_t ind_scalls = g_diag_main_cpu.indirect_sampled_calls;
    uint64_t ind_sticks = g_diag_main_cpu.indirect_sampled_ticks;
    uint64_t ind_est_ticks = lift_diag_scale_u64(ind_sticks, ind_calls, ind_scalls);
    uint64_t ind_est_ns = lift_diag_ticks_to_ns(ind_est_ticks, freq);

    uint64_t non_guest = hle_ticks + ind_est_ticks;
    uint64_t guest_ticks = (window_ticks > non_guest) ? (window_ticks - non_guest) : 0;
    uint64_t guest_ns = lift_diag_ticks_to_ns(guest_ticks, freq);

    int fd = open(json_path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) return -1;

    LiftDiagWriter w;
    w.fd = fd;
    w.pos = 0;
    w.err = 0;

    lift_diag_writer_fmt(&w,
        "{\n"
        "  \"schema\": 1,\n"
        "  \"tramo\": %u,\n"
        "  \"cntfrq_hz\": %llu,\n"
        "  \"window_ticks\": %llu,\n"
        "  \"window_ns\": %llu,\n"
        "  \"window_ms\": %.3f,\n"
        "  \"hle_total_calls\": %llu,\n"
        "  \"hle_total_ticks\": %llu,\n"
        "  \"hle_total_ns\": %llu,\n"
        "  \"hle_total_ms\": %.3f,\n"
        "  \"subsystems\": {\n",
        (unsigned)g_diag_main_cpu.tramo_marked,
        (unsigned long long)freq,
        (unsigned long long)window_ticks,
        (unsigned long long)window_ns,
        (double)window_ns / 1000000.0,
        (unsigned long long)g_diag_main_cpu.hle_total_calls,
        (unsigned long long)hle_ticks,
        (unsigned long long)hle_ns,
        (double)hle_ns / 1000000.0);

    for (unsigned i = 0; i < LIFT_DIAG_SUBSYS_COUNT; i++) {
        uint64_t st = g_diag_main_cpu.subsys[i].ticks;
        uint64_t sns = lift_diag_ticks_to_ns(st, freq);
        lift_diag_writer_fmt(&w,
            "    \"%s\": {\"calls\": %llu, \"ticks\": %llu, \"ns\": %llu, \"ms\": %.3f}%s\n",
            g_diag_subsys_names[i],
            (unsigned long long)g_diag_main_cpu.subsys[i].calls,
            (unsigned long long)st,
            (unsigned long long)sns,
            (double)sns / 1000000.0,
            (i + 1u < LIFT_DIAG_SUBSYS_COUNT) ? "," : "");
    }

    lift_diag_writer_fmt(&w,
        "  },\n"
        "  \"indirect\": {\n"
        "    \"calls\": %llu,\n"
        "    \"sample_stride\": %u,\n"
        "    \"sampled_calls\": %llu,\n"
        "    \"sampled_ticks\": %llu,\n"
        "    \"est_ticks\": %llu,\n"
        "    \"est_ns\": %llu,\n"
        "    \"est_ms\": %.3f\n"
        "  },\n"
        "  \"guest_residual\": {\n"
        "    \"ticks\": %llu,\n"
        "    \"ns\": %llu,\n"
        "    \"ms\": %.3f\n"
        "  },\n"
        "  \"top_hle\": [\n",
        (unsigned long long)ind_calls,
        (unsigned)(LIFT_DIAG_INDIRECT_SAMPLE_MASK + 1u),
        (unsigned long long)ind_scalls,
        (unsigned long long)ind_sticks,
        (unsigned long long)ind_est_ticks,
        (unsigned long long)ind_est_ns,
        (double)ind_est_ns / 1000000.0,
        (unsigned long long)guest_ticks,
        (unsigned long long)guest_ns,
        (double)guest_ns / 1000000.0);

    uint32_t top_hle[LIFT_DIAG_TOP_K];
    uint32_t top_hle_n = 0;
    lift_diag_select_top_hle(top_hle, &top_hle_n, 0);
    lift_diag_write_top_hle(&w, top_hle, top_hle_n, freq);

    lift_diag_writer_lit(&w, "  ],\n  \"top_hle_by_ticks\": [\n");
    uint32_t top_hle_ticks[LIFT_DIAG_TOP_K];
    uint32_t top_hle_ticks_n = 0;
    lift_diag_select_top_hle(top_hle_ticks, &top_hle_ticks_n, 1);
    lift_diag_write_top_hle(&w, top_hle_ticks, top_hle_ticks_n, freq);

    lift_diag_writer_lit(&w, "  ],\n  \"top_indirect\": [\n");

    uint32_t top_ind[LIFT_DIAG_TOP_K];
    uint32_t top_ind_n = 0;
    lift_diag_select_top_indirect(top_ind, &top_ind_n);
    for (uint32_t i = 0; i < top_ind_n; i++) {
        const LiftDiagIndirectEntry *e = &g_diag_main_cpu.indirect_tbl[top_ind[i]];
        uint64_t est_hits = lift_diag_scale_u64(e->sampled_hits, ind_calls, ind_scalls);
        lift_diag_writer_fmt(&w,
            "    {\"block\": \"0x%llx\", \"sampled_hits\": %llu, \"est_calls\": %llu}%s\n",
            (unsigned long long)e->block,
            (unsigned long long)e->sampled_hits,
            (unsigned long long)est_hits,
            (i + 1u < top_ind_n) ? "," : "");
    }

    lift_diag_writer_lit(&w, "  ]\n}\n");
    lift_diag_writer_flush(&w);
    if (!w.err) (void)fsync(fd);
    close(fd);

    if (!w.err && log_fn) {
        char line[320];
        snprintf(line, sizeof(line),
            "DIAG_MAIN_CPU tramo=%u win_ms=%.2f hle_ms=%.2f ind_ms=%.2f guest_ms=%.2f "
            "gnm_ms=%.2f sync_ms=%.2f mem_ms=%.2f io_ms=%.2f rest_ms=%.2f ind_calls=%llu",
            (unsigned)g_diag_main_cpu.tramo_marked,
            (double)window_ns / 1000000.0,
            (double)hle_ns / 1000000.0,
            (double)ind_est_ns / 1000000.0,
            (double)guest_ns / 1000000.0,
            (double)lift_diag_ticks_to_ns(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_GNM_SUBMIT].ticks, freq) / 1000000.0,
            (double)lift_diag_ticks_to_ns(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_SYNC_THREADS].ticks, freq) / 1000000.0,
            (double)lift_diag_ticks_to_ns(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_MEMORY].ticks, freq) / 1000000.0,
            (double)lift_diag_ticks_to_ns(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_AUDIO_PAD_FS].ticks, freq) / 1000000.0,
            (double)lift_diag_ticks_to_ns(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_REST].ticks, freq) / 1000000.0,
            (unsigned long long)ind_calls);
        log_fn(line);
    }

    return w.err ? -1 : 0;
}

#endif /* LIFT_DIAG_MAIN_CPU */
