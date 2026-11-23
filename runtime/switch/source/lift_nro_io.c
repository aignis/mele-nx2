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
#include "lift_diag.h"
#include "lift_hle_observer.h"
#include "lift_yield_probe.h"
#include "lift_yield_persist.h"
#ifdef LIFT_YIELD_PROBE
const volatile unsigned lift_yp_io_v2=2;
#endif
#ifdef LIFT_GUEST_TIMING
#include "lift_guest_timing.h"
#endif
#ifdef LIFT_JOB_MEMORY
#include "lift_job_memory.h"
#endif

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
#ifdef LIFT_GFX
static int g_diag_on;
int lift_diag_enabled(void) { return __atomic_load_n(&g_diag_on, __ATOMIC_RELAXED); }
#endif

static void ring_lock(void) { while (__atomic_test_and_set(&g_ring_lock, __ATOMIC_ACQUIRE)) svcSleepThread(1000); }
static void ring_unlock(void) { __atomic_clear(&g_ring_lock, __ATOMIC_RELEASE); }
static void flush_lock(void) { while (__atomic_test_and_set(&g_flush_lock, __ATOMIC_ACQUIRE)) svcSleepThread(1000); }
static void flush_unlock(void) { __atomic_clear(&g_flush_lock, __ATOMIC_RELEASE); }
static unsigned long long ring_dropped(void) {
    ring_lock(); unsigned long long n = g_dropped; ring_unlock(); return n;
}

/* Raw SD log fd for crash_report.c (-1 until lift_log_open_sd succeeded). */
int lift_log_fd(void) { ring_lock(); int fd = lift_diag_enabled() ? g_sd_fd : -1; ring_unlock(); return fd; }

void lift_log_flush(void) {
    if (!lift_diag_enabled()) return;
    static char tmp[LOG_RING];
    unsigned n;
    int fd;
    flush_lock();
    if (!lift_diag_enabled()) { flush_unlock(); return; }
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
    if (!lift_diag_enabled()) return;
    if (overlay_log_append) overlay_log_append(p, n);
    ring_lock();
    if (!lift_diag_enabled()) { ring_unlock(); return; }
    if (g_ring_len + n > LOG_RING) {                      /* SD not ready or too slow: drop, but say so */
        g_dropped += n;
    } else { memcpy(g_ring + g_ring_len, p, n); g_ring_len += (unsigned)n; }
    ring_unlock();
}

static ssize_t tee_write(struct _reent *r, void *fd, const char *p, size_t n) {
    if (!lift_diag_enabled()) return (ssize_t)n;
    ring_append(p, n);
    const devoptab_t *o = g_orig_out;
    return (o && o->write_r) ? o->write_r(r, fd, p, n) : (ssize_t)n;
}

static ssize_t tee_error(struct _reent *r, void *fd, const char *p, size_t n) {
    if (lift_diag_enabled()) ring_append(p, n);
    else {
        if (overlay_log_append) overlay_log_append(p, n);
        svcOutputDebugString(p, n);
    }
    return g_orig_err && g_orig_err->write_r ? g_orig_err->write_r(r, fd, p, n) : (ssize_t)n;
}

/* Append one tag to sdmc:/runtime-lift.partial, open+close per mark (same technique as the probe's
 * probe_mark, which works in userAppInit: libounce already has sdmc: mounted before main), and
 * mirror it to svcOutputDebugString.  Returns 1 if the SD write worked. */
static int write_partial_sink(const char *tag, int error) {
    if (error) fprintf(stderr, "%s\n", tag);
    else svcOutputDebugString(tag, strlen(tag));
    FILE *f = fopen("sdmc:/" LIFT_STR(LIFT_NAME) ".partial", "a");
    int ok = 0;
    if (f) {
        ok = fprintf(f, "%s\n", tag) >= 0;
        if (fflush(f) != 0) ok = 0;
        if (fclose(f) != 0) ok = 0;
    }
    return ok;
}

static int write_partial(const char *tag, int error) {
    if (!error && !lift_diag_enabled()) return 0;
#ifdef LIFT_GFX
    flush_lock();
    if (!error && !lift_diag_enabled()) { flush_unlock(); return 0; }
#endif
    int ok = write_partial_sink(tag, error);
#ifdef LIFT_GFX
    flush_unlock();
#endif
    return ok;
}

int lift_early_mark(const char *tag) { return write_partial(tag, 0); }
#ifdef LIFT_YIELD_PROBE
/* Existing partial/debug sink, one lock attempt; never wait for a writer. */
static int lift_early_mark_try(const char *tag,void *context) {
    (void)context;
    if (!lift_diag_enabled()) return 0;
#ifdef LIFT_GFX
    if (__atomic_test_and_set(&g_flush_lock, __ATOMIC_ACQUIRE)) return 0;
    if (!lift_diag_enabled()) { flush_unlock(); return 0; }
#endif
    int ok = write_partial_sink(tag, 0);
#ifdef LIFT_GFX
    flush_unlock();
#endif
    return ok;
}
#endif


#ifdef LIFT_GFX
/* The recent IME events rotate. The first backoff has its own slot for the
 * lifetime of the process. Copy under the lock and write outside it. */
