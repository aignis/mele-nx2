/* SPDX-License-Identifier: MIT -- see lift_render_job.h. Valid C and C++. */
#include "lift_render_job.h"
#include "lift_diag.h"
#include "lift_sync.h"
#include <stdio.h>
#if (defined(ME1_HOST_BENCH) && defined(ME1_JOBDUMP)) || defined(ME1_SWITCH_JOBDUMP)
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#ifdef __SWITCH__
#include <switch.h>
#endif
#endif

#define LIFT_RENDER_MAX_SPANS 256u   /* streams per frame; generous (a UE3 frame submits a handful) */

static LiftMutex g_render_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_RENDER);
static LiftRenderSpan g_spans[LIFT_RENDER_MAX_SPANS];
static uint32_t g_span_count;
static uint32_t g_last_span_count;
static uint64_t g_dropped, g_flips;
static LiftRenderSink g_sink;
static void *g_sink_user;
static const uint8_t *g_guest;
static uint64_t g_guest_size;

unsigned lift_render_span_count(void) {
    lift_mutex_lock(&g_render_lock);
    unsigned n = g_span_count ? g_span_count : g_last_span_count;
    lift_mutex_unlock(&g_render_lock);
    return n;
}

#if (defined(ME1_HOST_BENCH) && defined(ME1_JOBDUMP)) || defined(ME1_SWITCH_JOBDUMP)
#define JOBDUMP_MAX_RANGES 16384u
#define JOBDUMP_SHADER_MAX_BYTES (512u << 10)
#define JOBDUMP_SHADER_FALLBACK_BYTES (128u << 10)
#define JOBDUMP_POINTER_BYTES 4096u
#define JOBDUMP_SRT_SCAN_BYTES 512u
#define JOBDUMP_CHUNK_BYTES (1u << 20)
#define JOBDUMP_LOG_STEP_BYTES (64ULL << 20)
#define JOBDUMP_MIN_FREE_BYTES (1ULL << 20)
#define JOBDUMP_MAX_BYTES (1536ULL << 20)
#define JOBDUMP_MAX_IB_SEEN 128u
#define JOBDUMP_SEEN_HASH_CAP 8192u
#define JOBDUMP_MAX_TEX_BYTES (64ULL << 20)
#define JOBDUMP_MAX_BUF_BYTES (64ULL << 20)
#define JOBDUMP_SH_REG_COUNT 0x300u
#define JOBDUMP_CTX_REG_COUNT 0x400u
typedef struct JobDumpRange { uint64_t addr, size; } JobDumpRange;
extern void lift_session_log_line(const char *line) __attribute__((weak));
extern void lift_terminal_record(const char *event, const void *payload, size_t length) __attribute__((weak));
extern int lift_capture_scene_check(unsigned pm4_spans, char *reason, size_t cap) __attribute__((weak));
#ifndef __SWITCH__
extern int lift_jobdump_query_memory(uintptr_t ptr, uint64_t *region_base,
                                     uint64_t *region_size, int *readable) __attribute__((weak));
extern int lift_jobdump_query_free_mem(uint64_t *total_out, uint64_t *used_out,
                                       uint64_t *free_out) __attribute__((weak));
extern int lift_jobdump_scene_available(char *reason, size_t cap) __attribute__((weak));
#endif
static void count_pm4(const uint8_t *guest, uint64_t size, uint64_t addr, uint64_t dwords, int depth,
                      uint32_t *pkts, uint32_t *draws, uint32_t *disp);

static int g_jobdump_status_lock = 0;
static int g_jobdump_state = 0;
static char g_jobdump_msg[128] = "idle";

static void jobdump_set_statusf(int state, const char *fmt, ...) {
    char msg[128];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    if (n < 0) msg[0] = '\0';
    while (__atomic_exchange_n(&g_jobdump_status_lock, 1, __ATOMIC_ACQUIRE)) {}
    g_jobdump_state = state;
    snprintf(g_jobdump_msg, sizeof(g_jobdump_msg), "%s", msg);
    __atomic_store_n(&g_jobdump_status_lock, 0, __ATOMIC_RELEASE);
}

int lift_jobdump_get_status(char *buf, size_t cap) {
    while (__atomic_exchange_n(&g_jobdump_status_lock, 1, __ATOMIC_ACQUIRE)) {}
    int state = g_jobdump_state;
    if (buf && cap > 0) snprintf(buf, cap, "%s", g_jobdump_msg);
    __atomic_store_n(&g_jobdump_status_lock, 0, __ATOMIC_RELEASE);
    return state;
}

static void jobdump_logf(const char *event, const char *fmt, ...) {
    char detail[256];
    va_list ap;
    va_start(ap, fmt);
    int dn = vsnprintf(detail, sizeof(detail), fmt, ap);
    va_end(ap);
    if (dn < 0) detail[0] = '\0';
    size_t dlen = strlen(detail);
    if (lift_terminal_record) lift_terminal_record(event, detail, dlen);
    if (lift_session_log_line) {
        char line[320];
        if (dlen > 0) snprintf(line, sizeof(line), "%s %s", event, detail);
        else snprintf(line, sizeof(line), "%s", event);
        lift_session_log_line(line);
    }
}

#ifndef ME1_SWITCH_JOBDUMP
/* ME1_JOBDUMP_FLIPS="2500,4000,4800" overrides the default selection (flips 1, 2, 3, 50, 300). */
extern unsigned me1_pad_edge_count __attribute__((weak));
/* ME1_JOBDUMP_PADEDGE=N: dump the flip N flips after each scripted-pad event (first read, every press/release). */
static int jobdump_pad_edge(uint64_t flip) {
    const char *n = getenv("ME1_JOBDUMP_PADEDGE");
    static unsigned seen; static uint64_t due;
    if (!n || !*n || !&me1_pad_edge_count) return 0;
    unsigned e = me1_pad_edge_count;
    if (e != seen) { seen = e; due = flip + strtoull(n, NULL, 10); }
    if (due && flip >= due) { due = 0; return 1; }
    return 0;
}
#endif

#ifdef ME1_SWITCH_JOBDUMP
static int g_jobdump_req = 0;
static int g_jobdump_done = 0;
static int g_jobdump_logged_no_req = 0;
static int g_jobdump_logged_done = 0;
void lift_jobdump_request(void) {
    if (__atomic_load_n(&g_jobdump_done, __ATOMIC_RELAXED)) {
        jobdump_logf("jobdump_request", "skip=already_done");
        return;
    }
    int cfg = open("sdmc:/switch/me1-jobdump.cfg", O_RDONLY);
    if (cfg < 0) {
        jobdump_logf("jobdump_request", "skip=no_cfg errno=%d", errno);
        return;
    }
    close(cfg);
    __atomic_store_n(&g_jobdump_logged_no_req, 0, __ATOMIC_RELAXED);
    __atomic_store_n(&g_jobdump_req, 1, __ATOMIC_RELEASE);
    jobdump_logf("jobdump_request", "armed=1");
}
extern void __real_lift_capture_mark_commit(void);
void __wrap_lift_capture_mark_commit(void) {
    __real_lift_capture_mark_commit();
    lift_jobdump_request();
}
static int jobdump_selected(uint64_t flip) {
    if (__atomic_load_n(&g_jobdump_done, __ATOMIC_RELAXED)) {
        if (!__atomic_exchange_n(&g_jobdump_logged_done, 1, __ATOMIC_RELAXED))
            jobdump_logf("jobdump_selected", "skip=already_done flip=%llu", (unsigned long long)flip);
        return 0;
    }
    if (!__atomic_load_n(&g_jobdump_req, __ATOMIC_ACQUIRE)) {
        if (!__atomic_exchange_n(&g_jobdump_logged_no_req, 1, __ATOMIC_RELAXED))
            jobdump_logf("jobdump_selected", "skip=no_req flip=%llu", (unsigned long long)flip);
        return 0;
    }
    if (!__atomic_exchange_n(&g_jobdump_req, 0, __ATOMIC_ACQ_REL)) {
        jobdump_logf("jobdump_selected", "skip=req_consumed flip=%llu", (unsigned long long)flip);
        return 0;
    }
    if (__atomic_exchange_n(&g_jobdump_done, 1, __ATOMIC_ACQ_REL)) {
        jobdump_logf("jobdump_selected", "skip=race_done flip=%llu", (unsigned long long)flip);
        return 0;
    }
    jobdump_logf("jobdump_selected", "selected=1 flip=%llu spans=%u", (unsigned long long)flip, g_span_count);
    return 1;
}
#else
static int jobdump_selected(uint64_t flip) {
    if (jobdump_pad_edge(flip)) {
        jobdump_logf("jobdump_selected", "selected=1 reason=pad_edge flip=%llu", (unsigned long long)flip);
        return 1;
    }
    const char *list = getenv("ME1_JOBDUMP_FLIPS");
    if (list && *list) {
        for (const char *p = list; *p;) {
            char *end;
            unsigned long long v = strtoull(p, &end, 10);
            if (end == p) break;
            if (v == flip) {
                jobdump_logf("jobdump_selected", "selected=1 reason=flips_env flip=%llu", (unsigned long long)flip);
                return 1;
            }
            p = (*end == ',' || *end == '+' || *end == ':') ? end + 1 : end;   /* ',' splits qemu -E: use '+' there */
        }
        jobdump_logf("jobdump_selected", "skip=flips_env flip=%llu", (unsigned long long)flip);
        return 0;
    }
    if (flip == 1 || flip == 2 || flip == 3 || flip == 50 || flip == 300) {
        jobdump_logf("jobdump_selected", "selected=1 reason=default flip=%llu", (unsigned long long)flip);
        return 1;
    }
    return 0;
}
#endif

