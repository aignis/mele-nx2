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

extern void lift_vc_bridge_attach(const uint8_t *guest, uint64_t guest_size);
extern int lift_vc_bridge_start(void);
extern void lift_vc_bridge_stop(void);
extern void lift_render_note_pm4(uint64_t addr, uint32_t dwords);
extern void lift_render_flip(int32_t buffer_index, int64_t flip_arg);

#define ME1_GUEST_SIZE (3584ull << 20)

int lift_diag_enabled(void) { return 0; }
int lift_boot_debug(void) { return 0; }
void lift_overlay_log(const char *fmt, ...) { (void)fmt; }
void lift_incident_note(const char *msg) { (void)msg; }
void pf_switch_failure(const char *msg) { (void)msg; }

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

    lift_vc_bridge_attach(guest, ME1_GUEST_SIZE);
    if (lift_vc_bridge_start() != 0) {
        printf("REPLAY_R0 error=vc_start_failed\n");
        return 8;
    }

    const int warmup = 5;
    const int frames = 60;
    for (int w = 0; w < warmup; ++w) {
        for (uint32_t i = 0; i < span_count; ++i)
            lift_render_note_pm4(spans[i].addr, (uint32_t)(spans[i].bytes / 4));
        lift_render_flip(w & 1, 0);
    }

    uint64_t t0 = armGetSystemTick();
    for (int fr = 0; fr < frames; ++fr) {
        for (uint32_t i = 0; i < span_count; ++i)
            lift_render_note_pm4(spans[i].addr, (uint32_t)(spans[i].bytes / 4));
        lift_render_flip(fr & 1, 0);
    }
    uint64_t t1 = armGetSystemTick();
    uint64_t freq = armGetSystemTickFreq();
    double total_us = ((double)(t1 - t0) * 1000000.0) / (double)(freq ? freq : 19200000ull);
    double us_per_frame = total_us / (double)frames;
    double us_per_draw = draws ? (us_per_frame / (double)draws) : 0.0;

    lift_vc_bridge_stop();

    FILE *mf = fopen("sdmc:/me1/r0-replay.meta.json", "wb");
    if (mf) {
        fprintf(mf, "{\"spans\":%u,\"pkts\":%u,\"draws\":%u,\"dispatches\":%u,\"frames\":%d,\"cp_us_per_frame\":%.2f,\"us_per_draw\":%.4f}\n",
                span_count, pkts, draws, disp, frames, us_per_frame, us_per_draw);
        fclose(mf);
    }
    printf("REPLAY_R0 spans=%u pkts=%u draws=%u frames=%d cp_us_per_frame=%.2f us_per_draw=%.4f\n",
           span_count, pkts, draws, frames, us_per_frame, us_per_draw);
    free(spans);
    free(guest);
    return 0;
}