enum { INCIDENT_EVENTS = 24 };
typedef struct {
    uint64_t a, b, c;
    uint32_t dialog, focus;
    enum LiftIncidentEvent kind;
} IncidentEvent;
typedef struct {
    uint64_t flip;
    const char *phase;  /* renderer phase literals have static lifetime */
    char cause[192];
} IncidentBackoff;
static IncidentEvent g_incident_events[INCIDENT_EVENTS];
static unsigned g_incident_next, g_incident_count;
static IncidentBackoff g_incident_backoff;
static LiftPm4Fault g_pm4_primary, g_pm4_fallback;
static int g_pm4_rearmed;
enum { PERF_WORKER_RECORDS = 128, PERF_PM4_RECORDS = 96, PERF_MOVIE_RECORDS = 32 };
typedef struct {
    uint64_t flip, wall_ns, cpu_ticks;
    uint32_t cpu_rc;
    int32_t result;
    enum LiftWorkerMark mark;
} WorkerMark;
static WorkerMark g_worker_marks[PERF_WORKER_RECORDS];
static LiftPm4Fault g_pm4_reservations[PERF_PM4_RECORDS];
static uint64_t g_worker_marks_written, g_pm4_reservations_written;
typedef struct { uint64_t flip; int gpu; } MovieRoute;
static MovieRoute g_movie_routes[PERF_MOVIE_RECORDS];
static uint64_t g_movie_routes_written, g_movie_gpu;
static uint64_t g_movie_reasons[LIFT_MOVIE_REASON_COUNT];
static uint64_t g_movie_first_flip, g_movie_first_detail;
static int32_t g_movie_first_result;
static int g_movie_first_seen;
static enum LiftMovieReason g_movie_first_reason;
static int g_movie_ps_seen;
static uint64_t g_movie_ps_flip;
static LiftMoviePsFingerprint g_movie_ps;

void lift_perf_movie_ps_hash(uint64_t flip, const LiftMoviePsFingerprint *ps) {
    ring_lock();
    if (!g_movie_ps_seen) {
        g_movie_ps_seen = 1;
        g_movie_ps_flip = flip;
        g_movie_ps = *ps;
    }
    ring_unlock();
}

void lift_perf_movie_route(uint64_t flip, int gpu) {
    ring_lock();
    g_movie_routes[g_movie_routes_written++ % PERF_MOVIE_RECORDS] = (MovieRoute){flip, gpu};
    g_movie_gpu += gpu != 0;
    ring_unlock();
}

void lift_perf_movie_reason(uint64_t flip, enum LiftMovieReason reason, uint64_t detail, int32_t result) {
    ring_lock();
    if (reason < 0 || reason >= LIFT_MOVIE_REASON_COUNT) reason = LIFT_MOVIE_INIT;
    ++g_movie_reasons[reason];
    if (reason != LIFT_MOVIE_GPU && !g_movie_first_seen) { g_movie_first_seen=1; g_movie_first_flip=flip; g_movie_first_reason=reason; g_movie_first_detail=detail; g_movie_first_result=result; }
    ring_unlock();
}

void lift_perf_worker_mark(uint64_t flip, enum LiftWorkerMark mark, int32_t result) {
    WorkerMark entry = {0};
    entry.wall_ns = armTicksToNs(armGetSystemTick());
    entry.cpu_rc = svcGetInfo(&entry.cpu_ticks, InfoType_ThreadTickCount, CUR_THREAD_HANDLE, TickCountInfo_Total);
    entry.flip = flip;
    entry.mark = mark;
    entry.result = result;
    ring_lock();
    g_worker_marks[g_worker_marks_written++ % PERF_WORKER_RECORDS] = entry;
    ring_unlock();
}

void lift_perf_pm4_sample(LiftPm4Fault *allocation) {
    /* Only the synchronous GFX worker samples PM4. Recheck its process limit
     * on each flip and read usage immediately before each large allocation. */
    static uint64_t sampled_flip, total;
    static uint32_t total_rc;
    if (sampled_flip != allocation->flip) {
        sampled_flip = allocation->flip;
        total_rc = svcGetInfo(&total, InfoType_TotalMemorySize, CUR_PROCESS_HANDLE, 0);
    }
    uint64_t used = 0;
    LiftPm4Memory *m = &allocation->memory;
    m->used_rc = svcGetInfo(&used, InfoType_UsedMemorySize, CUR_PROCESS_HANDLE, 0);
    m->total_rc = total_rc;
    m->free_bytes = !total_rc && !m->used_rc && total >= used ? total - used : 0;
    m->wall_ns = armTicksToNs(armGetSystemTick());
    m->sampled = 1;
    ring_lock();
    g_pm4_reservations[g_pm4_reservations_written++ % PERF_PM4_RECORDS] = *allocation;
    ring_unlock();
}

static char *pm4_text(char *out, const char *text) {
    size_t n = strlen(text);
    memcpy(out, text, n);
    return out + n;
}

static char *pm4_number(char *out, const char *label, uint64_t value, unsigned base) {
    char digits[20];
    unsigned count = 0;
    do {
        digits[count++] = "0123456789abcdef"[value % base];
        value /= base;
    } while (value);
    out = pm4_text(out, label);
    while (count) *out++ = digits[--count];
    return out;
}

enum { PM4_LINE_SIZE = 416 };
/* Fixed strings and at most 20 digits per field. Keep this path independent
 * of stdio and the filesystem so a failed allocator cannot hide the warning. */
static size_t format_pm4(char out[PM4_LINE_SIZE], const char *prefix, const LiftPm4Fault *f) {
    static const char *const paths[] = {"classify", "primary", "fallback"};
    static const char *const ops[] = {
        "dcb_bytes", "dcb_dwords", "packet_body", "opcode_insert",
        "color_target_insert", "vs_insert", "ps_insert", "cs_insert",
        "draw_grow", "dispatch_grow", "draw_snapshot", "dispatch_snapshot", "draw_reg_pages", "dispatch_reg_pages"
    };
    char *p = pm4_text(out, prefix);
    p = pm4_text(p, " path=");
    p = pm4_text(p, paths[f->path]);
    p = pm4_text(p, " operation=");
    p = pm4_text(p, ops[f->operation]);
    p = pm4_number(p, " flip=", f->flip, 10);
    p = pm4_number(p, " dcb=0x", f->dcb, 16);
    p = pm4_number(p, " offset_dw=", f->offset_dw, 10);
    p = pm4_number(p, " opcode=0x", f->opcode, 16);
    p = pm4_number(p, " bytes=", f->bytes, 10);
    p = pm4_number(p, " size=", f->size, 10);
    p = pm4_number(p, " capacity=", f->capacity, 10);
    if (f->memory.sampled) {
        p = pm4_number(p, " reserve_ns=", f->memory.wall_ns, 10);
        p = pm4_number(p, " process_free=", f->memory.free_bytes, 10);
        p = pm4_number(p, " total_rc=0x", f->memory.total_rc, 16);
        p = pm4_number(p, " used_rc=0x", f->memory.used_rc, 16);
    }
    *p = 0;
    return (size_t)(p - out);
}

