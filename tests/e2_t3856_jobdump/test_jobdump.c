#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include "lift_render_job.h"

extern void *__real_malloc(size_t size);
extern void *__real_calloc(size_t nmemb, size_t size);
extern void *__real_realloc(void *ptr, size_t size);

static int g_track_heap = 0;
static int g_heap_allocs = 0;

void *__wrap_malloc(size_t size) {
    if (g_track_heap) g_heap_allocs++;
    return __real_malloc(size);
}
void *__wrap_calloc(size_t nmemb, size_t size) {
    if (g_track_heap) g_heap_allocs++;
    return __real_calloc(nmemb, size);
}
void *__wrap_realloc(void *ptr, size_t size) {
    if (g_track_heap) g_heap_allocs++;
    return __real_realloc(ptr, size);
}

/* Mocked Switch runtime hooks for lift_capture_context.c + lift_render_job.c */
extern int lift_capture_mark_prepare(unsigned mark, uint64_t ns);
extern void lift_capture_mark_commit(void);
extern int lift_capture_scene_check(unsigned pm4_spans, char *reason, size_t cap);

static int g_capture_io_reports = 0;
static char g_last_io_stage[64] = {0};
static int g_last_capture_scene_ok = -1;
static int g_saw_result_unavail_err = 0;

const char *lift_session_build(void) { return "0123456789abcdef0123456789abcdef"; }
const char *lift_session_run(void) { return "fedcba9876543210fedcba9876543210"; }
void lift_capture_io_report(const char *stage, int err) {
    (void)err;
    g_capture_io_reports++;
    snprintf(g_last_io_stage, sizeof(g_last_io_stage), "%s", stage ? stage : "");
    if (stage && strcmp(stage, "scene_result_unavailable") == 0) g_saw_result_unavail_err = 1;
}
void lift_off_bench_mark(uint64_t ms) { (void)ms; }
void lift_off_bench_finish(const char *reason) { (void)reason; }
uint64_t r0seg_generation_value(void) { return 41ull; }
void lift_r0v3_request_capture(void) {}
int lift_scene_observe(unsigned phase, uint64_t a, uint64_t b, uint64_t c, uint64_t d) {
    (void)phase; (void)a; (void)b; (void)c; (void)d;
    return 0;
}
int lift_capture_exit_error(void) { return 0; }
int lift_capture_exit_active(void) { return 0; }
int lift_capture_exit_closed(void) { return 0; }
int lift_capture_exit_mark_io(uint64_t a, uint64_t b, int c) {
    (void)a; (void)b; (void)c;
    return 0;
}

static int g_session_logs = 0;
static int g_terminal_logs = 0;
static int g_saw_ok_log = 0;
static int g_saw_filter_log = 0;
static int g_saw_low_mem_log = 0;
static int g_saw_size_large_log = 0;
static int g_saw_scene_err_log = 0;
static int g_saw_open_err_log = 0;
static int g_saw_normandy_fallback = 0;
static int g_range_logs = 0;
static int g_progress_logs = 0;
static int g_query_calls = 0;
static unsigned g_last_merged_ranges = 0;
static unsigned g_last_coalesces = 0;

void lift_session_log_line(const char *line) {
    g_session_logs++;
    if (!line) return;
    if (strstr(line, "jobdump_write ok")) g_saw_ok_log = 1;
    if (strstr(line, "jobdump_filter ") && strstr(line, "holes=") && !strstr(line, "holes=0"))
        g_saw_filter_log = 1;
    if (strstr(line, "error=low_mem")) g_saw_low_mem_log = 1;
    if (strstr(line, "error=size_too_large")) g_saw_size_large_log = 1;
    if (strstr(line, "error=scene_unavailable")) g_saw_scene_err_log = 1;
    if (strstr(line, "error=open_failed")) g_saw_open_err_log = 1;
    if (strstr(line, "CAPTURE_SCENE ") && strstr(line, "reason=pm4_valid_fallback") &&
        strstr(line, "acquisition_complete=1")) {
        g_saw_normandy_fallback = 1;
        g_last_capture_scene_ok = 1;
    }
    if (strstr(line, "jobdump_write ranges_merged ")) {
        const char *nr = strstr(line, "nranges=");
        const char *co = strstr(line, "coalesces=");
        if (nr) g_last_merged_ranges = (unsigned)strtoul(nr + 8, NULL, 10);
        if (co) g_last_coalesces = (unsigned)strtoul(co + 10, NULL, 10);
    }
    if (strstr(line, "jobdump_range ")) g_range_logs++;
    if (strstr(line, "jobdump_progress ")) g_progress_logs++;
}

