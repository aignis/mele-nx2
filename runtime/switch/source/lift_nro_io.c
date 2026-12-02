/* Platform layer of runtime-lift.nro (Switch 2): everything the bare runtime gets from QEMU
 * semihosting and its timer IRQ, rewritten over libnx/libounce.  Nothing here edits runtime/bare.
 *
 *  nro_sh_call     : replaces libc_shims' `hlt #0xf000` (open/close/read/seek/size) with stdio on
 *                    sdmc:/me1/ME1/<path> (the dump's ME1 folder copied as-is) and emits the
 *                    LIFT_PHASE marks (localization, GlobalShaderCache-Orbis.bin).
 *  lift_diag_block : per-thread executed-block counter + last block (called from the indirect
 *                    dispatch of the lifted code, see bare_dispatch_guest.S in the Makefile).
 *  lift_gnm_submit_hook : first GNM submit mark (the gnm driver copy is patched by sed).
 *  lift_log_*      : one log, two sinks. Every printf/puts of the runtime (stdout/stderr devoptab)
 *                    is appended to a RAM ring, flushed to sdmc:/runtime-lift.log by the sampler
 *                    thread and written straight to the nxlink socket (TCP 28771) when attached.
 *  lift_sampler_*  : an OS thread that every second prints blocks/HLE/switch deltas per guest
 *                    thread so a freeze is visible (blocks_delta=0) without a debugger. */
#include <switch.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <sys/iosupport.h>
#include "lift_trace_ring.h"
#include "lift_trace_stats.h"

/* File-name stem of this build: runtime-lift, runtime-lift-s1 ... (set by the Makefile with -DLIFT_NAME). */
#ifndef LIFT_NAME
#define LIFT_NAME runtime-lift
#endif
#define LIFT_STR2(x) #x
#define LIFT_STR(x) LIFT_STR2(x)

extern int me1_current_slot(void);
extern unsigned lift_hle_calls, lift_thread_switches;
extern const char *lift_last_shim;