static void jobdump_fmt_mb(uint64_t bytes, uint64_t *whole_out, uint64_t *tenths_out) {
    uint64_t tenths = (bytes * 10ULL + (512ULL << 10)) >> 20;
    *whole_out = tenths / 10ULL;
    *tenths_out = tenths % 10ULL;
}

static int jobdump_query_mem(uintptr_t ptr, uint64_t *region_base,
                             uint64_t *region_size, int *readable) {
#ifdef __SWITCH__
    MemoryInfo mi;
    u32 page_info = 0;
    Result rc = svcQueryMemory(&mi, &page_info, (u64)ptr);
    if (R_FAILED(rc) || mi.size == 0 || (uint64_t)ptr < mi.addr) return 0;
    *region_base = mi.addr;
    *region_size = mi.size;
    *readable = (mi.perm & Perm_R) ? 1 : 0;
    return 1;
#else
    if (lift_jobdump_query_memory) {
        return lift_jobdump_query_memory(ptr, region_base, region_size, readable);
    }
    return 0;
#endif
}

static int jobdump_mem_enforced(void) {
#ifdef __SWITCH__
    return 1;
#else
    return lift_jobdump_query_memory != NULL;
#endif
}

static int jobdump_query_free_mem(uint64_t *total_out, uint64_t *used_out, uint64_t *free_out) {
#ifdef __SWITCH__
    u64 total = 0, used = 0;
    Result rt = svcGetInfo(&total, InfoType_TotalMemorySize, CUR_PROCESS_HANDLE, 0);
    Result ru = svcGetInfo(&used, InfoType_UsedMemorySize, CUR_PROCESS_HANDLE, 0);
    if (R_FAILED(rt) || R_FAILED(ru)) return 0;
    *total_out = total;
    *used_out = used;
    *free_out = total > used ? total - used : 0;
    return 1;
#else
    if (lift_jobdump_query_free_mem) {
        return lift_jobdump_query_free_mem(total_out, used_out, free_out);
    }
    *total_out = 0;
    *used_out = 0;
    *free_out = JOBDUMP_MIN_FREE_BYTES * 64ULL;
    return 1;
#endif
}

typedef struct JobDumpMemCache {
    uint64_t base;
    uint64_t end;
    int readable;
    int valid;
} JobDumpMemCache;

typedef struct JobDumpWalkState {
    uint32_t sh[JOBDUMP_SH_REG_COUNT];
    uint32_t ctx[JOBDUMP_CTX_REG_COUNT];
    uint64_t index_base;
    uint64_t index_count_max;
    uint32_t index_bytes;
    uint64_t base_vtx_indirect;
    uint64_t base_dispatch_indirect;
    uint64_t base_draw_indirect;
    uint64_t seen_ib_addr[JOBDUMP_MAX_IB_SEEN];
    uint32_t seen_ib_dw[JOBDUMP_MAX_IB_SEEN];
    uint32_t seen_ib_count;
    uint64_t seen_hash[JOBDUMP_SEEN_HASH_CAP];
    uint32_t seen_hash_count;
    uint32_t last_stage_sh[6][20];
    uint8_t last_stage_valid[6];
    JobDumpMemCache cache;
} JobDumpWalkState;

static JobDumpWalkState g_jobdump_walk;
static JobDumpRange g_jobdump_ranges[JOBDUMP_MAX_RANGES];
static JobDumpRange g_jobdump_filtered[JOBDUMP_MAX_RANGES];

static int jobdump_guest_readable(JobDumpWalkState *ws, uint64_t addr, uint64_t bytes) {
    if (!bytes || addr >= g_guest_size || bytes > g_guest_size - addr) return 0;
    if (!jobdump_mem_enforced()) return 1;
    uint64_t cur = addr;
    const uint64_t end = addr + bytes;
    while (cur < end) {
        const uintptr_t ptr = (uintptr_t)g_guest + (uintptr_t)cur;
        if ((uint64_t)ptr < (uint64_t)(uintptr_t)g_guest) return 0;
        if (ws->cache.valid && (uint64_t)ptr >= ws->cache.base && (uint64_t)ptr < ws->cache.end) {
            if (!ws->cache.readable) return 0;
            const uint64_t avail = ws->cache.end - (uint64_t)ptr;
            cur += (end - cur < avail) ? (end - cur) : avail;
            continue;
        }
        uint64_t base = 0, rsize = 0;
        int readable = 0;
        if (!jobdump_query_mem(ptr, &base, &rsize, &readable) ||
            rsize == 0 || (uint64_t)ptr < base || (uint64_t)ptr - base >= rsize) {
            return 0;
        }
        ws->cache.base = base;
        ws->cache.end = (rsize > UINT64_MAX - base) ? UINT64_MAX : (base + rsize);
        ws->cache.readable = readable;
        ws->cache.valid = 1;
        if (!readable) return 0;
        const uint64_t avail = ws->cache.end - (uint64_t)ptr;
        cur += (end - cur < avail) ? (end - cur) : avail;
    }
    return 1;
}

static uint32_t jobdump_read_u32(JobDumpWalkState *ws, uint64_t addr, int *ok) {
    if ((addr & 3u) || !jobdump_guest_readable(ws, addr, 4u)) {
        *ok = 0;
        return 0;
    }
    *ok = 1;
    uint32_t v = 0;
    memcpy(&v, g_guest + addr, sizeof(v));
    return v;
}

static uint32_t g_jobdump_coalesce_count = 0;

static uint64_t jobdump_page_floor(uint64_t addr) {
    return addr & ~4095ULL;
}

static uint64_t jobdump_page_ceil(uint64_t end) {
    return (end > UINT64_MAX - 4095ULL) ? UINT64_MAX : ((end + 4095ULL) & ~4095ULL);
}

static void jobdump_sift_down(JobDumpRange *ranges, uint32_t start, uint32_t end) {
    uint32_t root = start;
    while (root * 2u + 1u <= end) {
        uint32_t child = root * 2u + 1u;
        uint32_t sw = root;
        if (ranges[sw].addr < ranges[child].addr ||
            (ranges[sw].addr == ranges[child].addr && ranges[sw].size < ranges[child].size)) {
            sw = child;
        }
        if (child + 1u <= end &&
            (ranges[sw].addr < ranges[child + 1u].addr ||
             (ranges[sw].addr == ranges[child + 1u].addr && ranges[sw].size < ranges[child + 1u].size))) {
            sw = child + 1u;
        }
        if (sw == root) return;
        JobDumpRange tmp = ranges[root];
        ranges[root] = ranges[sw];
        ranges[sw] = tmp;
        root = sw;
    }
}