void lift_terminal_record(const char *event, const void *payload, size_t length) {
    (void)event; (void)payload; (void)length;
    g_terminal_logs++;
}

static uint64_t g_guest_base_addr = 0;
static uint64_t g_guest_total_size = 0;
static uint64_t g_hole_start = 0;
static uint64_t g_hole_end = 0;
static uint64_t g_hole2_start = 0;
static uint64_t g_hole2_end = 0;

int lift_jobdump_query_memory(uintptr_t ptr, uint64_t *region_base,
                              uint64_t *region_size, int *readable) {
    g_query_calls++;
    const uint64_t p = (uint64_t)ptr;
    const uint64_t g0 = g_guest_base_addr;
    const uint64_t g1 = g_guest_base_addr + g_guest_total_size;
    if (p < g0 || p >= g1) {
        *region_base = p;
        *region_size = 4096u;
        *readable = 0;
        return 1;
    }
    const uint64_t off = p - g0;
    if (g_hole_end > g_hole_start && off >= g_hole_start && off < g_hole_end) {
        *region_base = g0 + g_hole_start;
        *region_size = g_hole_end - g_hole_start;
        *readable = 0;
        return 1;
    }
    if (g_hole2_end > g_hole2_start && off >= g_hole2_start && off < g_hole2_end) {
        *region_base = g0 + g_hole2_start;
        *region_size = g_hole2_end - g_hole2_start;
        *readable = 0;
        return 1;
    }
    uint64_t seg_start = 0;
    uint64_t seg_end = g_guest_total_size;
    if (g_hole_end > g_hole_start) {
        if (off < g_hole_start && g_hole_start < seg_end) seg_end = g_hole_start;
        else if (off >= g_hole_end && g_hole_end > seg_start) seg_start = g_hole_end;
    }
    if (g_hole2_end > g_hole2_start) {
        if (off < g_hole2_start && g_hole2_start < seg_end) seg_end = g_hole2_start;
        else if (off >= g_hole2_end && g_hole2_end > seg_start) seg_start = g_hole2_end;
    }
    *region_base = g0 + seg_start;
    *region_size = seg_end - seg_start;
    *readable = 1;
    return 1;
}

static uint64_t g_mock_total_mem = 9596567552ULL;
static uint64_t g_mock_free_mem = 4018176ULL; /* ~3.83 MiB observed in real Normandy run */
static int g_mock_scene_ok = 1;

int lift_jobdump_query_free_mem(uint64_t *total_out, uint64_t *used_out, uint64_t *free_out) {
    *total_out = g_mock_total_mem;
    *free_out = g_mock_free_mem;
    *used_out = (g_mock_total_mem > g_mock_free_mem) ? (g_mock_total_mem - g_mock_free_mem) : 0;
    return 1;
}

int lift_jobdump_scene_available(char *reason, size_t cap) {
    if (!g_mock_scene_ok) {
        snprintf(reason, cap, "mock_no_scene");
        return 0;
    }
    snprintf(reason, cap, "mock_ok");
    return 1;
}

static uint32_t *emit_set_sh(uint32_t *p, uint32_t reg_rel, uint32_t count, const uint32_t *vals) {
    *p++ = (3u << 30) | (count << 16) | (0x76u << 8);
    *p++ = reg_rel & 0xffffu;
    for (uint32_t i = 0; i < count; ++i) *p++ = vals[i];
    return p;
}

static uint32_t *emit_set_ctx(uint32_t *p, uint32_t reg_rel, uint32_t count, const uint32_t *vals) {
    *p++ = (3u << 30) | (count << 16) | (0x69u << 8);
    *p++ = reg_rel & 0xffffu;
    for (uint32_t i = 0; i < count; ++i) *p++ = vals[i];
    return p;
}

