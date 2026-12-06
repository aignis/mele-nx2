#include <switch.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <malloc.h>

/**
 * Standalone R0 PM4 replay harness driving libvideocore-t3602.a directly
 * from a captured ME1FRAME v1 file (sdmc:/me1/r0-normandy.me1cap).
 */

typedef struct { uint64_t guest_addr; const uint32_t *words; uint32_t dwords; } LiftVcSpan;
typedef struct { uint32_t pixel_format, tiling_mode, width, height, pitch; } LiftVcBufferAttr;
typedef struct {
    uint64_t frames, F_ns, R_cp_ns, S_scan_ns, S_upload_ns, W_drain_ns, W_finish_ns,
             api_fail, api_wait_ns, bytes_hashed, invalidations, gen_skips,
             scan_unmapped, never_gpu_modified, upload_unscanned;
} LiftVcProfile;

extern int lift_vc_bridge_start(void *window, uint32_t width, uint32_t height, void *guest, size_t guest_size);
extern int lift_vc_bridge_submit(const LiftVcSpan *dcb, uint32_t dcb_count,
                                 const LiftVcSpan *ccb, uint32_t ccb_count,
                                 uint32_t buffer_index, uint64_t flip_arg);
extern void lift_vc_bridge_stop(void);
extern int lift_vc_register_buffers(uint32_t start_index, uint32_t count,
                                    const uint64_t *addrs, const LiftVcBufferAttr *attr);
extern int lift_vc_present(uint32_t buffer_index, uint64_t flip_arg);
extern int lift_vc_profile_snapshot(LiftVcProfile *out);
extern void t497_cp_counters(uint64_t *out, size_t count);
extern void t8_phase0_counters(uint64_t *out, size_t count);
extern void r0p_configure(unsigned mode);
extern void r0p_begin(const char *prefix);
extern void r0p_frame(void);
extern void r0p_end(void);
extern void r0s_configure(unsigned log_period, uint64_t seed);
extern void r0s_begin_capture(const char *prefix, unsigned enabled);
extern void r0fn_configure(unsigned enabled);
extern void r0fn_begin(const char *path);
extern void r0fn_end(void);
extern int r0fn_closed_ok(void);

#ifndef R0FN_ENABLED
#define R0FN_ENABLED 0
#endif

#if R0FN_ENABLED
#define R0_REPLAY_META_PATH "sdmc:/me1/r0-replay-on.meta.json"
#define R0_REPLAY_PROF_PREFIX "sdmc:/me1/r0-replay-on-prof"
#else
#define R0_REPLAY_META_PATH "sdmc:/me1/r0-replay-off.meta.json"
#define R0_REPLAY_PROF_PREFIX "sdmc:/me1/r0-replay-off-prof"
#endif

#define ME1_GUEST_SIZE (3584ull << 20)
#define MAX_BRIDGE_SPANS 256u

int lift_diag_enabled(void) { return 0; }
int lift_boot_debug(void) { return 0; }
void lift_overlay_log(const char *fmt, ...) { (void)fmt; }
void lift_incident_note(const char *msg) { (void)msg; }
void pf_switch_failure(const char *msg) { (void)msg; }
void lift_async_present_handoff(void) {}

typedef struct {
    uint64_t addr;
    uint64_t bytes;
    uint64_t unk0;
    uint64_t unk1;
} CapSpan;

static void count_pm4(const uint8_t *guest, uint64_t size, uint64_t addr, uint64_t dwords,
                      int depth, uint32_t *pkts, uint32_t *draws, uint32_t *disp) {
    if (depth > 4 || addr + dwords * 4 > size) return;
    const uint32_t *c = (const uint32_t *)(const void *)(guest + addr);
    const uint32_t *end = c + dwords;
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
            count_pm4(guest, size, c[1] | ((uint64_t)(c[2] & 0xffff) << 32), c[3] & 0xfffff,
                      depth + 1, pkts, draws, disp);
        c += 1 + n;
    }
}

static int submit_frame(const LiftVcSpan *dcb, const LiftVcSpan *ccb, uint32_t span_count,
                        uint32_t buf_idx, uint64_t flip_arg) {
    for (uint32_t off = 0; off < span_count; off += MAX_BRIDGE_SPANS) {
        uint32_t chunk = span_count - off;
        if (chunk > MAX_BRIDGE_SPANS) chunk = MAX_BRIDGE_SPANS;
        if (lift_vc_bridge_submit(dcb + off, chunk, ccb + off, chunk, buf_idx, flip_arg) != 0)
            return -1;
    }
    return lift_vc_present(buf_idx, flip_arg);
}