static void jobdump_sort_ranges(JobDumpRange *ranges, uint32_t count) {
    if (count < 2u) return;
    for (uint32_t start = (count - 2u) / 2u;; --start) {
        jobdump_sift_down(ranges, start, count - 1u);
        if (start == 0u) break;
    }
    for (uint32_t end = count - 1u; end > 0u; --end) {
        JobDumpRange tmp = ranges[end];
        ranges[end] = ranges[0];
        ranges[0] = tmp;
        jobdump_sift_down(ranges, 0u, end - 1u);
    }
}

/* Sort ranges in-place and coalesce duplicates, overlaps, and 4 KiB page-adjacent ranges. */
static void jobdump_coalesce_ranges(JobDumpRange *ranges, uint32_t *count, int page_adjacent) {
    uint32_t n = *count;
    if (n < 2u) return;
    jobdump_sort_ranges(ranges, n);
    uint32_t merged = 0;
    for (uint32_t i = 0; i < n; ++i) {
        const uint64_t addr = ranges[i].addr;
        const uint64_t size = ranges[i].size;
        if (!size) continue;
        const uint64_t end = (size > UINT64_MAX - addr) ? UINT64_MAX : (addr + size);
        if (merged > 0u) {
            JobDumpRange *prev = &ranges[merged - 1u];
            const uint64_t prev_end = (prev->size > UINT64_MAX - prev->addr) ? UINT64_MAX : (prev->addr + prev->size);
            const uint64_t limit = page_adjacent ? jobdump_page_ceil(prev_end) : prev_end;
            const uint64_t cur_start = page_adjacent ? jobdump_page_floor(addr) : addr;
            if (cur_start <= limit) {
                if (end > prev_end) prev->size = end - prev->addr;
                continue;
            }
        }
        ranges[merged++] = ranges[i];
    }
    *count = merged;
}

static int jobdump_add_range(JobDumpRange *ranges, uint32_t *count,
                             uint64_t addr, uint64_t size) {
    if (!size || addr >= g_guest_size || size > g_guest_size - addr) return 1;
    if (*count >= JOBDUMP_MAX_RANGES) {
        jobdump_coalesce_ranges(ranges, count, 1);
        g_jobdump_coalesce_count++;
        if (*count >= JOBDUMP_MAX_RANGES) {
            uint32_t lo = 0, hi = *count;
            while (lo < hi) {
                uint32_t mid = lo + (hi - lo) / 2u;
                if (ranges[mid].addr <= addr) lo = mid + 1u;
                else hi = mid;
            }
            const uint64_t end = addr + size;
            if (lo > 0u) {
                JobDumpRange *prev = &ranges[lo - 1u];
                const uint64_t prev_end = prev->addr + prev->size;
                if (jobdump_page_floor(addr) <= jobdump_page_ceil(prev_end)) {
                    if (end > prev_end) prev->size = end - prev->addr;
                    return 1;
                }
            }
            if (lo < *count) {
                JobDumpRange *next = &ranges[lo];
                const uint64_t next_end = next->addr + next->size;
                if (jobdump_page_floor(next->addr) <= jobdump_page_ceil(end)) {
                    next->addr = addr;
                    next->size = ((end > next_end) ? end : next_end) - addr;
                    return 1;
                }
            }
            return 0;
        }
    }
    ranges[(*count)++] = (JobDumpRange){addr, size};
    return 1;
}

static uint32_t jobdump_data_format_bytes(uint32_t dfmt) {
    switch (dfmt) {
        case 1: return 1;                      /* 8 */
        case 2: case 3: return 2;              /* 16, 8_8 */
        case 4: case 5: case 6: case 7:
        case 8: case 9: case 10: case 11:
        case 12: case 13: case 32: case 34:
            return 4;                          /* 32, 16_16, 10_11_11..8_8_8_8, BGRA/Depth */
        case 14: case 15: case 35:
            return 8;                          /* 16_16_16_16, 32_32, BC1 */
        case 16: return 16;                    /* 32_32_32_32 */
        case 36: case 37: case 38: case 39:
        case 40: case 41:
            return 8;                          /* BC2..BC7 compressed block approx */
        default: return 16;
    }
}

static uint32_t jobdump_hash_u64(uint64_t key) {
    key ^= key >> 33;
    key *= 0xff51afd7ed558ccdULL;
    key ^= key >> 33;
    key *= 0xc4ceb9fe1a85ec53ULL;
    key ^= key >> 33;
    return (uint32_t)(key & (JOBDUMP_SEEN_HASH_CAP - 1u));
}

static void jobdump_mark_seen_ptr(JobDumpWalkState *ws, uint64_t key, int *already) {
    if (key == 0ULL || ws->seen_hash_count >= JOBDUMP_SEEN_HASH_CAP) {
        *already = 1;
        return;
    }
    uint32_t idx = jobdump_hash_u64(key);
    for (uint32_t probe = 0; probe < JOBDUMP_SEEN_HASH_CAP; ++probe) {
        const uint64_t cur = ws->seen_hash[idx];
        if (cur == key) {
            *already = 1;
            return;
        }
        if (cur == 0ULL) {
            ws->seen_hash[idx] = key;
            ws->seen_hash_count++;
            *already = 0;
            return;
        }
        idx = (idx + 1u) & (JOBDUMP_SEEN_HASH_CAP - 1u);
    }
    *already = 1;
}

static int jobdump_add_shader(JobDumpWalkState *ws, JobDumpRange *ranges, uint32_t *count, uint64_t code) {
    if (code < 0x10000ull || code >= g_guest_size) return 1;
    int already = 0;
    jobdump_mark_seen_ptr(ws, code | 1ULL, &already);
    if (already) return 1;
    const uint64_t max_scan = (g_guest_size - code < JOBDUMP_SHADER_MAX_BYTES)
        ? (g_guest_size - code) : JOBDUMP_SHADER_MAX_BYTES;
    uint64_t shader_size = (max_scan < JOBDUMP_SHADER_FALLBACK_BYTES) ? max_scan : JOBDUMP_SHADER_FALLBACK_BYTES;
    for (uint64_t off = 0; off + 8 <= max_scan; off += 4) {
        if (!jobdump_guest_readable(ws, code + off, 8)) break;
        if (memcmp(g_guest + code + off, "OrbShdr", 7) == 0) {
            uint64_t end_off = off + 64;
            shader_size = (end_off <= max_scan) ? end_off : max_scan;
            break;
        }
    }
    return jobdump_add_range(ranges, count, code, shader_size);
}

