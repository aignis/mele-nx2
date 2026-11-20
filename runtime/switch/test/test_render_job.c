/* Host test for lift_render_job.c: spans noted by the pm4 ring become one job per flip. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../source/lift_render_job.h"

static int fails, checks;
#define CHECK(c, msg) do { checks++; if (!(c)) { fails++; printf("FAIL %s (line %d)\n", msg, __LINE__); } } while (0)

static uint8_t memory[64];
static unsigned jobs;
static LiftRenderJob last;
static LiftRenderSpan last_spans[8];
static void sink(const LiftRenderJob *job, void *user) {
    jobs++;
    last = *job;
    memcpy(last_spans, job->spans, sizeof(LiftRenderSpan) * (job->span_count < 8 ? job->span_count : 8));
    *(int *)user += 1;
}

int main(void) {
    int user = 0;
    /* no sink / no guest: the flip still resets the ring and counts */
    lift_render_note_pm4(0x1000, 16);
    lift_render_flip(0, 1);
    CHECK(lift_render_flips() == 1 && jobs == 0, "flip without a sink only counts");

    lift_render_set_guest(memory, sizeof memory);
    lift_render_set_sink(sink, &user);
    lift_render_note_pm4(0x2000, 32);
    lift_render_note_pm4(0, 8);          /* ignored: null address */
    lift_render_note_pm4(0x3000, 0);     /* ignored: empty */
    lift_render_note_pm4(0x4000, 64);
    lift_render_flip(1, 99);
    CHECK(jobs == 1 && user == 1, "one job per flip");
    CHECK(last.flip_id == 2 && last.buffer_index == 1 && last.flip_arg == 99, "job header");
    CHECK(last.span_count == 2, "only valid spans, the stale pre-sink span was dropped");
    CHECK(last_spans[0].addr == 0x2000 && last_spans[0].dwords == 32 && last_spans[1].addr == 0x4000, "spans in order");
    CHECK(last.guest == memory && last.guest_size == sizeof memory, "guest memory handed over");

    lift_render_flip(-1, 0);             /* nothing enqueued: an empty job (blank flip) */
    CHECK(jobs == 2 && last.span_count == 0 && last.buffer_index == -1 && last.flip_id == 3, "empty job after a clean ring");

    for (int i = 0; i < 300; i++) lift_render_note_pm4(0x10000 + 4u * (unsigned)i, 1);
    lift_render_flip(0, 0);
    CHECK(last.span_count == 256 && lift_render_dropped_spans() == 44, "ring is bounded and counts drops");

    lift_render_set_sink(0, 0);
    lift_render_note_pm4(0x2000, 4);
    lift_render_flip(0, 0);
    CHECK(jobs == 3, "removing the sink stops jobs");

    printf("render job ring: %d checks, %d failures\n%s\n", checks, fails, fails ? "FAIL" : "PASS");
    return fails ? 1 : 0;
}