typedef struct {
    unsigned route;
    unsigned opcode;
    uint64_t value;
    uint64_t extra;
} TopEntry;

static int cmp_top_desc(const void *a, const void *b) {
    const TopEntry *ea = (const TopEntry *)a;
    const TopEntry *eb = (const TopEntry *)b;
    if (eb->value > ea->value) return 1;
    if (eb->value < ea->value) return -1;
    return 0;
}

static size_t parse_r0p_top20(const char *path, TopEntry *out, size_t max_out) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0 || sz > (16L << 20)) { fclose(f); return 0; }
    char *buf = (char *)malloc((size_t)sz + 1);
    if (!buf) { fclose(f); return 0; }
    size_t rd = fread(buf, 1, (size_t)sz, f);
    fclose(f);
    buf[rd] = '\0';

    /* Aggregate exclusive (self) wall ns by (route, opcode): 4 routes * 258 opcodes. */
    uint64_t *bins = (uint64_t *)calloc(4u * 258u, sizeof(uint64_t));
    uint64_t *segs = (uint64_t *)calloc(4u * 258u, sizeof(uint64_t));
    if (!bins || !segs) { free(bins); free(segs); free(buf); return 0; }

    const char *rows_p = strstr(buf, "\"rows\":[");
    const char *frames_p = rows_p ? strstr(rows_p, "],\"frames\":[") : NULL;
    if (rows_p && frames_p) {
        const char *p = rows_p + 8;
        while (p < frames_p) {
            const char *obj = strchr(p, '{');
            if (!obj || obj >= frames_p) break;
            const char *end = strchr(obj, '}');
            if (!end || end >= frames_p) break;
            unsigned route = 0, opcode = 257;
            unsigned long long ns = 0, s = 0;
            const char *rp = strstr(obj, "\"route\":");
            const char *op = strstr(obj, "\"opcode\":");
            const char *np = strstr(obj, "\"ns\":");
            const char *sp = strstr(obj, "\"segments\":");
            if (rp && rp < end) route = (unsigned)strtoul(rp + 8, NULL, 10);
            if (op && op < end) opcode = (unsigned)strtoul(op + 9, NULL, 10);
            if (np && np < end) ns = strtoull(np + 5, NULL, 10);
            if (sp && sp < end) s = strtoull(sp + 11, NULL, 10);
            if (route < 4u && opcode < 258u) {
                size_t k = (size_t)route * 258u + opcode;
                bins[k] += ns;
                segs[k] += s;
            }
            p = end + 1;
        }
    }

    size_t n = 0;
    TopEntry *all = (TopEntry *)malloc(4u * 258u * sizeof(TopEntry));
    if (all) {
        for (unsigned r = 0; r < 4u; ++r) {
            for (unsigned o = 0; o < 258u; ++o) {
                size_t k = (size_t)r * 258u + o;
                if (bins[k] > 0) {
                    all[n++] = (TopEntry){r, o, bins[k], segs[k]};
                }
            }
        }
        qsort(all, n, sizeof(TopEntry), cmp_top_desc);
        if (n > max_out) n = max_out;
        memcpy(out, all, n * sizeof(TopEntry));
        free(all);
    }
    free(bins);
    free(segs);
    free(buf);
    return n;
}