static int jobdump_walk_descriptors(JobDumpWalkState *ws, JobDumpRange *ranges, uint32_t *count,
                                    const uint32_t *words, uint32_t dword_count, unsigned depth) {
    if (depth > 1u || !words || dword_count == 0u) return 1;
    for (uint32_t i = 0; i < dword_count; ++i) {
        /* T# Image descriptor (8 dwords, type >= 8 in w3[28..31]) */
        if (i + 8u <= dword_count) {
            const uint32_t *w = &words[i];
            const uint32_t type = (w[3] >> 28) & 0xfu;
            const uint32_t dfmt = (w[1] >> 20) & 0x3fu;
            const uint64_t base = (((uint64_t)(w[1] & 0x3fu) << 32) | (uint64_t)w[0]) << 8;
            if (type >= 8u && dfmt != 0u && base >= 0x10000ull && base < g_guest_size) {
                const uint64_t width = (uint64_t)(w[2] & 0x3fffu) + 1u;
                const uint64_t height = (uint64_t)((w[2] >> 14) & 0x3fffu) + 1u;
                const uint64_t pitch = (uint64_t)((w[4] >> 13) & 0x3fffu) + 1u;
                const uint64_t w_px = (pitch > width) ? pitch : width;
                const uint64_t depth3d = (uint64_t)(w[4] & 0x1fffu) + 1u;
                const uint32_t base_arr = w[5] & 0x1fffu;
                const uint32_t last_arr = (w[5] >> 13) & 0x1fffu;
                const uint64_t slices = (last_arr >= base_arr) ? (uint64_t)(last_arr - base_arr + 1u) : 1u;
                const uint32_t last_lvl = (w[3] >> 16) & 0xfu;
                if (width <= 8192u && height <= 8192u && depth3d <= 256u &&
                    slices <= 64u && last_lvl <= 13u) {
                    const uint64_t bpp = jobdump_data_format_bytes(dfmt);
                    const uint64_t tex_bytes = (w_px * height * depth3d * slices * bpp *
                                                (last_lvl > 0u ? 4ULL : 3ULL)) / 3ULL + 4096ULL;
                    if (tex_bytes <= JOBDUMP_MAX_TEX_BYTES && tex_bytes <= g_guest_size - base &&
                        jobdump_guest_readable(ws, base, 64u)) {
                        if (!jobdump_add_range(ranges, count, base, tex_bytes)) return 0;
                        i += 7u;
                        continue;
                    }
                }
            }
        }
        /* V# Buffer descriptor (4 dwords, type == 0 in w3[30..31], padding == 0) */
        if (i + 4u <= dword_count) {
            const uint32_t *w = &words[i];
            const uint32_t type = (w[3] >> 30) & 3u;
            const uint32_t pad0 = (w[1] >> 8) & 0xffu;
            const uint32_t pad1 = (w[3] >> 23) & 0x3fu;
            const uint32_t num_records = w[2];
            const uint64_t base = ((uint64_t)(w[1] & 0xffu) << 32) | (uint64_t)w[0];
            const uint64_t stride = (uint64_t)((w[1] >> 16) & 0x3fffu);
            if (type == 0u && pad0 == 0u && pad1 == 0u && num_records > 0u &&
                stride <= 4096u && base >= 0x10000ull && base < g_guest_size) {
                const uint32_t dfmt = (w[3] >> 12) & 0xfu;
                const uint64_t elem = stride ? stride : (dfmt ? 4ULL : 1ULL);
                if (num_records <= JOBDUMP_MAX_BUF_BYTES / elem) {
                    const uint64_t buf_bytes = (uint64_t)num_records * elem;
                    if (buf_bytes <= JOBDUMP_MAX_BUF_BYTES && buf_bytes <= g_guest_size - base &&
                        jobdump_guest_readable(ws, base, 4u)) {
                        if (!jobdump_add_range(ranges, count, base, buf_bytes)) return 0;
                        i += 3u;
                        continue;
                    }
                }
            }
        }
        /* 64-bit aligned guest pointer -> SRT / constant buffer / descriptor table */
        if (i + 1u < dword_count) {
            const uint64_t ptr = (uint64_t)words[i] | ((uint64_t)words[i + 1u] << 32);
            if (ptr >= 0x10000ull && ptr < g_guest_size && (ptr & 3u) == 0u) {
                int already = 0;
                jobdump_mark_seen_ptr(ws, ptr, &already);
                if (!already && jobdump_guest_readable(ws, ptr, 16u)) {
                    const uint64_t cap_bytes = (g_guest_size - ptr < JOBDUMP_POINTER_BYTES)
                        ? (g_guest_size - ptr) : JOBDUMP_POINTER_BYTES;
                    if (!jobdump_add_range(ranges, count, ptr, cap_bytes)) return 0;
                    if (depth < 1u) {
                        uint32_t scan_words[JOBDUMP_SRT_SCAN_BYTES / 4u];
                        const uint64_t scan_bytes = (cap_bytes < JOBDUMP_SRT_SCAN_BYTES) ? cap_bytes : JOBDUMP_SRT_SCAN_BYTES;
                        uint32_t valid_dw = 0;
                        for (uint64_t off = 0; off + 4u <= scan_bytes; off += 4u) {
                            int ok = 0;
                            scan_words[valid_dw] = jobdump_read_u32(ws, ptr + off, &ok);
                            if (!ok) break;
                            valid_dw++;
                        }
                        if (valid_dw >= 2u &&
                            !jobdump_walk_descriptors(ws, ranges, count, scan_words, valid_dw, depth + 1u)) {
                            return 0;
                        }
                    }
                }
            }
        }
    }
    return 1;
}

static int jobdump_emit_draw_state(JobDumpWalkState *ws, JobDumpRange *ranges, uint32_t *count) {
    /* Graphics stages: PS(0x08), VS(0x48), GS(0x88), ES(0xc8), HS(0x108), LS(0x148) */
    const uint32_t stages[6] = {0x08u, 0x48u, 0x88u, 0xc8u, 0x108u, 0x148u};
    for (unsigned s = 0; s < 6; ++s) {
        const uint32_t b = stages[s];
        if (ws->last_stage_valid[s] &&
            memcmp(ws->last_stage_sh[s], &ws->sh[b], 20u * sizeof(uint32_t)) == 0) {
            continue;
        }
        memcpy(ws->last_stage_sh[s], &ws->sh[b], 20u * sizeof(uint32_t));
        ws->last_stage_valid[s] = 1u;
        const uint64_t code = ((uint64_t)(ws->sh[b + 1] & 0xffu) << 40) | ((uint64_t)ws->sh[b] << 8);
        if (code >= 0x10000ull && code < g_guest_size) {
            if (!jobdump_add_shader(ws, ranges, count, code)) return 0;
        }
        if (!jobdump_walk_descriptors(ws, ranges, count, &ws->sh[b + 4], 16u, 0)) return 0;
    }
    /* ColorBuffers 0..7 at ctx[0x318 + slot * 15] */
    for (uint32_t slot = 0; slot < 8; ++slot) {
        const uint32_t *cb = &ws->ctx[0x318u + slot * 15u];
        const uint32_t fmt = (cb[4] >> 2) & 0x1fu;
        const uint32_t linear = (cb[4] >> 7) & 1u;
        const uint64_t addr = ((uint64_t)cb[0] << 8) | (linear ? (uint64_t)(cb[3] & 0xffu) : 0ULL);
        if (cb[0] != 0 && fmt != 0 && addr >= 0x10000ull && addr < g_guest_size) {
            const uint64_t slice_tiles = (uint64_t)(cb[2] & 0x3fffffu) + 1ULL;
            const uint64_t slices = linear ? 1ULL : ((uint64_t)((cb[3] >> 13) & 0x7ffu) + 1ULL);
            const uint64_t samples = 1ULL << ((cb[5] >> 15) & 3u);
            const uint64_t bpp = jobdump_data_format_bytes(fmt);
            uint64_t cb_bytes = slice_tiles * 64ULL * bpp * samples * slices + 4096ULL;
            if (cb_bytes > g_guest_size - addr) cb_bytes = g_guest_size - addr;
            if (!jobdump_add_range(ranges, count, addr, cb_bytes)) return 0;
            const uint64_t cmask = (uint64_t)cb[7] << 8;
            if (cmask >= 0x10000ull && cmask < g_guest_size) {
                uint64_t cbytes = ((uint64_t)(cb[8] & 0x3fffu) + 1ULL) * 128ULL + 4096ULL;
                if (!jobdump_add_range(ranges, count, cmask, cbytes)) return 0;
            }
            const uint64_t fmask = (uint64_t)cb[9] << 8;
            if (fmask >= 0x10000ull && fmask < g_guest_size) {
                uint64_t fbytes = ((uint64_t)(cb[10] & 0x3fffu) + 1ULL) * 256ULL + 4096ULL;
                if (!jobdump_add_range(ranges, count, fmask, fbytes)) return 0;
            }
        }
    }
    /* DepthBuffer at ctx[0x010..0x017] + HTILE ctx[0x005] */
    const uint32_t *db = &ws->ctx[0x010u];
    const uint32_t z_fmt = db[0] & 3u;
    const uint32_t s_fmt = db[1] & 1u;
    const uint64_t samples = 1ULL << ((db[0] >> 2) & 3u);
    const uint64_t slice_px = ((uint64_t)(db[7] & 0x3fffffu) + 1ULL) * 64ULL;
    const uint64_t db_slices = (uint64_t)((ws->ctx[0x002u] >> 13) & 0x7ffu) + 1ULL;
    if (z_fmt != 0) {
        const uint64_t z_bytes = slice_px * (z_fmt == 1u ? 2ULL : 4ULL) * samples * db_slices + 4096ULL;
        const uint64_t zr = (uint64_t)db[2] << 8;
        const uint64_t zw = (uint64_t)db[4] << 8;
        if (zr >= 0x10000ull && !jobdump_add_range(ranges, count, zr, z_bytes)) return 0;
        if (zw >= 0x10000ull && zw != zr && !jobdump_add_range(ranges, count, zw, z_bytes)) return 0;
    }
    if (s_fmt != 0) {
        const uint64_t s_bytes = slice_px * samples * db_slices + 4096ULL;
        const uint64_t sr = (uint64_t)db[3] << 8;
        const uint64_t sw = (uint64_t)db[5] << 8;
        if (sr >= 0x10000ull && !jobdump_add_range(ranges, count, sr, s_bytes)) return 0;
        if (sw >= 0x10000ull && sw != sr && !jobdump_add_range(ranges, count, sw, s_bytes)) return 0;
    }
    const uint64_t htile = (uint64_t)ws->ctx[0x005u] << 8;
    if (htile >= 0x10000ull && htile < g_guest_size) {
        const uint64_t hbytes = (slice_px / 16ULL) * db_slices + 4096ULL;
        if (!jobdump_add_range(ranges, count, htile, hbytes)) return 0;
    }
    return 1;
}