/* ---------------------------------------------------------------- log */
#define LOG_RING (512u * 1024u)
static char g_ring[LOG_RING];
static unsigned g_ring_len;
static volatile int g_ring_lock;
static volatile int g_flush_lock;
static int g_sd_fd = -1;
static unsigned long long g_dropped;
static const devoptab_t *g_orig_out, *g_orig_err;
static devoptab_t g_tee_out, g_tee_err;
static int g_nxlink_ok;
#ifdef LIFT_ARMLATE
static int g_armed_fd = -1;
static Mutex g_armed_lock;
extern uint64_t shim_args[38];
static void armed_write(const char *p, size_t n) {
    if (g_armed_fd < 0 || !p || !n) return;
    mutexLock(&g_armed_lock);
    while (n) { ssize_t w = write(g_armed_fd, p, n); if (w <= 0) break; p += w; n -= (size_t)w; }
    fsync(g_armed_fd);
    mutexUnlock(&g_armed_lock);
}
static void armed_start(uint64_t blocks) {
    if (g_armed_fd >= 0) return;
    mutexInit(&g_armed_lock);
    g_armed_fd = open("sdmc:/" LIFT_STR(LIFT_NAME) ".armed.txt", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (g_armed_fd < 0) { printf("LIFT_ARMLATE_OPEN_FAIL errno=%d\n", errno); return; }
    char b[120];
    int n = snprintf(b, sizeof b, "ARMED main_blocks=%llu tick=%llu\n", (unsigned long long)blocks, (unsigned long long)armGetSystemTick());
    if (n > 0) armed_write(b, (size_t)n);
}
#endif

static void ring_lock(void) { while (__atomic_test_and_set(&g_ring_lock, __ATOMIC_ACQUIRE)) svcSleepThread(1000); }
static void ring_unlock(void) { __atomic_clear(&g_ring_lock, __ATOMIC_RELEASE); }
static void flush_lock(void) { while (__atomic_test_and_set(&g_flush_lock, __ATOMIC_ACQUIRE)) svcSleepThread(1000); }
static void flush_unlock(void) { __atomic_clear(&g_flush_lock, __ATOMIC_RELEASE); }
static unsigned long long ring_dropped(void) {
    ring_lock(); unsigned long long n = g_dropped; ring_unlock(); return n;
}

/* Raw SD log fd for crash_report.c (-1 until lift_log_open_sd succeeded). */
int lift_log_fd(void) { ring_lock(); int fd = g_sd_fd; ring_unlock(); return fd; }

void lift_log_flush(void) {
    static char tmp[LOG_RING];
    unsigned n;
    int fd;
    flush_lock();
    ring_lock();
    n = g_ring_len;
    fd = g_sd_fd;
    if (fd < 0) { ring_unlock(); flush_unlock(); return; } /* keep buffering until the SD is open */
    memcpy(tmp, g_ring, n);
    g_ring_len = 0;
    ring_unlock();
    if (n) { ssize_t w = write(fd, tmp, n); (void)w; fsync(fd); }
    flush_unlock();
}

extern void overlay_log_append(const char *, size_t) __attribute__((weak));
static void ring_append(const char *p, size_t n) {
    if (overlay_log_append) overlay_log_append(p, n);
    ring_lock();
    if (g_ring_len + n > LOG_RING) {                      /* SD not ready or too slow: drop, but say so */
        g_dropped += n;
    } else { memcpy(g_ring + g_ring_len, p, n); g_ring_len += (unsigned)n; }
    ring_unlock();
}

static ssize_t tee_write(struct _reent *r, void *fd, const char *p, size_t n) {
    ring_append(p, n);
#ifdef LIFT_ARMLATE
    armed_write(p, n);
#endif
    const devoptab_t *o = g_orig_out;
    return (o && o->write_r) ? o->write_r(r, fd, p, n) : (ssize_t)n;
}

/* Append one tag to sdmc:/runtime-lift.partial, open+close per mark (same technique as the probe's
 * probe_mark, which works in userAppInit: libounce already has sdmc: mounted before main), and
 * mirror it to svcOutputDebugString.  Returns 1 if the SD write worked. */
int lift_early_mark(const char *tag) {
    svcOutputDebugString(tag, strlen(tag));
    FILE *f = fopen("sdmc:/" LIFT_STR(LIFT_NAME) ".partial", "a");
    if (!f) return 0;
    int ok = fprintf(f, "%s\n", tag) >= 0;
    if (fflush(f) != 0) ok = 0;
    if (fclose(f) != 0) ok = 0;
    return ok;
}

/* SD first (works without a PC).  sdmc: is normally mounted by libounce before main, so a failing
 * fsdevMountSdmc must NOT be treated as fatal: open first, mount only if the open fails, and fall
 * back to /switch/ in case the root is the problem.  Failures are reported with errno / Result. */
void lift_log_open_sd(const char *path) {
    char m[96];
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (fd < 0) {
        int e = errno;
        Result rc = fsdevMountSdmc();
        snprintf(m, sizeof m, "LIFT_SD_OPEN_FAIL errno=%d mount_rc=0x%x", e, (unsigned)rc);
        lift_early_mark(m);
        fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0666);
    }
    if (fd < 0) {
        int e = errno;
        snprintf(m, sizeof m, "LIFT_SD_OPEN_FAIL2 errno=%d, trying sdmc:/switch/", e);
        lift_early_mark(m);
        fd = open("sdmc:/switch/" LIFT_STR(LIFT_NAME) ".log", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    }
    if (fd >= 0) { ring_lock(); g_sd_fd = fd; ring_unlock(); lift_log_flush(); lift_early_mark("LIFT_SD_LOG_OPEN"); }
    else lift_early_mark("LIFT_SD_LOG_FAIL (only .partial + debug string)");
}

int lift_log_attach_nxlink(void) {
    g_nxlink_ok = R_SUCCEEDED(nxlinkStdio()) ? 1 : 0;
    g_orig_out = devoptab_list[STD_OUT];
    g_orig_err = devoptab_list[STD_ERR];
    if (g_orig_out) { g_tee_out = *g_orig_out; g_tee_out.write_r = tee_write; devoptab_list[STD_OUT] = &g_tee_out; }
    if (g_orig_err) { g_tee_err = *g_orig_err; g_tee_err.write_r = tee_write; devoptab_list[STD_ERR] = &g_tee_err; }
    setvbuf(stdout, NULL, _IONBF, 0);                     /* unbuffered: every line reaches the ring at once */
    setvbuf(stderr, NULL, _IONBF, 0);
    return g_nxlink_ok;
}

/* Marks emitted before the SD/nxlink sinks exist (userAppInit, first line of main). */
void lift_log_early(const char *s) { ring_append(s, strlen(s)); ring_append("\n", 1); lift_log_flush(); if (lift_log_fd() < 0) lift_early_mark(s); }

void lift_log_line(const char *s) { printf("%s\n", s); fflush(stdout); }

/* ---------------------------------------------------------------- phases */
static unsigned g_phase_bits;
static void phase(unsigned bit, const char *name, const char *detail) {
    if (g_phase_bits & bit) return;
    g_phase_bits |= bit;
    printf("LIFT_PHASE %s %s\n", name, detail ? detail : "");
    fflush(stdout);
}

void lift_gnm_submit_hook(uint64_t n) {
    if (n == 1) phase(8, "GNM_FIRST_SUBMIT", NULL);
}

/* ------------------------------------------------------- semihosting -> stdio */
extern FILE *lift_fopen_rb_nodir(const char *path, int *is_dir);
static int g_selfcheck;
#define NRO_MAXF 64
static FILE *g_files[NRO_MAXF];
static unsigned g_open_logged;

static int64_t alloc_fd(FILE *f) {
    for (int i = 1; i < NRO_MAXF; i++) if (!g_files[i]) { g_files[i] = f; return i; }
    return -1;
}
static FILE *get_fd(uint64_t fd) { return (fd > 0 && fd < NRO_MAXF) ? g_files[fd] : NULL; }

/* Same contract as the QEMU/host path: op 1 open, 2 close, 6 read (returns bytes NOT read),
 * 0x0a seek, 0x0c length, anything else fails (0x15 command line: no debug switches). */
int64_t nro_sh_call(uint64_t op, uint64_t *block) {
    switch (op) {
    case 0x01: {
        const char *path = (const char *)(uintptr_t)block[0];
        if (!g_selfcheck) {
            phase(1, "FIRST_FILE_OPEN", path);
            if (path && (strstr(path, "Coalesced_INT") || strstr(path, "/Localization") || strstr(path, "Loc_INT") ||
                         strstr(path, "_INT.")))
                phase(2, "LOCALIZATION", path);
            if (path && strstr(path, "GlobalShaderCache-Orbis.bin")) phase(4, "GLOBALSHADERCACHE", path);
        }
        /* PS4 FIOS cannot open a directory as a file (/app0/ included): reject it, like bare's fios_open_path /
         * fios_size_of do with runtime/host/host_libc_patch.sed (-1 -> FIOS_E_BAD_PATH / ENOENT). */
        int is_dir = 0;
        FILE *f = path ? lift_fopen_rb_nodir(path, &is_dir) : NULL;
        int64_t fd = f ? alloc_fd(f) : -1;
        if (f && fd < 0) { fclose(f); }
        if (g_selfcheck) { if (fd > 0) { fclose(g_files[fd]); g_files[fd] = NULL; } return is_dir ? -1 : (fd >= 0 ? 0 : -2); }
        if (g_open_logged < 400 || is_dir) {
            g_open_logged++;
            printf("LIFT_FILE open %s -> %lld%s\n", path ? path : "(null)", (long long)fd, is_dir ? " DIR_REJECTED" : "");
        }
        return fd;
    }
    case 0x02: { FILE *f = get_fd(block[0]); if (!f) return -1; fclose(f); g_files[block[0]] = NULL; return 0; }
    case 0x06: {
        FILE *f = get_fd(block[0]);
        if (!f) return -1;
        size_t got = fread((void *)(uintptr_t)block[1], 1, (size_t)block[2], f);
        return (int64_t)(block[2] - got);
    }
    case 0x0a: { FILE *f = get_fd(block[0]); return (f && fseek(f, (long)block[1], SEEK_SET) == 0) ? 0 : -1; }
    case 0x0c: {
        FILE *f = get_fd(block[0]);
        if (!f) return -1;
        long cur = ftell(f);
        if (fseek(f, 0, SEEK_END)) return -1;
        long n = ftell(f);
        fseek(f, cur, SEEK_SET);
        return n;
    }
    default: return -1;
    }
}


/* ---------------------------------------------------------------- guest trace (crash breadcrumbs)
 * The default path keeps only the newest 4096 records in RAM and snapshots them every two seconds.
 * TRACE_FULL=1 restores the unbounded fd trace for lab runs; it is intentionally off for console runs. */
#ifndef LIFT_TRACE_FULL
#define LIFT_TRACE_FULL 0
#endif
#ifndef LIFT_TRACE_RING
#define LIFT_TRACE_RING 1
#endif
#define TRACE_RING_COUNT 4096u
#define TRACE_RECORD_SIZE 384u
#if LIFT_TRACE_RING
static LiftTraceRecord g_trace_ring[TRACE_RING_COUNT];
#endif
#if LIFT_TRACE_FULL
static int g_trace_fd = -1;
#endif
#if LIFT_TRACE_RING
static Mutex g_trace_lock;
static int g_trace_lock_ready;
static void trace_ring_lock(void *context) {
    if (g_trace_lock_ready) mutexLock((Mutex *)context);
}
static void trace_ring_unlock(void *context) {
    if (g_trace_lock_ready) mutexUnlock((Mutex *)context);
}
static LiftTraceRing g_trace_ring_state = {
    g_trace_ring, TRACE_RING_COUNT, 0, trace_ring_lock, trace_ring_unlock, &g_trace_lock
};
#endif
static Mutex g_trace_stats_lock;
static LiftTraceStats g_trace_stats;
static void trace_stats_lock(void *context) { mutexLock((Mutex *)context); }
static void trace_stats_unlock(void *context) { mutexUnlock((Mutex *)context); }

static int trace_is_noisy(const char *name) {
    static const char *const names[] = { "sinf", "strlen", "strcpy", "wcslen", "scePthreadMutexLock",
        "scePthreadMutexUnlock", "scePthreadGetthreadid" };
    for (unsigned i = 0; i < sizeof(names) / sizeof(names[0]); i++) if (name && strcmp(name, names[i]) == 0) return 1;
    return 0;
}
static void trace_count_name(const char *name) {
    lift_trace_stats_add(&g_trace_stats, name, trace_stats_lock, trace_stats_unlock, &g_trace_stats_lock);
}
void lift_trace_open(void) {
    mutexInit(&g_trace_stats_lock);
#if LIFT_TRACE_RING
    mutexInit(&g_trace_lock);
    g_trace_lock_ready = 1;
#endif
#if LIFT_TRACE_FULL
    g_trace_fd = open("sdmc:/" LIFT_STR(LIFT_NAME) ".trace", O_WRONLY | O_CREAT | O_TRUNC, 0666);
#endif
}
static void trace_write_full(uint64_t seq, const char *line, size_t len, void *context) {
    (void)context;
#if LIFT_TRACE_FULL
    if (g_trace_fd >= 0) { ssize_t w = write(g_trace_fd, line, len); (void)w; if ((seq & 63u) == 63u) fsync(g_trace_fd); }
#else
    (void)seq; (void)line; (void)len;
#endif
}
static void trace_record(const char *line, size_t len) {
#ifdef LIFT_ARMLATE
    armed_write(line, len);
#endif
#if !LIFT_TRACE_RING
    (void)line; (void)len;
    return;
#else
    if (!line || !len) return;
    lift_trace_ring_push(&g_trace_ring_state, line, len, trace_write_full, NULL);
#endif
}
#ifdef LIFT_NOLOG
static void nolog_hle_check(void);
#endif
void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b) {
#ifdef LIFT_NOLOG
    nolog_hle_check();
    /* Guest termination imports have no HLE of their own: record them at once. */
    if (kind && name && strcmp(kind, "HLE") == 0 &&
        (!strcmp(name, "abort") || !strcmp(name, "exit") || !strcmp(name, "__stack_chk_fail"))) {
        printf("LIFT_GUEST_TERMINATE %s site=0x%llx arg0=0x%llx\n", name, (unsigned long long)a,
               (unsigned long long)b);
        lift_log_flush();
    }
#endif
    if (kind && strcmp(kind, "HLE") == 0) trace_count_name(name);
#ifdef LIFT_ARMLATE
    if (g_armed_fd >= 0 && kind && !strcmp(kind, "HLE")) {
        char entry[TRACE_RECORD_SIZE];
        int n = snprintf(entry, sizeof entry, "tick=%llu HLE %s site=0x%llx rdi=0x%llx rsi=0x%llx rdx=0x%llx\n", (unsigned long long)armGetSystemTick(), name ? name : "-", (unsigned long long)a, (unsigned long long)shim_args[5], (unsigned long long)shim_args[4], (unsigned long long)shim_args[3]);
        if (n > 0) trace_record(entry, (size_t)(n < (int)sizeof entry ? n : (int)sizeof entry - 1));
        return;
    }
    if (g_armed_fd < 0 && trace_is_noisy(name)) return;
#else
    if (trace_is_noisy(name)) return;
#endif
    char buf[TRACE_RECORD_SIZE];
    int l = snprintf(buf, sizeof buf, "tick=%llu %s %s 0x%llx 0x%llx\n", (unsigned long long)armGetSystemTick(),
                     kind, name ? name : "-", (unsigned long long)a, (unsigned long long)b);
    if (l > 0) trace_record(buf, (size_t)l);
}
void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
#ifdef LIFT_ARMLATE
    if (g_armed_fd < 0 && trace_is_noisy(name)) return;