static size_t parse_r0s_top20(const char *path, TopEntry *out, size_t max_out, uint64_t *out_freq_hz) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0 || sz > (16L << 20)) { fclose(f); return 0; }
    char *buf = (char *)malloc((size_t)sz + 1);
    if (!buf) { fclose(f); return 0; }
    size_t rd = fread(buf, 1, (size_t)sz, f);
    fclose(f);
    buf[rd] = '\0';

    const char *fp = strstr(buf, "\"frequency_hz\":");
    if (fp && out_freq_hz) *out_freq_hz = strtoull(fp + 15, NULL, 10);

    size_t n = 0;
    TopEntry *all = (TopEntry *)malloc(4u * 258u * sizeof(TopEntry));
    const char *ops_p = strstr(buf, "\"opcodes\":[");
    const char *obs_p = ops_p ? strstr(ops_p, "],\"observations\":[") : NULL;
    if (all && ops_p && obs_p) {
        const char *p = ops_p + 11;
        while (p < obs_p && n < 4u * 258u) {
            const char *obj = strchr(p, '{');
            if (!obj || obj >= obs_p) break;
            const char *end = strchr(obj, '}');
            if (!end || end >= obs_p) break;
            unsigned route = 0, opcode = 257;
            unsigned long long ticks = 0, valid = 0;
            const char *rp = strstr(obj, "\"route\":");
            const char *op = strstr(obj, "\"opcode\":");
            const char *tp = strstr(obj, "\"observed_cpu_ticks\":");
            const char *vp = strstr(obj, "\"valid\":");
            if (rp && rp < end) route = (unsigned)strtoul(rp + 8, NULL, 10);
            if (op && op < end) opcode = (unsigned)strtoul(op + 9, NULL, 10);
            if (tp && tp < end) ticks = strtoull(tp + 21, NULL, 10);
            if (vp && vp < end) valid = strtoull(vp + 8, NULL, 10);
            if (ticks > 0) {
                all[n++] = (TopEntry){route, opcode, ticks, valid};
            }
            p = end + 1;
        }
        qsort(all, n, sizeof(TopEntry), cmp_top_desc);
        if (n > max_out) n = max_out;
        memcpy(out, all, n * sizeof(TopEntry));
    }
    free(all);
    free(buf);
    return n;
}

typedef struct {
    uint64_t addr;
    uint64_t calls;
    uint64_t self_ticks;
    uint64_t self_wall_ns;
} FnTopEntry;

static int cmp_fn_top_desc(const void *a, const void *b) {
    const FnTopEntry *ea = (const FnTopEntry *)a;
    const FnTopEntry *eb = (const FnTopEntry *)b;
    if (eb->self_ticks > ea->self_ticks) return 1;
    if (eb->self_ticks < ea->self_ticks) return -1;
    if (eb->self_wall_ns > ea->self_wall_ns) return 1;
    if (eb->self_wall_ns < ea->self_wall_ns) return -1;
    return 0;
}

static size_t parse_r0fn_top20(const char *path, FnTopEntry *out, size_t max_out, uint64_t *out_freq_hz) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (sz <= 0 || sz > (32L << 20)) { fclose(f); return 0; }
    char *buf = (char *)malloc((size_t)sz + 1);
    if (!buf) { fclose(f); return 0; }
    size_t rd = fread(buf, 1, (size_t)sz, f);
    fclose(f);
    buf[rd] = '\0';

    const char *fp = strstr(buf, "\"frequency_hz\":");
    if (fp && out_freq_hz) *out_freq_hz = strtoull(fp + 15, NULL, 10);

    size_t n = 0;
    const size_t cap = 4096u;
    FnTopEntry *all = (FnTopEntry *)malloc(cap * sizeof(FnTopEntry));
    const char *fns_p = strstr(buf, "\"functions\":[");
    const char *for_p = fns_p ? strstr(fns_p, "],\"foreign_threads\":[") : NULL;
    if (all && fns_p && for_p) {
        const char *p = fns_p + 13;
        while (p < for_p && n < cap) {
            const char *ap = strstr(p, "\"addr\":\"0x");
            if (!ap || ap >= for_p) break;
            const char *next_ap = strstr(ap + 10, "\"addr\":\"0x");
            const char *entry_end = (next_ap && next_ap < for_p) ? next_ap : for_p;
            uint64_t addr = strtoull(ap + 8, NULL, 16);
            uint64_t calls = 0, self_ticks = 0, self_wall_ns = 0;
            const char *cp = strstr(ap, "\"calls\":");
            if (cp && cp < entry_end) calls = strtoull(cp + 8, NULL, 10);
            const char *sp = strstr(ap, "\"self\":{");
            if (sp && sp < entry_end) {
                const char *tp = strstr(sp, "\"cpu_ticks\":");
                const char *wp = strstr(sp, "\"wall_ns\":");
                if (tp && tp < entry_end) self_ticks = strtoull(tp + 12, NULL, 10);
                if (wp && wp < entry_end) self_wall_ns = strtoull(wp + 10, NULL, 10);
            }
            if (self_ticks > 0 || self_wall_ns > 0) {
                all[n++] = (FnTopEntry){addr, calls, self_ticks, self_wall_ns};
            }
            p = entry_end;
        }
        qsort(all, n, sizeof(FnTopEntry), cmp_fn_top_desc);
        if (n > max_out) n = max_out;
        memcpy(out, all, n * sizeof(FnTopEntry));
    }
    free(all);
    free(buf);
    return n;
}

