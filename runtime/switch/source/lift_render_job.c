/* SPDX-License-Identifier: MIT -- see lift_render_job.h. Valid C and C++. */
#include "lift_render_job.h"

#define LIFT_RENDER_MAX_SPANS 256u   /* streams per frame; generous (a UE3 frame submits a handful) */

static LiftRenderSpan g_spans[LIFT_RENDER_MAX_SPANS];
static uint32_t g_span_count;
static uint64_t g_dropped, g_flips;
static LiftRenderSink g_sink;
static void *g_sink_user;
static const uint8_t *g_guest;
static uint64_t g_guest_size;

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