static void check_me1cap_list(const char *path, uint64_t hole1_s, uint64_t hole1_e,
                                uint64_t hole2_s, uint64_t hole2_e,
                                const uint64_t *must_contain, size_t n_contain,
                                const uint64_t *must_exclude, size_t n_exclude) {
    struct stat sb;
    assert(stat(path, &sb) == 0 && sb.st_size > 24);
    FILE *f = fopen(path, "rb");
    assert(f != NULL);
    uint32_t hdr[6] = {0};
    assert(fread(hdr, sizeof(hdr), 1, f) == 1);
    assert(hdr[0] == 0x4631454du && hdr[1] == 0x454d4152u && hdr[2] == 1u);
    assert(hdr[3] >= 1u && hdr[4] >= 1u);
    for (uint32_t i = 0; i < hdr[3]; ++i) {
        uint64_t submit[4] = {0};
        assert(fread(submit, sizeof(submit), 1, f) == 1);
    }
    int found[32] = {0};
    assert(n_contain <= 32u);
    for (uint32_t i = 0; i < hdr[4]; ++i) {
        uint64_t rg[2] = {0};
        assert(fread(rg, sizeof(rg), 1, f) == 1);
        assert(rg[1] > 0);
        if (hole1_e > hole1_s) assert(rg[0] + rg[1] <= hole1_s || rg[0] >= hole1_e);
        if (hole2_e > hole2_s) assert(rg[0] + rg[1] <= hole2_s || rg[0] >= hole2_e);
        for (size_t k = 0; k < n_contain; ++k) {
            if (must_contain[k] >= rg[0] && must_contain[k] < rg[0] + rg[1]) found[k] = 1;
        }
        for (size_t k = 0; k < n_exclude; ++k) {
            assert(!(must_exclude[k] >= rg[0] && must_exclude[k] < rg[0] + rg[1]));
        }
        assert(fseeko(f, (off_t)rg[1], SEEK_CUR) == 0);
    }
    for (size_t k = 0; k < n_contain; ++k) {
        if (found[k] != 1) {
            printf("  MISSING must_contain[%zu]=0x%llx\n", k, (unsigned long long)must_contain[k]);
        }
        assert(found[k] == 1);
    }
    assert(ftello(f) == sb.st_size);
    fclose(f);
}

static void check_me1cap_ranges(const char *path, uint64_t hole1_s, uint64_t hole1_e,
                                uint64_t hole2_s, uint64_t hole2_e,
                                uint64_t must_contain_a, uint64_t must_exclude_a) {
    check_me1cap_list(path, hole1_s, hole1_e, hole2_s, hole2_e,
                      must_contain_a ? &must_contain_a : NULL, must_contain_a ? 1u : 0u,
                      must_exclude_a ? &must_exclude_a : NULL, must_exclude_a ? 1u : 0u);
}