int main(int argc, char **argv) {
    const char *cap_path = (argc > 1 && argv[1] && argv[1][0]) ? argv[1] : "sdmc:/me1/r0-normandy.me1cap";
    FILE *f = fopen(cap_path, "rb");
    if (!f) {
        printf("REPLAY_R0 error=open_failed path=%s\n", cap_path);
        return 1;
    }

    uint32_t hdr[6] = {0};
    if (fread(hdr, sizeof(hdr), 1, f) != 1 || hdr[0] != 0x4631454du || hdr[1] != 0x454d4152u || hdr[2] != 1u) {
        printf("REPLAY_R0 error=bad_header\n");
        fclose(f);
        return 2;
    }
    uint32_t span_count = hdr[3], nranges = hdr[4];
    CapSpan *spans = (CapSpan *)calloc(span_count ? span_count : 1, sizeof(CapSpan));
    if (!spans || (span_count && fread(spans, sizeof(CapSpan), span_count, f) != span_count)) {
        printf("REPLAY_R0 error=read_spans\n");
        fclose(f);
        return 3;
    }

    uint8_t *guest = (uint8_t *)memalign(0x200000ull, ME1_GUEST_SIZE);
    if (!guest) {
        printf("REPLAY_R0 error=oom_guest\n");
        fclose(f);
        return 4;
    }
    memset(guest, 0, ME1_GUEST_SIZE);

    for (uint32_t i = 0; i < nranges; ++i) {
        uint64_t rng[2] = {0, 0};
        if (fread(rng, sizeof(rng), 1, f) != 1) { fclose(f); return 5; }
        if (rng[0] + rng[1] > ME1_GUEST_SIZE) { fclose(f); return 6; }
        if (rng[1] && fread(guest + rng[0], 1, (size_t)rng[1], f) != rng[1]) { fclose(f); return 7; }
    }
    fclose(f);

    uint32_t pkts = 0, draws = 0, disp = 0;
    for (uint32_t i = 0; i < span_count; ++i)
        count_pm4(guest, ME1_GUEST_SIZE, spans[i].addr, (uint32_t)(spans[i].bytes / 4), 0, &pkts, &draws, &disp);

    LiftVcSpan *dcb_spans = (LiftVcSpan *)calloc(span_count ? span_count : 1, sizeof(LiftVcSpan));
    LiftVcSpan *ccb_spans = (LiftVcSpan *)calloc(span_count ? span_count : 1, sizeof(LiftVcSpan));
    if (!dcb_spans || !ccb_spans) {
        printf("REPLAY_R0 error=oom_spans\n");
        free(dcb_spans); free(ccb_spans); free(spans); free(guest);
        return 11;
    }
    for (uint32_t i = 0; i < span_count; ++i) {
        dcb_spans[i] = (LiftVcSpan){spans[i].addr, (const uint32_t *)(const void *)(guest + spans[i].addr),
                                    (uint32_t)(spans[i].bytes / 4)};
        ccb_spans[i] = (LiftVcSpan){0, NULL, 0};
    }

    NWindow *nw = nwindowGetDefault();
    if (nw) {
        nwindowSetDimensions(nw, 1920, 1080);
        nwindowSetCrop(nw, 0, 0, 0, 0);
    }
    if (lift_vc_bridge_start(nw, 1920, 1080, guest, ME1_GUEST_SIZE) != 0) {
        printf("REPLAY_R0 error=vc_start_failed\n");
        free(dcb_spans); free(ccb_spans); free(spans); free(guest);
        return 8;
    }

    const uint64_t fb_addrs[2] = {0x55c20000ull, 0x56420000ull};
    const LiftVcBufferAttr fb_attr = {0x80000000u /* A8R8G8B8Srgb */, 0u /* Tile */, 1920u, 1080u, 1920u};
    if (lift_vc_register_buffers(0, 2, fb_addrs, &fb_attr) != 0) {
        printf("REPLAY_R0 error=register_buffers_failed\n");
        lift_vc_bridge_stop();
        free(dcb_spans); free(ccb_spans); free(spans); free(guest);
        return 9;
    }

    const int warmup = 5;
    const int frames = 60;
    for (int w = 0; w < warmup; ++w) {
        if (submit_frame(dcb_spans, ccb_spans, span_count, (uint32_t)(w & 1), (uint64_t)(w + 1)) != 0) {
            printf("REPLAY_R0 error=warmup_submit_failed frame=%d\n", w);
            lift_vc_bridge_stop();
            free(dcb_spans); free(ccb_spans); free(spans); free(guest);
            return 10;
        }
    }

    /* Warmup submit+present synchronously drained CP and GPU; snapshot baseline counters. */
    LiftVcProfile prof0 = {0}, prof1 = {0};
    (void)lift_vc_profile_snapshot(&prof0);
    uint64_t cp0[6] = {0}, cp1[6] = {0};
    t497_cp_counters(cp0, 6);
    uint64_t p0_0[11] = {0}, p0_1[11] = {0};
    t8_phase0_counters(p0_0, 11);

    const char *prof_prefix = R0_REPLAY_PROF_PREFIX;
    remove(R0_REPLAY_PROF_PREFIX ".profile.json");
    remove(R0_REPLAY_PROF_PREFIX ".cpu.json");
    remove(R0_REPLAY_PROF_PREFIX ".fn_profile.json");
    r0p_configure(0);
    r0s_configure(0, 0);
    r0fn_configure(R0FN_ENABLED ? 1u : 0u);
    r0p_begin(prof_prefix);
    /* r0p_configure(0) passes enabled=(mode==6)=0 to r0s_begin_capture; enable r0s explicitly. */
    r0s_begin_capture(prof_prefix, 1);
    if (R0FN_ENABLED) r0fn_begin(prof_prefix);

    int failed_frames = 0;
    uint64_t t0 = armGetSystemTick();
    for (int fr = 0; fr < frames; ++fr) {
        if (submit_frame(dcb_spans, ccb_spans, span_count, (uint32_t)(fr & 1), (uint64_t)(warmup + fr + 1)) != 0) {
            ++failed_frames;
        }
        r0p_frame();
    }
    /* Last submit_frame() synchronously called c.drain() (SubmitDone + WaitGpuIdle + Finish + waitIdle). */
    uint64_t t1 = armGetSystemTick();

    r0p_end();
    int fn_closed_ok = 0;
    if (R0FN_ENABLED) {
        r0fn_end();
        fn_closed_ok = r0fn_closed_ok();
    }
    (void)lift_vc_profile_snapshot(&prof1);
    t497_cp_counters(cp1, 6);
    t8_phase0_counters(p0_1, 11);

    uint64_t freq = armGetSystemTickFreq();
    double wall_total_us = ((double)(t1 - t0) * 1000000.0) / (double)(freq ? freq : 19200000ull);
    uint64_t completed_frames = prof1.frames >= prof0.frames ? (prof1.frames - prof0.frames) : 0;
    uint64_t r_cp_ns = prof1.R_cp_ns >= prof0.R_cp_ns ? (prof1.R_cp_ns - prof0.R_cp_ns) : 0;
    uint64_t f_ns = prof1.F_ns >= prof0.F_ns ? (prof1.F_ns - prof0.F_ns) : 0;
    uint64_t s_scan_ns = prof1.S_scan_ns >= prof0.S_scan_ns ? (prof1.S_scan_ns - prof0.S_scan_ns) : 0;
    uint64_t s_upload_ns = prof1.S_upload_ns >= prof0.S_upload_ns ? (prof1.S_upload_ns - prof0.S_upload_ns) : 0;
    uint64_t w_drain_ns = prof1.W_drain_ns >= prof0.W_drain_ns ? (prof1.W_drain_ns - prof0.W_drain_ns) : 0;
    uint64_t w_finish_ns = prof1.W_finish_ns >= prof0.W_finish_ns ? (prof1.W_finish_ns - prof0.W_finish_ns) : 0;

    uint64_t cp_d[6];
    for (int i = 0; i < 6; ++i) cp_d[i] = cp1[i] >= cp0[i] ? (cp1[i] - cp0[i]) : 0;
    uint64_t p0_d[11];
    for (int i = 0; i < 11; ++i) p0_d[i] = p0_1[i] >= p0_0[i] ? (p0_1[i] - p0_0[i]) : 0;

    double wall_us_per_frame = completed_frames ? (wall_total_us / (double)completed_frames) : (wall_total_us / (double)frames);
    double cp_us_per_frame = completed_frames ? ((double)r_cp_ns / 1000.0 / (double)completed_frames) : 0.0;
    double us_per_draw_wall = draws ? (wall_us_per_frame / (double)draws) : 0.0;
    double us_per_draw_cp = (draws && completed_frames) ? (cp_us_per_frame / (double)draws) : 0.0;
    uint64_t total_draws = (uint64_t)draws * completed_frames;

    TopEntry top_wall[20];
    size_t n_wall = parse_r0p_top20(R0_REPLAY_PROF_PREFIX ".profile.json", top_wall, 20);
    TopEntry top_cpu[20];
    uint64_t cpu_freq_hz = 0;
    size_t n_cpu = parse_r0s_top20(R0_REPLAY_PROF_PREFIX ".cpu.json", top_cpu, 20, &cpu_freq_hz);
    FnTopEntry top_fn[20];
    uint64_t fn_freq_hz = 0;
    size_t n_fn = R0FN_ENABLED ? parse_r0fn_top20(R0_REPLAY_PROF_PREFIX ".fn_profile.json", top_fn, 20, &fn_freq_hz) : 0;

    lift_vc_bridge_stop();

    FILE *mf = fopen(R0_REPLAY_META_PATH, "wb");
    if (mf) {
        fprintf(mf,
                "{\"spans\":%u,\"pkts\":%u,\"draws_per_frame\":%u,\"dispatches_per_frame\":%u,"
                "\"frames_requested\":%d,\"frames_completed\":%llu,\"failed_frames\":%d,"
                "\"total_draws\":%llu,\"wall_total_us\":%.2f,\"wall_us_per_frame\":%.2f,"
                "\"cp_R_ns\":%llu,\"cp_us_per_frame\":%.2f,"
                "\"us_per_draw_cp\":%.4f,\"us_per_draw_wall\":%.4f,"
                "\"F_ns\":%llu,\"S_scan_ns\":%llu,\"S_upload_ns\":%llu,\"W_drain_ns\":%llu,\"W_finish_ns\":%llu,"
                "\"cp_pm4_ns\":%llu,\"cp_t351_flush_ns\":%llu,\"cp_upload_ns\":%llu,"
                "\"cp_detile_ns\":%llu,\"cp_stencil_ns\":%llu,\"cp_submit_ns\":%llu,"
                "\"submits\":%llu,\"fin_eop\":%llu,\"fin_buf\":%llu,\"fin_img\":%llu,"
                "\"top20_self_wall\":[",
                span_count, pkts, draws, disp,
                frames, (unsigned long long)completed_frames, failed_frames,
                (unsigned long long)total_draws, wall_total_us, wall_us_per_frame,
                (unsigned long long)r_cp_ns, cp_us_per_frame,
                us_per_draw_cp, us_per_draw_wall,
                (unsigned long long)f_ns, (unsigned long long)s_scan_ns, (unsigned long long)s_upload_ns,
                (unsigned long long)w_drain_ns, (unsigned long long)w_finish_ns,
                (unsigned long long)cp_d[0], (unsigned long long)cp_d[1], (unsigned long long)cp_d[2],
                (unsigned long long)cp_d[3], (unsigned long long)cp_d[4], (unsigned long long)cp_d[5],
                (unsigned long long)p0_d[0], (unsigned long long)p0_d[1], (unsigned long long)p0_d[3], (unsigned long long)p0_d[4]);
        for (size_t i = 0; i < n_wall; ++i) {
            fprintf(mf, "%s{\"route\":%u,\"opcode\":%u,\"self_ns\":%llu,\"segments\":%llu}",
                    i ? "," : "", top_wall[i].route, top_wall[i].opcode,
                    (unsigned long long)top_wall[i].value, (unsigned long long)top_wall[i].extra);
        }
        fprintf(mf, "],\"cpu_freq_hz\":%llu,\"top20_self_cpu\":[", (unsigned long long)cpu_freq_hz);
        for (size_t i = 0; i < n_cpu; ++i) {
            fprintf(mf, "%s{\"route\":%u,\"opcode\":%u,\"self_ticks\":%llu,\"valid\":%llu}",
                    i ? "," : "", top_cpu[i].route, top_cpu[i].opcode,
                    (unsigned long long)top_cpu[i].value, (unsigned long long)top_cpu[i].extra);
        }
        fprintf(mf, "],\"fn_enabled\":%d,\"fn_closed_ok\":%d,\"fn_freq_hz\":%llu,\"main_addr\":\"0x%llx\",\"top20_fn_self\":[",
                R0FN_ENABLED ? 1 : 0, fn_closed_ok, (unsigned long long)fn_freq_hz,
                (unsigned long long)(uintptr_t)main);
        for (size_t i = 0; i < n_fn; ++i) {
            double upd_cpu = (total_draws && fn_freq_hz)
                ? (((double)top_fn[i].self_ticks * 1000000.0 / (double)fn_freq_hz) / (double)total_draws) : 0.0;
            double upd_wall = total_draws
                ? (((double)top_fn[i].self_wall_ns / 1000.0) / (double)total_draws) : 0.0;
            fprintf(mf, "%s{\"addr\":\"0x%llx\",\"calls\":%llu,\"self_ticks\":%llu,\"self_wall_ns\":%llu,\"us_per_draw_cpu\":%.4f,\"us_per_draw_wall\":%.4f}",
                    i ? "," : "", (unsigned long long)top_fn[i].addr, (unsigned long long)top_fn[i].calls,
                    (unsigned long long)top_fn[i].self_ticks, (unsigned long long)top_fn[i].self_wall_ns,
                    upd_cpu, upd_wall);
        }
        fprintf(mf, "]}\n");
        fclose(mf);
    }

    printf("REPLAY_R0 spans=%u pkts=%u draws=%u frames_completed=%llu failed=%d cp_us_per_frame=%.2f wall_us_per_frame=%.2f us_per_draw_cp=%.4f us_per_draw_wall=%.4f\n",
           span_count, pkts, draws, (unsigned long long)completed_frames, failed_frames,
           cp_us_per_frame, wall_us_per_frame, us_per_draw_cp, us_per_draw_wall);
    printf("REPLAY_R0_T497 cp_pm4_ns=%llu cp_t351_flush_ns=%llu cp_upload_ns=%llu cp_detile_ns=%llu cp_stencil_ns=%llu cp_submit_ns=%llu submits=%llu\n",
           (unsigned long long)cp_d[0], (unsigned long long)cp_d[1], (unsigned long long)cp_d[2],
           (unsigned long long)cp_d[3], (unsigned long long)cp_d[4], (unsigned long long)cp_d[5],
           (unsigned long long)p0_d[0]);
    for (size_t i = 0; i < n_wall; ++i) {
        printf("REPLAY_R0_TOP_WALL #%zu route=%u opcode=0x%02x self_ns=%llu segments=%llu\n",
               i + 1, top_wall[i].route, top_wall[i].opcode,
               (unsigned long long)top_wall[i].value, (unsigned long long)top_wall[i].extra);
    }
    for (size_t i = 0; i < n_cpu; ++i) {
        printf("REPLAY_R0_TOP_CPU #%zu route=%u opcode=0x%02x self_ticks=%llu valid=%llu\n",
               i + 1, top_cpu[i].route, top_cpu[i].opcode,
               (unsigned long long)top_cpu[i].value, (unsigned long long)top_cpu[i].extra);
    }
    printf("REPLAY_R0_FN enabled=%d closed_ok=%d top_count=%zu freq_hz=%llu\n",
           R0FN_ENABLED ? 1 : 0, fn_closed_ok, n_fn, (unsigned long long)fn_freq_hz);
    for (size_t i = 0; i < n_fn; ++i) {
        double upd_cpu = (total_draws && fn_freq_hz)
            ? (((double)top_fn[i].self_ticks * 1000000.0 / (double)fn_freq_hz) / (double)total_draws) : 0.0;
        double upd_wall = total_draws
            ? (((double)top_fn[i].self_wall_ns / 1000.0) / (double)total_draws) : 0.0;
        printf("REPLAY_R0_TOP_FN #%zu addr=0x%llx calls=%llu self_ticks=%llu self_wall_ns=%llu us_per_draw_cpu=%.4f us_per_draw_wall=%.4f\n",
               i + 1, (unsigned long long)top_fn[i].addr, (unsigned long long)top_fn[i].calls,
               (unsigned long long)top_fn[i].self_ticks, (unsigned long long)top_fn[i].self_wall_ns,
               upd_cpu, upd_wall);
    }

    free(dcb_spans);
    free(ccb_spans);
    free(spans);
    free(guest);
    return 0;
}