void lift_incident_pm4_rearm(void) {
    __atomic_store_n(&g_pm4_rearmed, 1, __ATOMIC_RELAXED);
}

void lift_incident_pm4_record(const LiftPm4Fault *fault) {
    ring_lock();
    if (__atomic_exchange_n(&g_pm4_rearmed, 0, __ATOMIC_RELAXED)) {
        g_pm4_primary.flip = 0;
        g_pm4_fallback.flip = 0;
    }
    LiftPm4Fault *first = fault->path == LIFT_PM4_FALLBACK ? &g_pm4_fallback : &g_pm4_primary;
    if (first->flip) { ring_unlock(); return; }
    *first = *fault;
    ring_unlock();

    char line[PM4_LINE_SIZE];
    size_t used = format_pm4(line, "LIFT_INCIDENT PM4_ALLOC", fault);
    line[used++] = '\n';
    svcOutputDebugString(line, used);
    if (overlay_log_append) overlay_log_append(line, used);
}

void lift_incident_note(enum LiftIncidentEvent event, uint32_t dialog, uint64_t a,
                        uint64_t b, uint64_t c) {
    uint32_t focus = event == LIFT_IME_PAD ? appletGetFocusState() : 0;
    ring_lock();
    g_incident_events[g_incident_next] = (IncidentEvent){a, b, c, dialog, focus, event};
    g_incident_next = (g_incident_next + 1) % INCIDENT_EVENTS;
    if (g_incident_count < INCIDENT_EVENTS) ++g_incident_count;
    ring_unlock();
}

static int format_backoff(char *out, size_t size, const IncidentBackoff *e) {
    return snprintf(out, size, "LIFT_INCIDENT first_backoff flip=%llu phase=%s cause=%s",
                    (unsigned long long)e->flip, e->phase, e->cause);
}

void lift_incident_backoff(uint64_t flip, const char *phase, const char *cause) {
    ring_lock();
    if (g_incident_backoff.flip) { ring_unlock(); return; }
    g_incident_backoff.flip = flip;
    g_incident_backoff.phase = phase;
    size_t i = 0;
    while (i + 1 < sizeof g_incident_backoff.cause && cause[i]) {
        g_incident_backoff.cause[i] = cause[i] == '\n' || cause[i] == '\r' ? ' ' : cause[i];
        ++i;
    }
    g_incident_backoff.cause[i] = 0;
    ring_unlock();
    char line[320];
    format_backoff(line, sizeof line, &g_incident_backoff);
    write_partial(line, 1);
}

static int format_ime(char *out, size_t size, const IncidentEvent *e) {
    const unsigned long long a = e->a, b = e->b, c = e->c;
    switch (e->kind) {
    case LIFT_IME_CLOSE_BEGIN:
        return snprintf(out, size, "IME dialog=%u close_begin decision=%llu", e->dialog, a);
    case LIFT_IME_CLOSE_END:
        return snprintf(out, size, "IME dialog=%u close_end decision=%llu rc=0x%llx", e->dialog, a, b);
    case LIFT_IME_FINISH:
        return snprintf(out, size, "IME dialog=%u finish endstatus=%llu native=%llu", e->dialog, a, b);
    case LIFT_IME_TERM:
        return snprintf(out, size, "IME dialog=%u term rc=0x%llx", e->dialog, a);
    case LIFT_IME_PAD:
        return snprintf(out, size, "IME dialog=%u pad after=%llu raw=0x%llx delivered=0x%llx connected=%llu focus_cached=%u",
                        e->dialog, a & 3, b, c, a >> 2, e->focus);
    case LIFT_IME_FLIP:
        return snprintf(out, size, "IME dialog=%u flip=%llu after=%llu", e->dialog, a, b);
    case LIFT_IME_SINK: {
        static const char *const result[] = {"no_sink", "stopped", "backoff", "thread_error", "dropped", "failed", "ok"};
        return snprintf(out, size, "IME dialog=%u flip=%llu sink=%s", e->dialog, a, result[b]);
    }
    }
    return 0;
}

void lift_incident_dump(void) {
    IncidentEvent events[INCIDENT_EVENTS];
    ring_lock();
    unsigned count = g_incident_count;
    unsigned oldest = (g_incident_next + INCIDENT_EVENTS - count) % INCIDENT_EVENTS;
    for (unsigned i = 0; i < count; ++i)
        events[i] = g_incident_events[(oldest + i) % INCIDENT_EVENTS];
    IncidentBackoff backoff = g_incident_backoff;
    LiftPm4Fault primary = g_pm4_primary, fallback = g_pm4_fallback;
    ring_unlock();
    if (!count && !backoff.flip && !primary.flip && !fallback.flip) return;
    char snapshot[320 + 2 * PM4_LINE_SIZE + INCIDENT_EVENTS * 160];
    size_t used = 0;
    if (backoff.flip) {
        int n = format_backoff(snapshot, sizeof snapshot, &backoff);
        if (n > 0 && (size_t)n < sizeof snapshot) used = (size_t)n;
    }
    if (primary.flip) {
        if (used) snapshot[used++] = '\n';
        used += format_pm4(snapshot + used, "LIFT_INCIDENT PM4_ALLOC", &primary);
    }
    if (fallback.flip) {
        if (used) snapshot[used++] = '\n';
        used += format_pm4(snapshot + used, "LIFT_INCIDENT PM4_ALLOC", &fallback);
    }
    for (unsigned i = 0; i < count; ++i) {
        size_t previous = used;
        int n = snprintf(snapshot + used, sizeof snapshot - used, "%sLIFT_INCIDENT ", used ? "\n" : "");
        if (n < 0 || (size_t)n >= sizeof snapshot - used) {
            snapshot[previous] = 0;
            break;
        }
        used += (size_t)n;
        n = format_ime(snapshot + used, sizeof snapshot - used, &events[i]);
        if (n <= 0 || (size_t)n >= sizeof snapshot - used) {
            snapshot[previous] = 0;
            break;
        }
        used += (size_t)n;
    }
    if (used) write_partial(snapshot, 1);
}