int main(void) {
    /* 3 GiB sparse guest reservation so >2 GiB range tests work without RAM bloat */
    const uint64_t guest_size = 0xC0000000ull;
    uint8_t *guest = (uint8_t *)mmap(NULL, (size_t)guest_size, PROT_READ | PROT_WRITE,
                                     MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    assert(guest != MAP_FAILED);
    g_guest_base_addr = (uint64_t)(uintptr_t)guest;
    g_guest_total_size = guest_size;

    long page_sz_l = sysconf(_SC_PAGESIZE);
    assert(page_sz_l > 0);
    const uint64_t page_sz = (uint64_t)page_sz_l;

    /* Put two PROT_NONE holes:
     * - hole1 inside DmaData/IB stream at 0x05000000 (skip cleanly without crashing)
     * - hole2 at 0x20040000 inside a 72 MiB referenced resource buffer (splits & triggers >=64 MiB progress) */
    g_hole_start = 0x05000000ull;
    g_hole_end = g_hole_start + page_sz;
    assert(mprotect(guest + g_hole_start, (size_t)page_sz, PROT_NONE) == 0);

    g_hole2_start = 0x20040000ull;
    g_hole2_end = g_hole2_start + page_sz;
    assert(mprotect(guest + g_hole2_start, (size_t)page_sz, PROT_NONE) == 0);

    /* Unreferenced 0x4f000000 / 0x6a000000 sentinel: MUST NOT be captured blindly */
    const uint64_t unref_4f = 0x4f001000ull;

    /* Valid shaders with OrbShdr trailer */
    const uint64_t vs_code = 0x01000000ull;
    const uint64_t ps_code = 0x01010000ull;
    memcpy(guest + vs_code + 256, "OrbShdr", 8);
    memcpy(guest + ps_code + 256, "OrbShdr", 8);

    /* ColorBuffer0 (0x02000000) and DepthBuffer (0x02400000) */
    const uint64_t cb0_addr = 0x02000000ull;
    const uint64_t db_addr = 0x02400000ull;

    /* SRT at 0x03000000 containing a T# texture (at 0x04000000) and a V# buffer (72 MiB at 0x20000000 covering hole2) */
    const uint64_t srt_addr = 0x03000000ull;
    const uint64_t tex_addr = 0x04000000ull;
    const uint64_t big_vb_addr = 0x20000000ull;
    uint32_t *srt = (uint32_t *)(void *)(guest + srt_addr);
    /* T# at srt[0..7]: type=8 (2D), dfmt=10 (8_8_8_8), width=63 (64px), height=63 (64px), pitch=63 */
    srt[0] = (uint32_t)(tex_addr >> 8);
    srt[1] = (10u << 20) | (uint32_t)(((tex_addr >> 8) >> 32) & 0x3fu);
    srt[2] = (63u << 14) | 63u;
    srt[3] = (8u << 28);
    srt[4] = (63u << 13);
    srt[5] = 0u;
    srt[6] = 0u;
    srt[7] = 0u;
    /* V# at srt[8..11]: type=0, stride=16, 64 MiB at 0x20000000 covering hole2 */
    srt[8] = (uint32_t)(big_vb_addr & 0xffffffffu);
    srt[9] = (16u << 16) | (uint32_t)((big_vb_addr >> 32) & 0xffu);
    srt[10] = (64u * 1024u * 1024u) / 16u;
    srt[11] = (4u << 12); /* dfmt=4, type=0, padding=0 */
    /* V# at srt[12..15]: type=0, stride=16, 16 MiB at 0x25000000 so total >= 64 MiB for progress log */
    const uint64_t vb2_addr = 0x25000000ull;
    srt[12] = (uint32_t)(vb2_addr & 0xffffffffu);
    srt[13] = (16u << 16) | (uint32_t)((vb2_addr >> 32) & 0xffu);
    srt[14] = (16u * 1024u * 1024u) / 16u;
    srt[15] = (4u << 12);

    /* Nested IB at 0x04100000 */
    const uint64_t ib_addr = 0x04100000ull;
    const uint64_t idx_addr = 0x04200000ull;
    uint32_t *ib = (uint32_t *)(void *)(guest + ib_addr);
    uint32_t *ib_end = ib;
    uint32_t sh_ps[2] = {(uint32_t)(ps_code >> 8), 0};
    uint32_t sh_vs[2] = {(uint32_t)(vs_code >> 8), 0};
    uint32_t ud_ps[2] = {(uint32_t)(srt_addr & 0xffffffffu), (uint32_t)(srt_addr >> 32)};
    ib_end = emit_set_sh(ib_end, 0x08u, 2u, sh_ps);
    ib_end = emit_set_sh(ib_end, 0x0cu, 2u, ud_ps);
    ib_end = emit_set_sh(ib_end, 0x48u, 2u, sh_vs);
    uint32_t cb0[6] = {(uint32_t)(cb0_addr >> 8), 7u, 15u, 0u, (10u << 2), 0u};
    ib_end = emit_set_ctx(ib_end, 0x318u, 6u, cb0);
    uint32_t db[8] = {3u, 0u, (uint32_t)(db_addr >> 8), 0u, (uint32_t)(db_addr >> 8), 0u, (7u << 11) | 7u, 15u};
    ib_end = emit_set_ctx(ib_end, 0x010u, 8u, db);
    /* DmaData touching hole1 region (starting just before hole1, 64 KiB) */
    *ib_end++ = (3u << 30) | (5u << 16) | (0x50u << 8);
    *ib_end++ = 0u; /* src_sel=0, dst_sel=0 */
    *ib_end++ = (uint32_t)((g_hole_start - 4096u) & 0xffffffffu);
    *ib_end++ = 0u;
    *ib_end++ = (uint32_t)((0x05100000ull) & 0xffffffffu);
    *ib_end++ = 0u;
    *ib_end++ = 65536u;
    /* DrawIndex2 referencing idx_addr */
    *ib_end++ = (3u << 30) | (4u << 16) | (0x27u << 8);
    *ib_end++ = 36u;
    *ib_end++ = (uint32_t)(idx_addr & 0xffffffffu);
    *ib_end++ = (uint32_t)(idx_addr >> 32);
    *ib_end++ = 36u;
    *ib_end++ = 0u;

    /* Root PM4 stream at 0x00100000 invoking IB plus a bad IB inside PROT_NONE (hole1) */
    const uint64_t pm4_addr = 0x00100000ull;
    uint32_t *pm4 = (uint32_t *)(void *)(guest + pm4_addr);
    uint32_t dw = 0;
    pm4[dw++] = (3u << 30) | (2u << 16) | (0x3fu << 8);
    pm4[dw++] = (uint32_t)(ib_addr & 0xffffffffu);
    pm4[dw++] = (uint32_t)(ib_addr >> 32);
    pm4[dw++] = (uint32_t)(ib_end - ib);
    /* Bad IB pointing right into PROT_NONE hole1: walker must NOT segfault */
    pm4[dw++] = (3u << 30) | (2u << 16) | (0x3fu << 8);
    pm4[dw++] = (uint32_t)(g_hole_start & 0xffffffffu);
    pm4[dw++] = (uint32_t)(g_hole_start >> 32);
    pm4[dw++] = 64u;

    char dir_tmpl[] = "/tmp/me1_t3874_XXXXXX";
    char *dir = mkdtemp(dir_tmpl);
    assert(dir != NULL);

    setenv("ME1_JOBDUMP", "1", 1);
    setenv("ME1_JOBDUMP_DIR", dir, 1);
    setenv("ME1_JOBDUMP_FLIPS", "1+2+3+4+5", 1);

    lift_render_set_guest(guest, guest_size);

    /* Pre-check Normandy fallback via lift_capture_context.c:
     * With 0 PM4 spans and lift_scene_result == NULL -> unavailable;
     * With pm4_spans > 0 and lift_scene_result == NULL -> no false scene_result_unavailable error! */
    char check_reason[64] = {0};
    assert(lift_capture_scene_check(0u, check_reason, sizeof(check_reason)) == 0);
    lift_render_note_pm4(pm4_addr, dw);
    assert(lift_capture_mark_prepare(1u, 123456789ULL) == 1);
    lift_capture_mark_commit();
    assert(g_saw_normandy_fallback == 1);
    assert(g_saw_result_unavail_err == 0);
    assert(lift_capture_scene_check(1u, check_reason, sizeof(check_reason)) == 1);

    /* CASE 1a & 3: Flip 1 with ~3.83 MiB free (4018176 B) + PROT_NONE holes + 0 heap allocs */
    g_mock_free_mem = 4018176ULL;
    g_mock_scene_ok = 1;
    g_heap_allocs = 0;
    g_track_heap = 1;
    lift_render_flip(0, 0);
    g_track_heap = 0;

    char status[128] = {0};
    int st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 1a (~3.83 MiB free + Case 3 PROT_NONE): st=%d msg='%s' heap_allocs=%d progress=%d\n",
           st, status, g_heap_allocs, g_progress_logs);
    assert(st == 2);
    assert(g_heap_allocs == 0);
    assert(g_saw_ok_log == 1);
    assert(g_saw_filter_log == 1);
    assert(g_progress_logs >= 1);
    assert(g_query_calls > 0);
    char cap1[512];
    snprintf(cap1, sizeof(cap1), "%s/flip_001.me1cap", dir);
    check_me1cap_ranges(cap1, g_hole_start, g_hole_end, g_hole2_start, g_hole2_end, tex_addr, unref_4f);
    unlink(cap1);

    /* CASE 1b: <1 MiB free (512 KiB) rejects cleanly without crashing or creating file */
    g_mock_free_mem = 512ULL << 10;
    lift_render_note_pm4(pm4_addr, dw);
    lift_render_flip(0, 0);
    st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 1b (<1 MiB free): st=%d msg='%s'\n", st, status);
    assert(st == -1);
    assert(strstr(status, "poca mem libre") != NULL);
    assert(g_saw_low_mem_log == 1);
    char cap2[512];
    snprintf(cap2, sizeof(cap2), "%s/flip_002.me1cap", dir);
    assert(access(cap2, F_OK) != 0);

    /* CASE 2: >1.5 GiB range via DrawIndex2 rejects BEFORE opening file */
    g_mock_free_mem = 4018176ULL;
    const uint64_t pm4_2_addr = 0x00200000ull;
    const uint64_t giant_addr = 0x30000000ull; /* 0x30000000 + 0x88000000 = 0xB8000000 < 3 GiB guest_size */
    uint32_t *pm4_2 = (uint32_t *)(void *)(guest + pm4_2_addr);
    uint32_t dw2 = 0;
    pm4_2[dw2++] = (3u << 30) | (4u << 16) | (0x27u << 8);
    pm4_2[dw2++] = 0x44000000u;
    pm4_2[dw2++] = (uint32_t)(giant_addr & 0xffffffffu);
    pm4_2[dw2++] = (uint32_t)(giant_addr >> 32);
    pm4_2[dw2++] = 0x44000000u; /* 0x44000000 * 2 = 2.125 GiB */
    pm4_2[dw2++] = 0u;
    lift_render_note_pm4(pm4_2_addr, dw2);
    lift_render_flip(0, 0);
    st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 2 (>2 GiB range): st=%d msg='%s'\n", st, status);
    assert(st == -1);
    assert(strstr(status, "tamano excesivo") != NULL);
    assert(g_saw_size_large_log == 1);
    char cap3[512];
    snprintf(cap3, sizeof(cap3), "%s/flip_003.me1cap", dir);
    assert(access(cap3, F_OK) != 0);

    /* CASE 4a: Scene unavailable -> ERROR + motivo, game continues */
    g_mock_scene_ok = 0;
    lift_render_note_pm4(pm4_addr, dw);
    lift_render_flip(0, 0);
    st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 4a (scene unavailable): st=%d msg='%s'\n", st, status);
    assert(st == -1);
    assert(strstr(status, "sin escena") != NULL);
    assert(g_saw_scene_err_log == 1);
    char cap4[512];
    snprintf(cap4, sizeof(cap4), "%s/flip_004.me1cap", dir);
    assert(access(cap4, F_OK) != 0);

    /* CASE 4b: File open/write error -> ERROR + motivo, game continues */
    g_mock_scene_ok = 1;
    setenv("ME1_JOBDUMP_DIR", "/nonexistent_dir_t3874_test", 1);
    lift_render_note_pm4(pm4_addr, dw);
    lift_render_flip(0, 0);
    st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 4b (open/write error): st=%d msg='%s'\n", st, status);
    assert(st == -1);
    assert(strstr(status, "fallo abrir") != NULL);
    assert(g_saw_open_err_log == 1);

    /* Verify game still flips cleanly afterwards */
    lift_render_flip(0, 0);
    assert(lift_render_flips() == 6ull);

    /* CASE 5: >40,000 repeated/overlapping/4KiB-adjacent PM4 references in 1 flip (0 errors, 0 heap allocs) */
    const uint64_t pm4_5_addr = 0x10000000ull;
    uint32_t *pm4_5 = (uint32_t *)(void *)(guest + pm4_5_addr);
    uint32_t dw5 = 0;
    const uint32_t n_refs = 45000u;
    for (uint32_t i = 0; i < n_refs; ++i) {
        const uint64_t ref_addr = ((i & 1u) == 0u)
            ? (0x11000000ull + (uint64_t)((i >> 1) % 18000u) * 1024ull)
            : (0x13000000ull + (uint64_t)((i >> 1) % 200u) * 8192ull);
        pm4_5[dw5++] = (3u << 30) | (4u << 16) | (0x27u << 8);
        pm4_5[dw5++] = 256u;
        pm4_5[dw5++] = (uint32_t)(ref_addr & 0xffffffffu);
        pm4_5[dw5++] = (uint32_t)(ref_addr >> 32);
        pm4_5[dw5++] = 256u;
        pm4_5[dw5++] = 0u;
    }
    setenv("ME1_JOBDUMP_DIR", dir, 1);
    setenv("ME1_JOBDUMP_FLIPS", "1+2+3+4+5+7", 1);
    g_saw_ok_log = 0;
    g_last_merged_ranges = 0;
    g_last_coalesces = 0;
    g_heap_allocs = 0;
    g_track_heap = 1;
    lift_render_note_pm4(pm4_5_addr, dw5);
    lift_render_flip(0, 0);
    g_track_heap = 0;
    st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 5 (>40k PM4 refs coalesced): st=%d msg='%s' merged=%u coalesces=%u heap_allocs=%d\n",
           st, status, g_last_merged_ranges, g_last_coalesces, g_heap_allocs);
    assert(st == 2);
    assert(g_heap_allocs == 0);
    assert(g_saw_ok_log == 1);
    assert(g_last_coalesces >= 2u);
    assert(g_last_merged_ranges > 0u && g_last_merged_ranges <= 205u);
    assert(lift_render_flips() == 7ull);
    char cap7[512];
    snprintf(cap7, sizeof(cap7), "%s/flip_007.me1cap", dir);
    check_me1cap_ranges(cap7, g_hole_start, g_hole_end, g_hole2_start, g_hole2_end, 0x11000000ull, unref_4f);
    unlink(cap7);

    /* CASE 6: giant false-positive T#/V#, depth=1 SRT cap, and >1000 repeated ptrs/shaders (0 heap allocs) */
    const uint64_t srt6_addr = 0x52000000ull;
    const uint64_t srt6_sub_addr = 0x52004000ull;
    const uint64_t valid_t_addr = 0x5c000000ull;
    const uint64_t valid_v_addr = 0x5d000000ull;
    const uint64_t depth2_addr = 0x5e000000ull;
    const uint64_t false_addrs[8] = {
        0x54000000ull, /* T# width=16384 */
        0x55000000ull, /* T# height=16384 */
        0x56000000ull, /* T# depth3d=512 */
        0x57000000ull, /* T# slices=128 */
        0x58000000ull, /* T# last_lvl=14 */
        0x59000000ull, /* T# tex_bytes=256 MiB */
        0x5a000000ull, /* V# stride=8192 */
        0x5b000000ull  /* V# buf_bytes=128 MiB */
    };
    uint32_t *srt6 = (uint32_t *)(void *)(guest + srt6_addr);
    uint32_t s6 = 0;
    /* 6 giant false T# */
    for (int f = 0; f < 6; ++f) {
        const uint64_t a = false_addrs[f];
        uint32_t w2 = (63u << 14) | 63u;
        uint32_t w3 = (8u << 28) | 0xfacu;
        uint32_t w4 = (63u << 13);
        uint32_t w5 = 0u;
        if (f == 0) { w2 = (63u << 14) | 16383u; }
        else if (f == 1) { w2 = (16383u << 14) | 63u; }
        else if (f == 2) { w4 = (63u << 13) | 511u; }
        else if (f == 3) { w5 = (127u << 13); }
        else if (f == 4) { w3 = (8u << 28) | (14u << 16) | 0xfacu; }
        else if (f == 5) { w2 = (8191u << 14) | 8191u; w4 = (8191u << 13); }
        srt6[s6++] = (uint32_t)(a >> 8);
        srt6[s6++] = (10u << 20) | (uint32_t)(((a >> 8) >> 32) & 0x3fu);
        srt6[s6++] = w2;
        srt6[s6++] = w3;
        srt6[s6++] = w4;
        srt6[s6++] = w5;
        srt6[s6++] = 0u;
        srt6[s6++] = 0u;
    }
    /* 2 giant false V# */
    srt6[s6++] = (uint32_t)(false_addrs[6] & 0xffffffffu);
    srt6[s6++] = (8192u << 16) | (uint32_t)((false_addrs[6] >> 32) & 0xffu);
    srt6[s6++] = 16u;
    srt6[s6++] = (4u << 12);
    srt6[s6++] = (uint32_t)(false_addrs[7] & 0xffffffffu);
    srt6[s6++] = (1024u << 16) | (uint32_t)((false_addrs[7] >> 32) & 0xffu);
    srt6[s6++] = (128u * 1024u * 1024u) / 1024u + 0x100u; /* >128 MiB, non-zero pad0 byte */
    srt6[s6++] = (4u << 12);
    /* Valid T# (64x64) + valid V# (4 KiB) */
    srt6[s6++] = (uint32_t)(valid_t_addr >> 8);
    srt6[s6++] = (10u << 20) | (uint32_t)(((valid_t_addr >> 8) >> 32) & 0x3fu);
    srt6[s6++] = (63u << 14) | 63u;
    srt6[s6++] = (8u << 28) | 0xfacu;
    srt6[s6++] = (63u << 13);
    srt6[s6++] = 0u;
    srt6[s6++] = 0u;
    srt6[s6++] = 0u;
    srt6[s6++] = (uint32_t)(valid_v_addr & 0xffffffffu);
    srt6[s6++] = (16u << 16) | (uint32_t)((valid_v_addr >> 32) & 0xffu);
    srt6[s6++] = 256u;
    srt6[s6++] = (4u << 12);
    /* Depth-1 pointer to srt6_sub; srt6_sub contains depth-2 pointer to depth2_addr (must NOT be captured) */
    srt6[s6++] = (uint32_t)(srt6_sub_addr & 0xffffffffu);
    srt6[s6++] = (uint32_t)(srt6_sub_addr >> 32);
    uint32_t *srt6_sub = (uint32_t *)(void *)(guest + srt6_sub_addr);
    srt6_sub[0] = (uint32_t)(depth2_addr & 0xffffffffu);
    srt6_sub[1] = (uint32_t)(depth2_addr >> 32);

    /* 200 unique shaders + 1200 unique pointers repeated across draws */
    for (uint32_t s = 0; s < 200u; ++s) {
        const uint64_t sc = 0x68000000ull + (uint64_t)s * 0x10000ull;
        memcpy(guest + sc + 256u, "OrbShdr", 8u);
    }
    const uint64_t pm4_6_addr = 0x50000000ull;
    uint32_t *pm4_6 = (uint32_t *)(void *)(guest + pm4_6_addr);
    uint32_t *p6 = pm4_6;
    uint32_t ud6[4] = {(uint32_t)(srt6_addr & 0xffffffffu), (uint32_t)(srt6_addr >> 32), 0u, 0u};
    p6 = emit_set_sh(p6, 0x08u, 2u, sh_ps);
    p6 = emit_set_sh(p6, 0x0cu, 4u, ud6);
    *p6++ = (3u << 30) | (4u << 16) | (0x27u << 8);
    *p6++ = 4u; *p6++ = (uint32_t)(idx_addr & 0xffffffffu); *p6++ = (uint32_t)(idx_addr >> 32); *p6++ = 4u; *p6++ = 0u;
    for (uint32_t r = 0; r < 3u; ++r) {
        for (uint32_t k = 0; k < 1200u; ++k) {
            const uint64_t sc = 0x68000000ull + (uint64_t)(k % 200u) * 0x10000ull;
            const uint64_t ptr_k = 0x60000000ull + (uint64_t)k * 0x4000ull;
            uint32_t sh_k[2] = {(uint32_t)(sc >> 8), (uint32_t)((sc >> 40) & 0xffu)};
            uint32_t ud_k[3] = {(uint32_t)(ptr_k & 0xffffffffu), (uint32_t)(ptr_k >> 32), r};
            p6 = emit_set_sh(p6, 0x08u, 2u, sh_k);
            p6 = emit_set_sh(p6, 0x0cu, 3u, ud_k);
            for (int dup = 0; dup < 2; ++dup) {
                *p6++ = (3u << 30) | (4u << 16) | (0x27u << 8);
                *p6++ = 4u; *p6++ = (uint32_t)(idx_addr & 0xffffffffu); *p6++ = (uint32_t)(idx_addr >> 32); *p6++ = 4u; *p6++ = 0u;
            }
        }
    }
    setenv("ME1_JOBDUMP_DIR", dir, 1);
    setenv("ME1_JOBDUMP_FLIPS", "1+2+3+4+5+7+8", 1);
    g_saw_ok_log = 0;
    g_last_merged_ranges = 0;
    g_heap_allocs = 0;
    g_track_heap = 1;
    lift_render_note_pm4(pm4_6_addr, (uint32_t)(p6 - pm4_6));
    lift_render_flip(0, 0);
    g_track_heap = 0;
    st = lift_jobdump_get_status(status, sizeof(status));
    printf("CASE 6 (false T#/V# + >1000 ptrs/shaders): st=%d msg='%s' merged=%u heap_allocs=%d\n",
           st, status, g_last_merged_ranges, g_heap_allocs);
    assert(st == 2);
    assert(g_heap_allocs == 0);
    assert(g_saw_ok_log == 1);
    assert(lift_render_flips() == 8ull);
    char cap8[512];
    snprintf(cap8, sizeof(cap8), "%s/flip_008.me1cap", dir);
    const uint64_t must_c6[5] = {
        valid_t_addr, valid_v_addr, srt6_sub_addr,
        0x60000000ull + 1199ull * 0x4000ull,
        0x68000000ull + 199ull * 0x10000ull
    };
    const uint64_t must_x6[10] = {
        false_addrs[0], false_addrs[1], false_addrs[2], false_addrs[3],
        false_addrs[4], false_addrs[5], false_addrs[6], false_addrs[7],
        depth2_addr, unref_4f
    };
    check_me1cap_list(cap8, g_hole_start, g_hole_end, g_hole2_start, g_hole2_end,
                      must_c6, 5u, must_x6, 10u);
    unlink(cap8);

    rmdir(dir);
    mprotect(guest + g_hole_start, (size_t)page_sz, PROT_READ | PROT_WRITE);
    mprotect(guest + g_hole2_start, (size_t)page_sz, PROT_READ | PROT_WRITE);
    munmap(guest, (size_t)guest_size);
    printf("ALL 6 SCENARIOS PASS (flips=%llu)\n", (unsigned long long)lift_render_flips());
    return 0;
}