#else
    if (trace_is_noisy(name)) return;
#endif
    char buf[TRACE_RECORD_SIZE];
    int l = snprintf(buf, sizeof buf, "tick=%llu HLE_RET %s site=0x%llx rdi=0x%llx rsi=0x%llx rdx=0x%llx ret=0x%llx\n",
                     (unsigned long long)armGetSystemTick(), name ? name : "-", (unsigned long long)site,
                     (unsigned long long)a[5], (unsigned long long)a[4], (unsigned long long)a[3], (unsigned long long)ret);
    if (l > 0) trace_record(buf, (size_t)l);
}
static void trace_write_tail(const LiftTraceRecord *record, void *context) {
    int fd = *(int *)context;
    ssize_t w = write(fd, record->text, strlen(record->text)); (void)w;
}
void lift_trace_tail_flush(void) {
#if !LIFT_TRACE_RING
    return;
#else
    int fd = open("sdmc:/" LIFT_STR(LIFT_NAME) ".trace.tail", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (fd < 0) return;
    lift_trace_ring_visit(&g_trace_ring_state, trace_write_tail, &fd);
    fsync(fd); close(fd);
#endif
}

/* ------------------------------------------------------ per-thread block counters */
#define DIAG_SLOTS 64              /* index = me1_current_slot() + 1 (0 = main fiber) */
static uint64_t g_blocks[DIAG_SLOTS], g_last_block[DIAG_SLOTS];
static unsigned g_trace_hle_seen;
extern void lift_quota_tick(void);
extern unsigned long long lift_quota_yields;
#ifdef LIFT_NOLOG
/* runtime-lift-c42-nolog: no sampler thread and no trace ring.  The guest thread itself writes a
 * short crumb (and flushes the RAM log to sdmc:/<name>.log with fsync) every LIFT_NOLOG_BLOCKS
 * indirect dispatches or LIFT_NOLOG_HLE HLE calls, so the run keeps nearly full speed and the
 * last crumb on the SD bounds the death point. */
#ifndef LIFT_NOLOG_BLOCKS
#define LIFT_NOLOG_BLOCKS 10000u
#endif
#ifndef LIFT_NOLOG_HLE
#define LIFT_NOLOG_HLE 50000u
#endif
static uint64_t g_nolog_blocks;
static unsigned g_nolog_hle, g_nolog_n;
static void nolog_crumb(const char *why, uint64_t block) {
    g_nolog_hle = lift_hle_calls;
    printf("LIFT_CRUMB n=%u why=%s blocks=%llu hle=%u last=0x%llx shim=%s slot=%d sp=0x%llx tick=%llu qy=%llu\n",
           ++g_nolog_n, why, (unsigned long long)g_nolog_blocks, lift_hle_calls, (unsigned long long)block,
           lift_last_shim ? lift_last_shim : "-", me1_current_slot(),
           (unsigned long long)(uintptr_t)__builtin_frame_address(0), (unsigned long long)armGetSystemTick(), lift_quota_yields);
    lift_log_flush();
}
static void nolog_hle_check(void) {
#ifndef LIFT_ARMLATE
    if (lift_hle_calls - g_nolog_hle >= LIFT_NOLOG_HLE) nolog_crumb("hle", 0);
#endif
}
#endif
void lift_diag_block(uint64_t block) {
    int s = me1_current_slot() + 1;
    if (s < 0 || s >= DIAG_SLOTS) s = DIAG_SLOTS - 1;
    __atomic_add_fetch(&g_blocks[s], 1, __ATOMIC_RELAXED);
    __atomic_store_n(&g_last_block[s], block, __ATOMIC_RELAXED);
#ifdef LIFT_ARMLATE
    if (s == 0 && __atomic_load_n(&g_blocks[0], __ATOMIC_RELAXED) == 225000) armed_start(g_blocks[0]);
#endif
#ifdef LIFT_NOLOG
    if (++g_nolog_blocks % LIFT_NOLOG_BLOCKS == 0) nolog_crumb("blk", block);
#ifndef LIFT_ARMLATE
    else if (lift_hle_calls - g_nolog_hle >= LIFT_NOLOG_HLE) nolog_crumb("hle", block);
#endif
#endif
    unsigned hle_now = __atomic_load_n(&lift_hle_calls, __ATOMIC_RELAXED);
    if (__atomic_exchange_n(&g_trace_hle_seen, hle_now, __ATOMIC_RELAXED) != hle_now) {
        lift_trace("BLK_AFTER_HLE", "guest", block, (uint64_t)s);
    } else {
        lift_trace("BLK", "indirect", block, (uint64_t)s);
    }
    lift_quota_tick();
}

/* ---------------------------------------------------------------- sampler thread */
static Thread g_sampler;
static volatile int g_sampler_run;
static uint64_t g_prev[DIAG_SLOTS];

static void sampler_main(void *arg) {
    (void)arg;
    unsigned sec = 0, same = 0;
    unsigned prev_hle = 0;
    while (__atomic_load_n(&g_sampler_run, __ATOMIC_RELAXED)) {
        svcSleepThread(1000000000ll);
        sec++;
        uint64_t blocks[DIAG_SLOTS], last_blocks[DIAG_SLOTS], total = 0;
        for (int i = 0; i < DIAG_SLOTS; i++) {
            blocks[i] = __atomic_load_n(&g_blocks[i], __ATOMIC_RELAXED);
            last_blocks[i] = __atomic_load_n(&g_last_block[i], __ATOMIC_RELAXED);
            total += blocks[i];
        }
        unsigned hle_now = __atomic_load_n(&lift_hle_calls, __ATOMIC_RELAXED);
        static uint64_t last_total;
        same = (total == last_total && hle_now == prev_hle) ? same + 1 : 0;
        last_total = total;
        printf("LIFT_SAMPLE sec=%u blocks=%llu hle=%u hle_rate=%u/s switches=%u last_shim=%s slot=%d%s\n", sec,
               (unsigned long long)total, hle_now, hle_now - prev_hle,
               __atomic_load_n(&lift_thread_switches, __ATOMIC_RELAXED),
               __atomic_load_n(&lift_last_shim, __ATOMIC_RELAXED) ? __atomic_load_n(&lift_last_shim, __ATOMIC_RELAXED) : "-",
               me1_current_slot(),
               same >= 3 ? " FROZEN_BLOCKS_UNCHANGED" : "");
        prev_hle = hle_now;
        if ((sec & 1u) == 0) {
            unsigned used[10] = {0};
            LiftTraceNameCount top[LIFT_TRACE_STATS_CAP];
            size_t top_n = lift_trace_stats_snapshot(&g_trace_stats, top, LIFT_TRACE_STATS_CAP,
                                                     trace_stats_lock, trace_stats_unlock,
                                                     &g_trace_stats_lock);
            printf("LIFT_HLE_TOP");
            for (unsigned rank = 0; rank < 10; rank++) {
                unsigned best = 0, bi = 0;
                for (unsigned i = 0; i < top_n; i++) {
                    int seen = 0; for (unsigned j = 0; j < rank; j++) if (used[j] == i + 1) seen = 1;
                    if (!seen && top[i].count > best) { best = top[i].count; bi = i + 1; }
                }
                if (!best) break;
                used[rank] = bi;
                printf(" %s=%u", top[bi - 1].name, best);
            }
            printf("\n");
            lift_trace_tail_flush();
        }
        for (int i = 0; i < DIAG_SLOTS; i++) {
            if (!blocks[i] && !g_prev[i]) continue;
            printf("LIFT_THREAD_SAMPLE slot=%d blocks=%llu delta=%llu last_block=0x%llx\n", i - 1,
                   (unsigned long long)blocks[i], (unsigned long long)(blocks[i] - g_prev[i]),
                   (unsigned long long)last_blocks[i]);
            g_prev[i] = blocks[i];
        }
        unsigned long long dropped = ring_dropped();
        if (dropped) printf("LIFT_LOG_DROPPED bytes=%llu\n", dropped);
        fflush(stdout);
        lift_log_flush();
    }
}

void lift_sampler_stop(void) {
    if (!__atomic_load_n(&g_sampler_run, __ATOMIC_RELAXED)) return;
    __atomic_store_n(&g_sampler_run, 0, __ATOMIC_RELAXED);
    threadWaitForExit(&g_sampler);
    threadClose(&g_sampler);
}

int lift_sampler_start(void) {
#ifdef LIFT_NOLOG
    printf("LIFT_NOLOG no sampler, no trace ring; crumbs every %u dispatches / %u HLE\n",
           LIFT_NOLOG_BLOCKS, LIFT_NOLOG_HLE);
    lift_log_flush();
    return 0;
#endif
    __atomic_store_n(&g_sampler_run, 1, __ATOMIC_RELAXED);
    if (R_FAILED(threadCreate(&g_sampler, sampler_main, NULL, NULL, 0x200000, 0x2C, -2))) return -1;
    return R_SUCCEEDED(threadStart(&g_sampler)) ? 0 : -2;
}

/* Demonstrates the directory rejection on the real SD (one LIFT_FIOS_SELFCHECK line each): the /app0/ root
 * (maps to sdmc:/me1/ME1/), the same without the trailing slash, and the image file.  Expected: -1 -1 and 0 (file ok). */
void lift_fios_selfcheck(void) {
    static const char *paths[] = { "sdmc:/me1/ME1/", "sdmc:/me1/ME1", "sdmc:/me1/", "sdmc:/me1/guest_image.bin" };
    g_selfcheck = 1;
    for (unsigned i = 0; i < sizeof paths / sizeof paths[0]; i++) {
        uint64_t blk[3] = { (uint64_t)(uintptr_t)paths[i], 1, strlen(paths[i]) };
        int64_t rc = nro_sh_call(0x01, blk);
        printf("LIFT_FIOS_SELFCHECK open %s -> %lld (%s)\n", paths[i], (long long)rc,
               rc == -1 ? "directory rejected" : rc == 0 ? "file opened" : "not found");
    }
    g_selfcheck = 0;
    fflush(stdout);
}