static LiftUploadCounters g_upload_counters;
static LiftCacheCounters g_cache_counters;
void lift_perf_cache_counters(const LiftCacheCounters *counters) {
    ring_lock(); g_cache_counters = *counters; ring_unlock();
}

void lift_perf_upload_counters(const LiftUploadCounters *counters) {
    ring_lock();
    g_upload_counters = *counters;
    ring_unlock();
}

void lift_perf_dump(void) {
    LiftUploadCounters uploads;
    LiftCacheCounters caches;
    static const char *const marks[] = {"worker_begin", "acquire_begin", "acquire_end", "worker_end"};
    WorkerMark worker[PERF_WORKER_RECORDS];
    LiftPm4Fault allocations[PERF_PM4_RECORDS];
    MovieRoute movie[PERF_MOVIE_RECORDS];
    uint64_t movie_reasons[LIFT_MOVIE_REASON_COUNT], first_flip, first_detail;
    int32_t first_result; int first_seen; enum LiftMovieReason first_reason;
    int ps_seen;
    uint64_t ps_flip;
    LiftMoviePsFingerprint ps;
    ring_lock();
    uploads = g_upload_counters;
    caches = g_cache_counters;
    uint64_t worker_end = g_worker_marks_written, pm4_end = g_pm4_reservations_written;
    uint64_t movie_end = g_movie_routes_written, movie_gpu = g_movie_gpu;
    memcpy(movie_reasons, g_movie_reasons, sizeof movie_reasons);
    first_seen=g_movie_first_seen; first_flip=g_movie_first_flip; first_detail=g_movie_first_detail; first_result=g_movie_first_result; first_reason=g_movie_first_reason;
    ps_seen = g_movie_ps_seen;
    ps_flip = g_movie_ps_flip;
    ps = g_movie_ps;
    unsigned worker_count = worker_end < PERF_WORKER_RECORDS ? (unsigned)worker_end : PERF_WORKER_RECORDS;
    unsigned pm4_count = pm4_end < PERF_PM4_RECORDS ? (unsigned)pm4_end : PERF_PM4_RECORDS;
    unsigned movie_count = movie_end < PERF_MOVIE_RECORDS ? (unsigned)movie_end : PERF_MOVIE_RECORDS;
    for (unsigned i = 0; i < worker_count; ++i)
        worker[i] = g_worker_marks[(worker_end - worker_count + i) % PERF_WORKER_RECORDS];
    for (unsigned i = 0; i < pm4_count; ++i)
        allocations[i] = g_pm4_reservations[(pm4_end - pm4_count + i) % PERF_PM4_RECORDS];
    for (unsigned i = 0; i < movie_count; ++i)
        movie[i] = g_movie_routes[(movie_end - movie_count + i) % PERF_MOVIE_RECORDS];
    ring_unlock();
    static char snapshot[8192 + PERF_MOVIE_RECORDS * 96 + PERF_WORKER_RECORDS * 180 + PERF_PM4_RECORDS * PM4_LINE_SIZE + 1];
    char *out = snapshot;
    out = pm4_text(out, "LIFT_PERF UPLOAD_BATCH");
    out = pm4_number(out, " cuts=", uploads.cuts, 10);
    out = pm4_number(out, " retries=", uploads.retries, 10);
    out = pm4_number(out, " exhausted=", uploads.exhausted, 10);
    out = pm4_number(out, " oversized=", uploads.oversized, 10);
    out = pm4_number(out, " preparation_failures=", uploads.prep_failures, 10);
    out = pm4_number(out, " calls=", uploads.calls, 10);
    out = pm4_number(out, " bytes=", uploads.bytes, 10);
    *out++ = '\n';
    out = pm4_text(out, "LIFT_PERF SHADER_PACKAGE");
    out = pm4_number(out, " compiles=", caches.shader_compiles, 10);
    out = pm4_number(out, " hits=", caches.shader_hits, 10);
    out = pm4_number(out, " misses=", caches.shader_misses, 10);
    out = pm4_number(out, " entries=", caches.package_entries, 10);
    out = pm4_number(out, " strict=", caches.strict, 10);
    out = pm4_text(out, " target="); out = pm4_text(out, caches.target[0] ? caches.target : "none"); *out++ = '\n';
    static const char *const shader_reasons[6]={"code_absent","variant_incompatible","contract","blob","compile_failure","identity_read"};
    out=pm4_text(out,"LIFT_PERF SHADER_REQUEST_RAM");
    out=pm4_number(out," bytes=",caches.shader_request_bytes,10);
    out=pm4_number(out," limit_rejections=",caches.shader_request_limit_rejections,10);
    out=pm4_number(out," dump_errors=",caches.shader_request_dump_errors,10);
    out=pm4_number(out," negative_hits=",caches.shader_negative_hits,10);
    out=pm4_number(out," negative_invalidations=",caches.shader_negative_invalidations,10);*out++='\n';
    for(unsigned i=0;i<6;++i) {
        out=pm4_text(out,"LIFT_PERF SHADER_REASON name=");out=pm4_text(out,shader_reasons[i]);
        out=pm4_number(out," count=",caches.shader_reasons[i],10);
        out=pm4_number(out," first=",caches.shader_request_seen[i],10);
        out=pm4_number(out," complete=",caches.shader_request_complete[i],10);
        out=pm4_number(out," flip=",caches.shader_request_flip[i],10);
        out=pm4_number(out," registers=",caches.shader_request_regs[i],10);
        out=pm4_number(out," reads_ok=",caches.shader_request_reads_ok[i],10);
        out=pm4_number(out," reads_failed=",caches.shader_request_reads_failed[i],10);
        out=pm4_text(out," path=");out=pm4_text(out,caches.shader_request_path[i][0]?caches.shader_request_path[i]:"pending");*out++='\n';
    }
    out=pm4_text(out,"LIFT_PERF TEXTURE_CACHE");
    out=pm4_number(out," budget=",caches.texture_budget,10);
    out=pm4_number(out," resident=",caches.texture_resident,10);
    out=pm4_number(out," peak=",caches.texture_peak,10);
    out=pm4_number(out," hits=",caches.texture_hits,10);
    out=pm4_number(out," local_hits=",caches.texture_local_hits,10);
    out=pm4_number(out," uploads=",caches.texture_uploads,10);
    out=pm4_number(out," upload_bytes=",caches.texture_upload_bytes,10);
    out=pm4_number(out," waits=",caches.texture_waits,10);
    out=pm4_number(out," evictions=",caches.texture_evictions,10);
    out=pm4_number(out," jobs=",caches.texture_jobs,10);
    out=pm4_number(out," gpu_live=",caches.texture_gpu_live,10);
    out=pm4_number(out," gpu_peak=",caches.texture_gpu_peak,10);
    out=pm4_number(out," gpu_allocated=",caches.texture_gpu_allocated,10);
    out=pm4_number(out," gpu_freed=",caches.texture_gpu_freed,10);
    out=pm4_number(out," allocations=",caches.texture_allocations,10);
    out=pm4_number(out," frees=",caches.texture_frees,10);
    out=pm4_number(out," source_live=",caches.texture_source_live,10);

    *out++='\n';
    out=pm4_text(out,"LIFT_PERF WORK_TOTAL");
    out=pm4_number(out," jobs=",caches.work_jobs,10);
    out=pm4_number(out," failed=",caches.work_failed,10);
    out=pm4_number(out," last_flip=",caches.work_last_flip,10);
    out=pm4_number(out," wall_ns=",caches.work_wall_ns,10);
    out=pm4_number(out," cpu_ns=",caches.work_cpu_ns,10);
    out=pm4_number(out," cpu_invalid=",caches.work_cpu_invalid,10);
    *out++='\n';
    static const char* const phases[11]={"other","parse","shaders","hash","detile","resources","pipeline","commands","submit","wait","cleanup"};
    for(unsigned i=0;i<11;++i) {
        out=pm4_text(out,"LIFT_PERF WORK_PHASE name=");out=pm4_text(out,phases[i]);
        out=pm4_number(out," wall_ns=",caches.work_phase_wall[i],10);
        out=pm4_number(out," cpu_ns=",caches.work_phase_cpu[i],10);*out++='\n';
    }
    out = pm4_text(out, "LIFT_PERF PIPELINE_CACHE");
    out = pm4_number(out, " calls=", caches.pipeline_calls, 10);
    out = pm4_number(out, " hits=", caches.pipeline_hits, 10);
    out = pm4_number(out, " entries=", caches.pipeline_entries, 10);
    out = pm4_number(out, " host_live=", caches.host_live, 10);
    out = pm4_number(out, " host_peak=", caches.host_peak, 10);
    out = pm4_number(out, " create_ns=", caches.pipeline_ns, 10);
    out = pm4_number(out, " loaded=", caches.disk_loaded, 10);
    out = pm4_number(out, " saved=", caches.disk_saved, 10);
    out = pm4_number(out, " rejected=", caches.disk_rejected, 10);
    out = pm4_number(out, " io=", caches.disk_io, 10);
    out = pm4_number(out, " driver_retry=", caches.disk_retry, 10);
    out = pm4_text(out, " load="); out = pm4_text(out, caches.load_state[0] ? caches.load_state : "none");
    out = pm4_text(out, " save="); out = pm4_text(out, caches.save_state[0] ? caches.save_state : "none"); *out++ = '\n';
    if (movie_count) {
        out = pm4_text(out, "LIFT_PERF MOVIE_ROUTE_SUMMARY");
        out = pm4_number(out, " gpu=", movie_gpu, 10);
        out = pm4_number(out, " fallback=", movie_end - movie_gpu, 10);
        out = pm4_number(out, " last_flip=", movie[movie_count - 1].flip, 10);
        *out++ = '\n';
    }
    static const char *const movie_names[LIFT_MOVIE_REASON_COUNT] = {
        "gpu", "no_compute", "capability", "disabled", "draw", "ps_hash", "ps_resources", "bindings",
        "image", "cs_missing", "flatbuf", "sharp", "output", "init"
    };
    if (first_seen) {
        out = pm4_text(out, "LIFT_PERF MOVIE_FIRST reason="); out = pm4_text(out, movie_names[first_reason]);
        out = pm4_number(out, " flip=", first_flip, 10);
        out = pm4_number(out, " detail=0x", first_detail, 16);
        out = pm4_number(out, " result=0x", (uint32_t)first_result, 16); *out++='\n';
    }
    if (ps_seen) {
        out = pm4_text(out, "LIFT_PERF MOVIE_PS_HASH");
        out = pm4_number(out, " flip=", ps_flip, 10);
        out = pm4_number(out, " addr=0x", ps.address, 16);
        out = pm4_number(out, " gcn_bytes=", ps.gcn_bytes, 10);
        out = pm4_text(out, " gcn_sha256=");
        out = pm4_text(out, ps.gcn_sha256[0] ? ps.gcn_sha256 : "unavailable");
        out = pm4_number(out, " spirv_bytes=", ps.spirv_bytes, 10);
        out = pm4_text(out, " spirv_guard=");
        out = pm4_text(out, ps.spirv_guard);
        *out++ = '\n';
    }
    for (unsigned i=0; i<LIFT_MOVIE_REASON_COUNT; ++i) if (movie_reasons[i]) {
        out = pm4_text(out, "LIFT_PERF MOVIE_REASON name="); out = pm4_text(out, movie_names[i]);
        out = pm4_number(out, " count=", movie_reasons[i], 10); *out++='\n';
    }
    for (unsigned i = 0; i < movie_count; ++i) {
        out = pm4_text(out, "LIFT_PERF MOVIE_ROUTE");
        out = pm4_number(out, " flip=", movie[i].flip, 10);
        out = pm4_text(out, movie[i].gpu ? " route=gpu" : " route=fallback");
        *out++ = '\n';
    }
    for (unsigned i = 0; i < worker_count; ++i) {
        const WorkerMark *m = &worker[i];
        out = pm4_text(out, "LIFT_PERF ");
        out = pm4_text(out, marks[m->mark]);
        out = pm4_number(out, " flip=", m->flip, 10);
        out = pm4_number(out, " wall_ns=", m->wall_ns, 10);
        out = pm4_number(out, " cpu_ticks=", m->cpu_ticks, 10);
        out = pm4_number(out, " cpu_rc=0x", m->cpu_rc, 16);
        out = pm4_number(out, " result=0x", (uint32_t)m->result, 16);
        *out++ = '\n';
    }
    for (unsigned i = 0; i < pm4_count; ++i) {
        out += format_pm4(out, "LIFT_PERF PM4_RESERVE", &allocations[i]);
        *out++ = '\n';
    }
    if (out != snapshot) {
        out[-1] = 0;
        write_partial(snapshot, 1);
    }
#ifdef LIFT_JOB_MEMORY
    static char memory[LIFT_JOB_MEMORY_DUMP_SIZE];
    const size_t bytes = lift_job_memory_format(memory, sizeof memory);
    if (bytes) {
        memory[bytes - 1] = 0;
        write_partial(memory, 1);
    }
#endif
#ifdef LIFT_GUEST_TIMING
    static char timing[LIFT_GUEST_TIMING_DUMP_SIZE];
    const size_t timing_bytes = lift_guest_timing_format(timing, sizeof timing);
    if (timing_bytes) {
        timing[timing_bytes - 1] = 0;
        write_partial(timing, 1);
    }
#endif
}
#endif