static int jobdump_emit_compute_state(JobDumpWalkState *ws, JobDumpRange *ranges, uint32_t *count) {
    const uint64_t code = ((uint64_t)(ws->sh[0x20du] & 0xffu) << 40) | ((uint64_t)ws->sh[0x20cu] << 8);
    if (code >= 0x10000ull && code < g_guest_size) {
        if (!jobdump_add_shader(ws, ranges, count, code)) return 0;
    }
    return jobdump_walk_descriptors(ws, ranges, count, &ws->sh[0x240u], 16u, 0);
}

static int jobdump_walk_pm4(JobDumpWalkState *ws, JobDumpRange *ranges, uint32_t *count,
                            uint64_t addr, uint64_t dwords, unsigned depth) {
    if (depth > 4 || !dwords || addr >= g_guest_size ||
        dwords > (g_guest_size - addr) / 4u) return 1;
    if (!jobdump_add_range(ranges, count, addr, dwords * 4u)) return 0;
    if (!jobdump_guest_readable(ws, addr, 4u)) return 1;

    uint64_t dw = 0;
    while (dw < dwords) {
        int ok = 0;
        const uint32_t h = jobdump_read_u32(ws, addr + dw * 4u, &ok);
        if (!ok) break;
        dw++;
        const uint32_t type = h >> 30;
        if (type == 2u) continue;
        if (type != 3u) break;
        const uint32_t op = (h >> 8) & 0xffu;
        const uint32_t n = ((h >> 16) & 0x3fffu) + 1u;
        if (dwords - dw < n) break;
        const uint64_t p_addr = addr + dw * 4u;
        uint32_t p0 = 0, p1 = 0, p2 = 0, p3 = 0, p4 = 0, p5 = 0;
        if (n >= 1) p0 = jobdump_read_u32(ws, p_addr + 0, &ok);
        if (n >= 2 && ok) p1 = jobdump_read_u32(ws, p_addr + 4, &ok);
        if (n >= 3 && ok) p2 = jobdump_read_u32(ws, p_addr + 8, &ok);
        if (n >= 4 && ok) p3 = jobdump_read_u32(ws, p_addr + 12, &ok);
        if (n >= 5 && ok) p4 = jobdump_read_u32(ws, p_addr + 16, &ok);
        if (n >= 6 && ok) p5 = jobdump_read_u32(ws, p_addr + 20, &ok);
        if (!ok) break;

        if (op == 0x76u && n >= 2u) { /* SetShReg */
            const uint32_t reg = p0 & 0xffffu;
            for (uint32_t i = 0; i < n - 1u; ++i) {
                if (reg + i < JOBDUMP_SH_REG_COUNT) {
                    int w_ok = 0;
                    const uint32_t val = jobdump_read_u32(ws, p_addr + (1u + i) * 4u, &w_ok);
                    if (!w_ok) break;
                    ws->sh[reg + i] = val;
                }
            }
        } else if (op == 0x69u && n >= 2u) { /* SetContextReg */
            const uint32_t reg = p0 & 0xffffu;
            for (uint32_t i = 0; i < n - 1u; ++i) {
                if (reg + i < JOBDUMP_CTX_REG_COUNT) {
                    int w_ok = 0;
                    const uint32_t val = jobdump_read_u32(ws, p_addr + (1u + i) * 4u, &w_ok);
                    if (!w_ok) break;
                    ws->ctx[reg + i] = val;
                }
            }
        } else if (op == 0x11u && n >= 3u) { /* SetBase */
            const uint32_t base_idx = p0 & 0xfu;
            const uint64_t baddr = ((uint64_t)p2 << 32) | (uint64_t)(p1 & ~7u);
            if (base_idx == 1u) ws->base_draw_indirect = baddr;
            else if (base_idx == 2u) ws->base_vtx_indirect = baddr;
            else if (base_idx == 3u) ws->base_dispatch_indirect = baddr;
        } else if (op == 0x13u && n >= 1u) { /* IndexBufferSize */
            ws->index_count_max = p0;
        } else if (op == 0x26u && n >= 2u) { /* IndexBase */
            ws->index_base = ((uint64_t)(p1 & 0xffu) << 32) | (uint64_t)(p0 & ~1u);
        } else if (op == 0x2au && n >= 1u) { /* IndexType */
            ws->index_bytes = ((p0 & 3u) == 1u) ? 4u : 2u;
        } else if (op == 0x27u && n >= 5u) { /* DrawIndex2 */
            const uint64_t ib = (uint64_t)p1 | ((uint64_t)p2 << 32);
            const uint64_t cnt = (p0 > p3) ? p0 : p3;
            const uint64_t eb = ws->index_bytes ? ws->index_bytes : 2u;
            if (ib >= 0x10000ull && cnt > 0u && !jobdump_add_range(ranges, count, ib, cnt * eb)) return 0;
            if (!jobdump_emit_draw_state(ws, ranges, count)) return 0;
        } else if (op == 0x35u && n >= 4u) { /* DrawIndexOffset2 */
            const uint64_t cnt = (p0 > p2) ? p0 : p2;
            const uint64_t eb = ws->index_bytes ? ws->index_bytes : 2u;
            if (ws->index_base >= 0x10000ull && cnt > 0u &&
                !jobdump_add_range(ranges, count, ws->index_base, cnt * eb)) return 0;
            if (!jobdump_emit_draw_state(ws, ranges, count)) return 0;
        } else if (op == 0x2du || op == 0x24u || op == 0x25u || op == 0x2cu || op == 0x38u || op == 0x9du) {
            if ((op == 0x25u || op == 0x38u || op == 0x9du) && ws->index_base >= 0x10000ull && ws->index_count_max > 0u) {
                const uint64_t eb = ws->index_bytes ? ws->index_bytes : 2u;
                if (!jobdump_add_range(ranges, count, ws->index_base, ws->index_count_max * eb)) return 0;
            }
            if ((op == 0x24u || op == 0x25u || op == 0x2cu || op == 0x38u || op == 0x9du) &&
                ws->base_draw_indirect >= 0x10000ull) {
                if (!jobdump_add_range(ranges, count, ws->base_draw_indirect + p0, 4096u)) return 0;
            }
            if (!jobdump_emit_draw_state(ws, ranges, count)) return 0;
        } else if (op == 0x15u) { /* DispatchDirect */
            if (!jobdump_emit_compute_state(ws, ranges, count)) return 0;
        } else if (op == 0x16u) { /* DispatchIndirect */
            if (ws->base_dispatch_indirect >= 0x10000ull &&
                !jobdump_add_range(ranges, count, ws->base_dispatch_indirect + p0, 256u)) return 0;
            if (!jobdump_emit_compute_state(ws, ranges, count)) return 0;
        } else if (op == 0x50u && n >= 6u) { /* DmaData */
            const uint32_t src_sel = (p0 >> 29) & 3u;
            const uint32_t dst_sel = (p0 >> 20) & 7u;
            const uint64_t src = (uint64_t)p1 | ((uint64_t)p2 << 32);
            const uint64_t dst = (uint64_t)p3 | ((uint64_t)p4 << 32);
            const uint64_t bytes = p5 & 0x1fffffu;
            if (src_sel == 0u && bytes > 0u && src >= 0x10000ull &&
                !jobdump_add_range(ranges, count, src, bytes)) return 0;
            if (dst_sel == 0u && bytes > 0u && dst >= 0x10000ull &&
                !jobdump_add_range(ranges, count, dst, bytes)) return 0;
        } else if (op == 0x40u && n >= 3u) { /* CopyData */
            const uint32_t src_sel = p0 & 0xfu;
            if (src_sel == 1u || src_sel == 2u || src_sel == 5u) {
                const uint64_t src = (uint64_t)p1 | ((uint64_t)p2 << 32);
                if (src >= 0x10000ull && !jobdump_add_range(ranges, count, src, 64u)) return 0;
            }
        } else if (op == 0x3cu && n >= 3u) { /* WaitRegMem */
            if ((p0 >> 4) & 1u) {
                const uint64_t poll = ((uint64_t)p2 << 32) | (uint64_t)(p1 & ~3u);
                if (poll >= 0x10000ull && !jobdump_add_range(ranges, count, poll, 8u)) return 0;
            }
        } else if ((op == 0x3fu || op == 0x33u) && n >= 3u) { /* IndirectBuffer / Const */
            const uint64_t ib_addr = (uint64_t)p0 | ((uint64_t)(p1 & 0xffffu) << 32);
            const uint32_t ib_dw = p2 & 0xfffffu;
            int seen = 0;
            for (uint32_t k = 0; k < ws->seen_ib_count; ++k) {
                if (ws->seen_ib_addr[k] == ib_addr && ws->seen_ib_dw[k] == ib_dw) {
                    seen = 1;
                    break;
                }
            }
            if (!seen) {
                if (ws->seen_ib_count < JOBDUMP_MAX_IB_SEEN) {
                    ws->seen_ib_addr[ws->seen_ib_count] = ib_addr;
                    ws->seen_ib_dw[ws->seen_ib_count] = ib_dw;
                    ws->seen_ib_count++;
                }
                if (!jobdump_walk_pm4(ws, ranges, count, ib_addr, ib_dw, depth + 1u)) return 0;
            }
        }
        dw += n;
    }
    return 1;
}


