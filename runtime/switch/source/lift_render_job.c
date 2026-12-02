/* SPDX-License-Identifier: MIT -- see lift_render_job.h. Valid C and C++. */
#include "lift_render_job.h"
#include <stdio.h>

#define LIFT_RENDER_MAX_SPANS 256u   /* streams per frame; generous (a UE3 frame submits a handful) */

static LiftRenderSpan g_spans[LIFT_RENDER_MAX_SPANS];
static uint32_t g_span_count;
static uint64_t g_dropped, g_flips;
static LiftRenderSink g_sink;
static void *g_sink_user;
static const uint8_t *g_guest;
static uint64_t g_guest_size;

/* Diagnostic: lift_render_enable_stats(1) prints one RENDER_FLIP line per flip with the number of draw and
 * dispatch packets in the PM4 streams of the job (type-3 headers, INDIRECT_BUFFER followed up to depth 4). */
static int g_stats;
void lift_render_enable_stats(int on) { g_stats = on; }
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

void lift_render_set_sink(LiftRenderSink sink, void *user) { g_sink = sink; g_sink_user = user; }
void lift_render_set_guest(const uint8_t *guest, uint64_t guest_size) { g_guest = guest; g_guest_size = guest_size; }
uint64_t lift_render_flips(void) { return g_flips; }
uint64_t lift_render_dropped_spans(void) { return g_dropped; }

void lift_render_note_pm4(uint64_t addr, uint32_t dwords) {
    if (!addr || !dwords) return;
    if (g_span_count >= LIFT_RENDER_MAX_SPANS) { g_dropped++; return; }
    g_spans[g_span_count].addr = addr;
    g_spans[g_span_count].dwords = dwords;
    g_span_count++;
}

void lift_render_flip(int32_t buffer_index, int64_t flip_arg) {
    if (g_stats && g_guest) {
        uint32_t pkts = 0, draws = 0, disp = 0;
        for (uint32_t i = 0; i < g_span_count; i++)
            count_pm4(g_guest, g_guest_size, g_spans[i].addr, g_spans[i].dwords, 0, &pkts, &draws, &disp);
        printf("RENDER_FLIP id=%llu buf=%d spans=%u pkts=%u draws=%u dispatches=%u\n", (unsigned long long)(g_flips + 1),
               (int)buffer_index, g_span_count, pkts, draws, disp);
    }
    LiftRenderJob job;
    job.flip_id = ++g_flips;
    job.buffer_index = buffer_index;
    job.flip_arg = flip_arg;
    job.span_count = g_span_count;
    job.spans = g_spans;
    job.guest = g_guest;
    job.guest_size = g_guest_size;
    if (g_sink && g_guest) g_sink(&job, g_sink_user);
    g_span_count = 0;                       /* the next job starts empty, with or without a sink */
}