/* SD first (works without a PC).  sdmc: is normally mounted by libounce before main, so a failing
 * fsdevMountSdmc must NOT be treated as fatal: open first, mount only if the open fails, and fall
 * back to /switch/ in case the root is the problem.  Failures are reported with errno / Result. */
void lift_log_open_sd(const char *path) {
    if (!lift_diag_enabled()) return;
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

#ifdef LIFT_GFX
void lift_diag_toggle(void) {
    if (lift_diag_enabled()) {
        printf("GFX_DIAG disabled\n");
        lift_log_flush();
        flush_lock();
        __atomic_store_n(&g_diag_on, 0, __ATOMIC_RELAXED);
        ring_lock();
        g_ring_len = 0;
        ring_unlock();
        flush_unlock();
        return;
    }
    __atomic_store_n(&g_diag_on, 1, __ATOMIC_RELAXED);
    if (g_sd_fd < 0) lift_log_open_sd("sdmc:/" LIFT_STR(LIFT_NAME) ".log");
    printf("GFX_DIAG enabled\n");
    extern void lift_gfx_log_config(void);
    lift_gfx_log_config();
    lift_incident_dump();
    lift_perf_dump();
}
#endif

int lift_log_attach_nxlink(void) {
    g_nxlink_ok = R_SUCCEEDED(nxlinkStdio()) ? 1 : 0;
    g_orig_out = devoptab_list[STD_OUT];
    g_orig_err = devoptab_list[STD_ERR];
    if (g_orig_out) { g_tee_out = *g_orig_out; g_tee_out.write_r = tee_write; devoptab_list[STD_OUT] = &g_tee_out; }
    if (g_orig_err) { g_tee_err = *g_orig_err; g_tee_err.write_r = tee_error; devoptab_list[STD_ERR] = &g_tee_err; }
    setvbuf(stdout, NULL, _IONBF, 0);                     /* unbuffered: every line reaches the ring at once */
    setvbuf(stderr, NULL, _IONBF, 0);
    return g_nxlink_ok;
}

/* Marks emitted before the SD/nxlink sinks exist (userAppInit, first line of main). */
void lift_log_early(const char *s) { if (!lift_diag_enabled()) return; ring_append(s, strlen(s)); ring_append("\n", 1); lift_log_flush(); if (lift_log_fd() < 0) lift_early_mark(s); }

void lift_log_line(const char *s) { if (!lift_diag_enabled()) return; printf("%s\n", s); fflush(stdout); }

/* ---------------------------------------------------------------- phases */
static unsigned g_phase_bits;
static void phase(unsigned bit, const char *name, const char *detail) {
    if (!lift_diag_enabled()) return;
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
        { extern void lift_perf_note_open(const char *); if (f) lift_perf_note_open(path); }
        if (g_selfcheck) { if (fd > 0) { fclose(g_files[fd]); g_files[fd] = NULL; } return is_dir ? -1 : (fd >= 0 ? 0 : -2); }
        if (lift_diag_enabled() && (g_open_logged < 400 || is_dir)) {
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
    if (!lift_diag_enabled()) return;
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
    if (g_trace_fd >= 0) { YP_ENTER_FRAME(trace_io,YP_IO); ssize_t w = write(g_trace_fd, line, len); (void)w; if ((seq & 63u) == 63u) fsync(g_trace_fd); YP_LEAVE_FRAME(trace_io); }
#else
    (void)seq; (void)line; (void)len;
#endif
}
static void trace_record(const char *line, size_t len) {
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
    if (lift_diag_enabled()) nolog_hle_check();
    /* Guest termination imports have no HLE of their own: record them at once. */
    if (kind && name && kind[0] == 'H' && (name[0] == 'a' || name[0] == 'e' || name[0] == '_') && strcmp(kind, "HLE") == 0 &&
        (!strcmp(name, "abort") || !strcmp(name, "exit") || !strcmp(name, "__stack_chk_fail"))) {
        YP_ENTER_FRAME(terminate_io,YP_IO);
        fprintf(stderr, "LIFT_GUEST_TERMINATE %s site=0x%llx arg0=0x%llx\n", name, (unsigned long long)a,
               (unsigned long long)b);
        lift_log_flush();
        YP_LEAVE_FRAME(terminate_io);
    }
#endif
#if defined(LIFT_NOLOG) && !LIFT_TRACE_RING
    /* perf1: with no ring and no sampler nothing consumes the per-call record or the name stats (LIFT_HLE_TOP);
     * building them (2 snprintf + a mutex + a strcmp walk per HLE and per indirect block) cost most of the
     * ~13 us per HLE measured on the console. */
    return;
#endif
    if (!lift_diag_enabled()) return;
    if (kind && strcmp(kind, "HLE") == 0) trace_count_name(name);
    if (trace_is_noisy(name)) return;
    char buf[TRACE_RECORD_SIZE];
    int l = snprintf(buf, sizeof buf, "tick=%llu %s %s 0x%llx 0x%llx\n", (unsigned long long)armGetSystemTick(),
                     kind, name ? name : "-", (unsigned long long)a, (unsigned long long)b);
    if (l > 0) trace_record(buf, (size_t)l);
}
void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
#if defined(LIFT_NOLOG) && !LIFT_TRACE_RING
    (void)name; (void)site; (void)a; (void)ret;
    return;
#endif
    if (trace_is_noisy(name)) return;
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
    if (!lift_diag_enabled()) return;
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

#if defined(LIFT_STALL_OBSERVER) && defined(LIFT_COMBINED_REVIEW) && defined(LIFT_GFX)
/* Passive UI sampler of already-published counters. Never read scheduler structs,
 * guest registers, or renderer pointers concurrently. A busy ring is reported,
 * not waited for. Counter loads are independent observations, not an atomic frame.
 * Enabled builds add bounded diagnostic work/IO; no zero-overhead claim. */
void lift_stall_observer_sample(uint32_t handle, const char *build) {
    static uint64_t seq;
#ifdef LIFT_YIELD_PROBE
    static uint64_t run; /* first sampled tick, not a kernel UUID */
#endif
    static unsigned previous_hle, previous_switches, previous_flips, flat;
    extern unsigned lift_review_submitflips(void);
    const unsigned hle = __atomic_load_n(&lift_hle_calls, __ATOMIC_RELAXED);
    const unsigned switches = __atomic_load_n(&lift_thread_switches, __ATOMIC_RELAXED);
    const unsigned flips = lift_review_submitflips();
    const int same = hle == previous_hle && switches == previous_switches && flips == previous_flips;
    previous_hle = hle; previous_switches = switches; previous_flips = flips;
    flat = same ? flat + 1 : 0;
    /* One baseline, then only flat-counter samples 3, 13, 23... UI heartbeats.
     * This is a cadence count, not a measured duration. */
    if (seq && (flat < 3 || (flat - 3) % 10 != 0)) return;
    char line[640];
    const uint64_t begin = armGetSystemTick();
    uint64_t ticks = 0;
    const Result rc = handle ? svcGetInfo(&ticks, InfoType_ThreadTickCount,
                                        (Handle)handle, TickCountInfo_Total) : (Result)~0u;
    uint64_t blocks[DIAG_SLOTS], last[DIAG_SLOTS], total = 0;
    for (unsigned i = 0; i < DIAG_SLOTS; ++i) {
        blocks[i] = __atomic_load_n(&g_blocks[i], __ATOMIC_RELAXED);
        last[i] = __atomic_load_n(&g_last_block[i], __ATOMIC_RELAXED);
        total += blocks[i];
    }
    WorkerMark worker = {0};
    uint64_t written = 0;
    const int busy = __atomic_test_and_set(&g_ring_lock, __ATOMIC_ACQUIRE);
    if (!busy) {
        written = g_worker_marks_written;
        if (written) worker = g_worker_marks[(written - 1) % PERF_WORKER_RECORDS];
        ring_unlock();
    }
#ifdef LIFT_YIELD_PROBE
    LiftYieldSnapshot yield_live,yield_fiber;
    LiftHleSnapshot yield_hle;
    const int yield_status=lift_yp_capture(&yield_live,&yield_fiber,&yield_hle);
    if (!seq) run=begin;
#endif
    const uint64_t end = armGetSystemTick();
    const uint64_t sample = ++seq;
    snprintf(line, sizeof line,
             "STALL_SAMPLE build=%s seq=%llu tick_begin=%llu tick_end=%llu tick_hz=%llu runtime_handle=0x%x cpu_rc=0x%x cpu_ticks=%llu blocks=%llu worker_valid=%u worker_busy=%u worker_seq=%llu worker_flip=%llu worker_mark=%u worker_wall_ns=%llu worker_result=%d",
             build, (unsigned long long)sample, (unsigned long long)begin,
             (unsigned long long)end, (unsigned long long)armGetSystemTickFreq(), handle, rc, (unsigned long long)ticks,
             (unsigned long long)total, !busy && written != 0, busy != 0,
             (unsigned long long)written, (unsigned long long)worker.flip,
             (unsigned)worker.mark, (unsigned long long)worker.wall_ns, worker.result);
    /* Snapshot completion and sink completion are different events. IO status is
     * included in a debug-string trailer; missing trailers are not a PASS. */
#ifdef LIFT_YIELD_PROBE
#define STALL_MARK(line) lift_early_mark_try(line,NULL)
#else
#define STALL_MARK(line) lift_early_mark(line)
#endif
    int io_ok = STALL_MARK(line);
#ifdef LIFT_YIELD_PROBE
    if (!lift_yp_persist_emit(build,run,sample,begin,end,yield_status,
            &yield_live,&yield_fiber,&yield_hle,lift_early_mark_try,NULL)) io_ok=0;
#endif
    for (unsigned i = 0; i < DIAG_SLOTS; ++i) {
        if (!blocks[i]) continue;
        snprintf(line, sizeof line,
                 "STALL_SLOT build=%s seq=%llu slot=%d blocks=%llu last_indirect=0x%llx",
                 build, (unsigned long long)sample, (int)i - 1,
                 (unsigned long long)blocks[i], (unsigned long long)last[i]);
        if (!STALL_MARK(line)) io_ok = 0;
    }
#ifdef LIFT_HLE_OBSERVER
    /* Different prefix: original STALL schemas and historical UNKNOWN remain intact.
     * Per-slot observations, not a globally atomic snapshot or current-PC claim. */
    for (int slot = -1; slot < LIFT_HLE_OBSERVER_SLOTS - 1; ++slot) {
        LiftHleSnapshot h;
        int status = lift_hle_observer_read(slot, &h);
        snprintf(line, sizeof line,
            "HLE_STATE build=%s seq=%llu slot=%d valid=%u busy=%u generation=%llu lifetime=%llu identity=0x%llx site=0x%llx depth=%llu route=%llu event=%llu event_identity=0x%llx event_site=0x%llx event_depth=%llu event_route=%llu",
            build, (unsigned long long)sample, slot, status == LIFT_HLE_VALID, status == LIFT_HLE_BUSY,
            (unsigned long long)h.generation, (unsigned long long)h.value.lifetime,
            (unsigned long long)h.value.identity, (unsigned long long)h.value.site,
            (unsigned long long)h.value.depth, (unsigned long long)h.value.route,
            (unsigned long long)h.value.event, (unsigned long long)h.value.event_identity,
            (unsigned long long)h.value.event_site, (unsigned long long)h.value.event_depth,
            (unsigned long long)h.value.event_route);
        if (!STALL_MARK(line)) io_ok = 0;
    }
#endif
    snprintf(line, sizeof line, "STALL_END build=%s seq=%llu io_ok=%u tick=%llu",
             build, (unsigned long long)sample, io_ok != 0,
             (unsigned long long)armGetSystemTick());
    /* The trailer's own write can fail: its absence means incomplete capture. */
    if (!STALL_MARK(line)) svcOutputDebugString(line, strlen(line));
#undef STALL_MARK
}
#endif
#ifdef LIFT_NOLOG
/* LIFT_NOLOG: no sampler thread and no trace ring. The guest thread itself writes a short crumb (and
 * flushes the RAM log to sdmc with fsync) every LIFT_NOLOG_BLOCKS indirect dispatches or LIFT_NOLOG_HLE
 * HLE calls, so the run keeps nearly full speed and the last crumb bounds the death point. */
#ifndef LIFT_NOLOG_BLOCKS
#define LIFT_NOLOG_BLOCKS 10000u
#endif
#ifndef LIFT_NOLOG_HLE
#define LIFT_NOLOG_HLE 50000u
#endif
static uint64_t g_nolog_blocks;
static unsigned g_nolog_hle, g_nolog_n;
static void nolog_crumb(const char *why, uint64_t block) {
    YP_ENTER_FRAME(crumb_probe,YP_CRUMB);
    g_nolog_hle = lift_hle_calls;
    YP_ENTER_FRAME(io_probe,YP_IO);
    printf("LIFT_CRUMB n=%u why=%s blocks=%llu hle=%u last=0x%llx shim=%s slot=%d sp=0x%llx tick=%llu\n",
           ++g_nolog_n, why, (unsigned long long)g_nolog_blocks, lift_hle_calls, (unsigned long long)block,
           lift_last_shim ? lift_last_shim : "-", me1_current_slot(),
           (unsigned long long)(uintptr_t)__builtin_frame_address(0), (unsigned long long)armGetSystemTick());
    lift_log_flush();
    YP_LEAVE_FRAME(io_probe);
    YP_LEAVE_FRAME(crumb_probe);
}
static void nolog_hle_check(void) {
    if (lift_hle_calls - g_nolog_hle >= LIFT_NOLOG_HLE) nolog_crumb("hle", 0);
}
#endif
extern void lift_quota_tick(void);
#ifdef LIFT_SHEPARD_TRACE
extern uint64_t me1_diag_block(uint64_t block);
#endif
void lift_diag_block(uint64_t block) {
    if (!lift_diag_enabled()) { lift_quota_tick(); return; }
    int s = me1_current_slot() + 1;
    if (s < 0 || s >= DIAG_SLOTS) s = DIAG_SLOTS - 1;
    __atomic_add_fetch(&g_blocks[s], 1, __ATOMIC_RELAXED);
    __atomic_store_n(&g_last_block[s], block, __ATOMIC_RELAXED);
#ifdef LIFT_NOLOG
    if (++g_nolog_blocks % LIFT_NOLOG_BLOCKS == 0) nolog_crumb("blk", block);
    else if (lift_hle_calls - g_nolog_hle >= LIFT_NOLOG_HLE) nolog_crumb("hle", block);
#endif
    unsigned hle_now = __atomic_load_n(&lift_hle_calls, __ATOMIC_RELAXED);
    if (__atomic_exchange_n(&g_trace_hle_seen, hle_now, __ATOMIC_RELAXED) != hle_now) {
        lift_trace("BLK_AFTER_HLE", "guest", block, (uint64_t)s);
    } else {
        lift_trace("BLK", "indirect", block, (uint64_t)s);
    }
#ifdef LIFT_SHEPARD_TRACE
    me1_diag_block(block);   /* samples the guest path, then ticks the quota */
#else
    lift_quota_tick();
#endif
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
        if (!lift_diag_enabled()) continue;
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
    LIFT_DIAG_PRINTF("LIFT_NOLOG no sampler, no trace ring; crumbs every %u dispatches / %u HLE\n",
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
        LIFT_DIAG_PRINTF("LIFT_FIOS_SELFCHECK open %s -> %lld (%s)\n", paths[i], (long long)rc,
               rc == -1 ? "directory rejected" : rc == 0 ? "file opened" : "not found");
    }
    g_selfcheck = 0;
    fflush(stdout);
}

/* Real pause for polling sleeps (sceKernelUsleep with a tiny argument): the guest thread would otherwise
 * spin a core at the same priority as the host main thread. Called from lift_dispatch.c (weak). */
void lift_usleep_pause(void) { svcSleepThread(100000ll); }