static int jobdump_filter_readable(JobDumpRange *ranges, uint32_t *nranges, uint64_t flip) {
    if (!jobdump_mem_enforced()) return 1;
    uint32_t in_count = *nranges;
    uint32_t out_count = 0;
    uint32_t holes = 0;
    uint64_t skipped_bytes = 0;

    for (uint32_t i = 0; i < in_count; ++i) {
        uint64_t cur = ranges[i].addr;
        const uint64_t end = cur + ranges[i].size;
        while (cur < end) {
            const uintptr_t ptr = (uintptr_t)g_guest + (uintptr_t)cur;
            if ((uint64_t)ptr < (uint64_t)(uintptr_t)g_guest) {
                holes++;
                skipped_bytes += end - cur;
                break;
            }
            uint64_t base = 0, rsize = 0;
            int readable = 0;
            if (!jobdump_query_mem(ptr, &base, &rsize, &readable) ||
                rsize == 0 || (uint64_t)ptr < base || (uint64_t)ptr - base >= rsize) {
                holes++;
                skipped_bytes += end - cur;
                break;
            }
            const uint64_t avail = rsize - ((uint64_t)ptr - base);
            uint64_t step = end - cur;
            if (avail < step) step = avail;
            if (readable) {
                if (out_count > 0 &&
                    g_jobdump_filtered[out_count - 1].addr + g_jobdump_filtered[out_count - 1].size == cur) {
                    g_jobdump_filtered[out_count - 1].size += step;
                } else {
                    if (out_count >= JOBDUMP_MAX_RANGES) {
                        jobdump_logf("jobdump_filter", "error=overflow flip=%llu in=%u out=%u",
                                     (unsigned long long)flip, in_count, out_count);
                        return 0;
                    }
                    g_jobdump_filtered[out_count++] = (JobDumpRange){cur, step};
                }
            } else {
                holes++;
                skipped_bytes += step;
            }
            cur += step;
        }
    }

    if (out_count > 0) {
        memcpy(ranges, g_jobdump_filtered, (size_t)out_count * sizeof(ranges[0]));
    }
    *nranges = out_count;
    jobdump_logf("jobdump_filter", "flip=%llu before=%u after=%u holes=%u skipped=%llu",
                 (unsigned long long)flip, in_count, out_count, holes,
                 (unsigned long long)skipped_bytes);
    return 1;
}

static int jobdump_write_all(int fd, const void *buf, size_t len, int *err_out) {
    const uint8_t *p = (const uint8_t *)buf;
    size_t off = 0;
    while (off < len) {
        ssize_t n = write(fd, p + off, len - off);
        if (n < 0) {
            if (errno == EINTR) continue;
            if (err_out) *err_out = errno;
            return 0;
        }
        if (n == 0) {
            if (err_out) *err_out = EIO;
            return 0;
        }
        off += (size_t)n;
    }
    return 1;
}

static void jobdump_write(uint64_t flip, const LiftRenderSpan *spans, uint32_t span_count) {
#ifndef ME1_SWITCH_JOBDUMP
    const char *dir = getenv("ME1_JOBDUMP_DIR");
    const char *enabled = getenv("ME1_JOBDUMP");
    if (!dir || !*dir || !enabled || !*enabled || *enabled == '0') {
        jobdump_logf("jobdump_write", "skip=disabled flip=%llu", (unsigned long long)flip);
        return;
    }
#endif

    jobdump_set_statusf(1, "comprobando");
    char scene_reason[64] = "ok";
    int scene_ok = 1;
#ifndef __SWITCH__
    if (lift_jobdump_scene_available &&
        !lift_jobdump_scene_available(scene_reason, sizeof(scene_reason))) {
        scene_ok = 0;
    } else
#endif
    if (span_count == 0u) {
        scene_ok = 0;
        snprintf(scene_reason, sizeof(scene_reason), "sin_spans_pm4");
    } else if (lift_capture_scene_check &&
               !lift_capture_scene_check(span_count, scene_reason, sizeof(scene_reason))) {
        scene_ok = 0;
    }

    uint64_t mem_total = 0, mem_used = 0, mem_free = 0;
    int mem_ok = jobdump_query_free_mem(&mem_total, &mem_used, &mem_free);
    uint64_t free_w = 0, free_t = 0;
    jobdump_fmt_mb(mem_free, &free_w, &free_t);

    jobdump_logf("jobdump_check",
                 "flip=%llu spans=%u scene_ok=%d reason=%s mem_ok=%d total=%llu used=%llu free=%llu free_mb=%llu.%llu",
                 (unsigned long long)flip, span_count, scene_ok, scene_reason, mem_ok,
                 (unsigned long long)mem_total, (unsigned long long)mem_used,
                 (unsigned long long)mem_free, (unsigned long long)free_w, (unsigned long long)free_t);

    if (!scene_ok) {
        jobdump_set_statusf(-1, "sin escena (%s)", scene_reason);
        jobdump_logf("jobdump_write", "error=scene_unavailable reason=%s flip=%llu spans=%u",
                     scene_reason, (unsigned long long)flip, span_count);
        return;
    }
    if (!mem_ok || mem_free < JOBDUMP_MIN_FREE_BYTES) {
        jobdump_set_statusf(-1, "poca mem libre (%llu.%llu MB)",
                            (unsigned long long)free_w, (unsigned long long)free_t);
        jobdump_logf("jobdump_write", "error=low_mem free=%llu min=%llu flip=%llu",
                     (unsigned long long)mem_free, (unsigned long long)JOBDUMP_MIN_FREE_BYTES,
                     (unsigned long long)flip);
        return;
    }

    jobdump_set_statusf(1, "analizando");
    jobdump_logf("jobdump_write", "begin flip=%llu spans=%u", (unsigned long long)flip, span_count);

    JobDumpRange *ranges = g_jobdump_ranges;
    uint32_t nranges = 0;
    g_jobdump_coalesce_count = 0;
    memset(&g_jobdump_walk, 0, sizeof(g_jobdump_walk));
    g_jobdump_walk.index_bytes = 2u;

    for (uint32_t i = 0; i < span_count; ++i) {
        if (!jobdump_walk_pm4(&g_jobdump_walk, ranges, &nranges, spans[i].addr, spans[i].dwords, 0u)) {
            jobdump_set_statusf(-1, "desborde rangos pm4");
            jobdump_logf("jobdump_write", "error=range_overflow_pm4 flip=%llu span=%u nranges=%u",
                         (unsigned long long)flip, i, nranges);
            return;
        }
    }
    if (!jobdump_emit_draw_state(&g_jobdump_walk, ranges, &nranges) ||
        !jobdump_emit_compute_state(&g_jobdump_walk, ranges, &nranges)) {
        jobdump_set_statusf(-1, "desborde rangos rec");
        jobdump_logf("jobdump_write", "error=range_overflow_state flip=%llu nranges=%u",
                     (unsigned long long)flip, nranges);
        return;
    }

    jobdump_coalesce_ranges(ranges, &nranges, 1);
    jobdump_logf("jobdump_write", "ranges_merged flip=%llu nranges=%u coalesces=%u",
                 (unsigned long long)flip, nranges, g_jobdump_coalesce_count);

    if (!jobdump_filter_readable(ranges, &nranges, flip)) {
        jobdump_set_statusf(-1, "desborde filtro mem");
        jobdump_logf("jobdump_write", "error=range_overflow_filter flip=%llu nranges=%u",
                     (unsigned long long)flip, nranges);
        return;
    }
    if (nranges == 0u) {
        jobdump_set_statusf(-1, "sin rangos legibles");
        jobdump_logf("jobdump_write", "error=no_readable_ranges flip=%llu", (unsigned long long)flip);
        return;
    }

    uint64_t total_bytes = 0;
    for (uint32_t i = 0; i < nranges; ++i) {
        if (ranges[i].size > UINT64_MAX - total_bytes) {
            total_bytes = UINT64_MAX;
            break;
        }
        total_bytes += ranges[i].size;
    }
    uint64_t total_w = 0, total_t = 0;
    jobdump_fmt_mb(total_bytes, &total_w, &total_t);
    jobdump_logf("jobdump_plan",
                 "flip=%llu spans=%u nranges=%u total_bytes=%llu total_mb=%llu.%llu free_bytes=%llu",
                 (unsigned long long)flip, span_count, nranges, (unsigned long long)total_bytes,
                 (unsigned long long)total_w, (unsigned long long)total_t,
                 (unsigned long long)mem_free);

    if (total_bytes > JOBDUMP_MAX_BYTES) {
        jobdump_set_statusf(-1, "tamano excesivo (%llu.%llu MB)",
                            (unsigned long long)total_w, (unsigned long long)total_t);
        jobdump_logf("jobdump_write", "error=size_too_large bytes=%llu max=%llu flip=%llu",
                     (unsigned long long)total_bytes, (unsigned long long)JOBDUMP_MAX_BYTES,
                     (unsigned long long)flip);
        return;
    }

    jobdump_set_statusf(1, "0.0/%llu.%llu MB",
                        (unsigned long long)total_w, (unsigned long long)total_t);

    char path[1024];
#ifdef ME1_SWITCH_JOBDUMP
    snprintf(path, sizeof(path), "sdmc:/me1/r0-normandy.me1cap");
#else
    const int path_len = snprintf(path, sizeof(path), "%s/flip_%03llu.me1cap", dir,
                                  (unsigned long long)flip);
    if (path_len < 0 || (size_t)path_len >= sizeof(path)) {
        jobdump_set_statusf(-1, "ruta demasiado larga");
        jobdump_logf("jobdump_write", "error=path_too_long flip=%llu", (unsigned long long)flip);
        printf("JOBDUMP flip=%llu error=path_too_long\n", (unsigned long long)flip);
        return;
    }
#endif
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        int err = errno;
        jobdump_set_statusf(-1, "fallo abrir e=%d", err);
        jobdump_logf("jobdump_write", "error=open_failed errno=%d flip=%llu path=%s",
                     err, (unsigned long long)flip, path);
        printf("JOBDUMP flip=%llu error=open_failed errno=%d\n", (unsigned long long)flip, err);
        return;
    }
    int write_err = 0;
    const uint32_t header[6] = {0x4631454du, 0x454d4152u, 1u, span_count, nranges, 0u};
    int ok = jobdump_write_all(fd, header, sizeof(header), &write_err);
    for (uint32_t i = 0; ok && i < span_count; ++i) {
        const uint64_t submit[4] = {spans[i].addr, (uint64_t)spans[i].dwords * 4ULL, 0ULL, 0ULL};
        ok = jobdump_write_all(fd, submit, sizeof(submit), &write_err);
    }
    uint64_t bytes = 0;
    uint64_t next_log_bytes = JOBDUMP_LOG_STEP_BYTES;
    for (uint32_t i = 0; ok && i < nranges; ++i) {
        const uint64_t raddr = ranges[i].addr;
        const uint64_t rsize = ranges[i].size;
        jobdump_logf("jobdump_range", "idx=%u/%u addr=0x%llx size=%llu",
                     i, nranges, (unsigned long long)raddr, (unsigned long long)rsize);
        const uint64_t range[2] = {raddr, rsize};
        if (!jobdump_write_all(fd, range, sizeof(range), &write_err)) {
            ok = 0;
            break;
        }
        uint64_t off = 0;
        while (off < rsize) {
            const size_t chunk = (rsize - off > JOBDUMP_CHUNK_BYTES)
                ? JOBDUMP_CHUNK_BYTES : (size_t)(rsize - off);
            if (!jobdump_write_all(fd, g_guest + raddr + off, chunk, &write_err)) {
                ok = 0;
                break;
            }
            bytes += chunk;
            off += chunk;
            uint64_t done_w = 0, done_t = 0;
            jobdump_fmt_mb(bytes, &done_w, &done_t);
            jobdump_set_statusf(1, "%llu.%llu/%llu.%llu MB",
                                (unsigned long long)done_w, (unsigned long long)done_t,
                                (unsigned long long)total_w, (unsigned long long)total_t);
            if (bytes >= next_log_bytes) {
                jobdump_logf("jobdump_progress", "bytes=%llu/%llu mb=%llu.%llu/%llu.%llu",
                             (unsigned long long)bytes, (unsigned long long)total_bytes,
                             (unsigned long long)done_w, (unsigned long long)done_t,
                             (unsigned long long)total_w, (unsigned long long)total_t);
                while (next_log_bytes <= bytes) next_log_bytes += JOBDUMP_LOG_STEP_BYTES;
            }
        }
    }
    if (close(fd) != 0) {
        if (ok) write_err = errno;
        ok = 0;
    }
    if (!ok) {
        int err = write_err ? write_err : errno;
        jobdump_set_statusf(-1, "fallo escritura e=%d", err);
        jobdump_logf("jobdump_write", "error=write_failed errno=%d flip=%llu bytes=%llu path=%s",
                     err, (unsigned long long)flip, (unsigned long long)bytes, path);
    } else {
        uint64_t mb_w = 0, mb_t = 0;
        jobdump_fmt_mb(bytes, &mb_w, &mb_t);
        jobdump_set_statusf(2, "ok %llu.%llu MB", (unsigned long long)mb_w, (unsigned long long)mb_t);
        jobdump_logf("jobdump_write", "ok flip=%llu spans=%u ranges=%u bytes=%llu path=%s",
                     (unsigned long long)flip, span_count, nranges, (unsigned long long)bytes, path);
    }
#ifdef ME1_SWITCH_JOBDUMP
    uint32_t pkts = 0, draws = 0, disp = 0;
    for (uint32_t i = 0; i < span_count; i++)
        count_pm4(g_guest, g_guest_size, spans[i].addr, spans[i].dwords, 0, &pkts, &draws, &disp);
    int mfd = open("sdmc:/me1/r0-normandy.meta.json", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (mfd >= 0) {
        char mbuf[256];
        int mn = snprintf(mbuf, sizeof(mbuf),
                          "{\"flip\":%llu,\"ok\":%d,\"spans\":%u,\"pkts\":%u,\"draws\":%u,\"dispatches\":%u,\"ranges\":%u,\"bytes\":%llu}\n",
                          (unsigned long long)flip, ok, span_count, pkts, draws, disp, nranges,
                          (unsigned long long)bytes);
        if (mn > 0) (void)jobdump_write_all(mfd, mbuf, (size_t)mn, NULL);
        close(mfd);
    }
    printf("JOBDUMP flip=%llu %s spans=%u pkts=%u draws=%u dispatches=%u ranges=%u bytes=%llu path=%s\n",
           (unsigned long long)flip, ok ? "OK" : "WRITE_FAILED", span_count, pkts, draws, disp, nranges,
           (unsigned long long)bytes, path);
#else
    printf("JOBDUMP flip=%llu %s ranges=%u bytes=%llu path=%s\n",
           (unsigned long long)flip, ok ? "OK" : "WRITE_FAILED", nranges,
           (unsigned long long)bytes, path);
#endif
}
#else
int lift_jobdump_get_status(char *buf, size_t cap) {
    if (buf && cap > 0) snprintf(buf, cap, "idle");
    return 0;
}
#endif

/* Diagnostic: lift_render_enable_stats(1) prints one RENDER_FLIP line per flip with the number of draw and
 * dispatch packets in the PM4 streams of the job (type-3 headers, INDIRECT_BUFFER followed up to depth 4). */
static int g_stats;
void lift_render_enable_stats(int on) { lift_mutex_lock(&g_render_lock); g_stats=on; lift_mutex_unlock(&g_render_lock); }
static void count_pm4(const uint8_t *guest, uint64_t size, uint64_t addr, uint64_t dwords, int depth,
                      uint32_t *pkts, uint32_t *draws, uint32_t *disp) {
    if (depth > 4 || addr + dwords * 4 > size) return;
    const uint32_t *c = (const uint32_t *)(const void *)(guest + addr), *end = c + dwords;
    while (c < end) {
        uint32_t h = *c, type = h >> 30;
        if (type == 2) { c++; continue; }
        if (type != 3) return;
        uint32_t op = (h >> 8) & 0xff, n = ((h >> 16) & 0x3fff) + 1;
        if (c + 1 + n > end) return;
        ++*pkts;
        if (op == 0x27 || op == 0x2D || op == 0x35 || op == 0x24 || op == 0x25) ++*draws;
        else if (op == 0x15 || op == 0x16) ++*disp;
        else if (op == 0x3F && n >= 3)
            count_pm4(guest, size, c[1] | ((uint64_t)(c[2] & 0xffff) << 32), c[3] & 0xfffff, depth + 1, pkts, draws, disp);
        c += 1 + n;
    }
}

void lift_render_set_sink(LiftRenderSink sink, void *user) { lift_mutex_lock(&g_render_lock); g_sink=sink; g_sink_user=user; lift_mutex_unlock(&g_render_lock); }
void lift_render_set_guest(const uint8_t *guest, uint64_t guest_size) { lift_mutex_lock(&g_render_lock); g_guest=guest; g_guest_size=guest_size; lift_mutex_unlock(&g_render_lock); }
uint64_t lift_render_flips(void) { return __atomic_load_n(&g_flips,__ATOMIC_RELAXED); }
uint64_t lift_render_dropped_spans(void) { return __atomic_load_n(&g_dropped,__ATOMIC_RELAXED); }

void lift_render_note_pm4(uint64_t addr, uint32_t dwords) {
    if (!addr || !dwords) return;
    lift_mutex_lock(&g_render_lock);
    if (g_span_count >= LIFT_RENDER_MAX_SPANS) { __atomic_fetch_add(&g_dropped,1,__ATOMIC_RELAXED); lift_mutex_unlock(&g_render_lock); return; }
    g_spans[g_span_count].addr = addr;
    g_spans[g_span_count].dwords = dwords;
    g_span_count++;
    lift_mutex_unlock(&g_render_lock);
}

static uint64_t g_flip_addr;
extern uint32_t me1_ime_note_flip(uint64_t flip) __attribute__((weak));
void lift_render_set_flip_addr(uint64_t addr) { lift_mutex_lock(&g_render_lock); g_flip_addr=addr; lift_mutex_unlock(&g_render_lock); }

static void render_flip(int32_t buffer_index,int64_t flip_arg,uint64_t addr,int explicit_addr) {
    LiftRenderSpan spans[LIFT_RENDER_MAX_SPANS];
    lift_mutex_lock(&g_render_lock);
#if (defined(ME1_HOST_BENCH) && defined(ME1_JOBDUMP)) || defined(ME1_SWITCH_JOBDUMP)
    int do_dump = (g_guest && jobdump_selected(g_flips + 1));
    uint64_t dump_flip = g_flips + 1;
#endif
    if (g_stats && g_guest) {
        uint32_t pkts = 0, draws = 0, disp = 0;
        for (uint32_t i = 0; i < g_span_count; i++)
            count_pm4(g_guest, g_guest_size, g_spans[i].addr, g_spans[i].dwords, 0, &pkts, &draws, &disp);
        printf("RENDER_FLIP id=%llu buf=%d spans=%u pkts=%u draws=%u dispatches=%u\n", (unsigned long long)(g_flips + 1),
               (int)buffer_index, g_span_count, pkts, draws, disp);
    }
    LiftRenderJob job;
    job.flip_id = __atomic_add_fetch(&g_flips,1,__ATOMIC_RELAXED);
    job.incident_dialog = 0;
    job.buffer_index = buffer_index;
    job.flip_arg = flip_arg;
    job.buffer_addr = explicit_addr ? addr : g_flip_addr;
    g_flip_addr = 0;
    job.span_count = g_span_count;
    for(uint32_t i=0;i<g_span_count;i++) spans[i]=g_spans[i];
    job.spans = spans;
    job.guest = g_guest;
    job.guest_size = g_guest_size;
    LiftRenderSink sink=g_sink; void *user=g_sink_user;
    g_last_span_count = g_span_count;
    g_span_count=0; /* new submissions belong to the next activation */
    lift_mutex_unlock(&g_render_lock);
    lift_sync_assert_unlocked();
#if (defined(ME1_HOST_BENCH) && defined(ME1_JOBDUMP)) || defined(ME1_SWITCH_JOBDUMP)
    if (do_dump) jobdump_write(dump_flip, spans, job.span_count);
#endif
    job.incident_dialog = me1_ime_note_flip ? me1_ime_note_flip(job.flip_id) : 0;
    if (sink && job.guest) sink(&job,user);
    else if (job.incident_dialog)
        lift_incident_note(LIFT_IME_SINK, job.incident_dialog, job.flip_id, LIFT_SINK_NONE, 0);

}

void lift_render_flip(int32_t index,int64_t arg) { render_flip(index,arg,0,0); }
void lift_render_flip_at(int32_t index,int64_t arg,uint64_t addr) { render_flip(index,arg,addr,1); }
