/* Executed reproduction of the render-job span lifetime bug at 7108b61.
 *
 * A sink runs while the job is live and reenters the producer side, exactly what the GFX sink
 * does when it yields (LIFT_GFX_SETTLE=64) and another guest fiber submits or flips:
 *   - reentry: lift_render_note_pm4() appends past the captured count and a nested
 *     lift_render_flip() resets g_span_count to 0; the next submit then overwrites g_spans[0],
 *     the array the outer job still points at;
 *   - carry:   a submit made during the sink is silently discarded by the final
 *     g_span_count = 0 instead of belonging to the next flip (the F4 async case, no nested flip).
 *
 * Usage: test_span_reentrancy reentry bug|fixed
 *        test_span_reentrancy carry   bug|fixed
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "lift_render_job.h"

static uint8_t guest[65536];
static unsigned outer_n, nested_n, next_n;
static uint64_t outer_before_first, outer_after_first, nested_first, next_first;
static int carry_phase, mode_carry;

static void sink(const LiftRenderJob *job, void *user) {
    (void)user;
    if (mode_carry && carry_phase == 0) {         /* flip 1: a submit arrives while the sink runs */
        printf("OUTER_JOB id=%llu count=%u first=0x%llx\n", (unsigned long long)job->flip_id,
               job->span_count, (unsigned long long)job->spans[0].addr);
        lift_render_note_pm4(0x9000, 8);
        printf("DURING_SINK_NOTED=0x9000\n");
        carry_phase = 1;
        return;
    }
    if (mode_carry && carry_phase == 1) {         /* flip 2: it must be the next job's span */
        next_n = job->span_count;
        next_first = job->span_count ? job->spans[0].addr : 0;
        printf("NEXT_JOB id=%llu count=%u first=0x%llx\n", (unsigned long long)job->flip_id,
               job->span_count, (unsigned long long)next_first);
        carry_phase = 2;
        return;
    }
    if (job->flip_id == 1) {                      /* reentry scenario */
        outer_n = job->span_count;
        outer_before_first = job->spans[0].addr;
        printf("OUTER_JOB id=%llu count=%u first=0x%llx\n", (unsigned long long)job->flip_id,
               job->span_count, (unsigned long long)job->spans[0].addr);
        lift_render_note_pm4(0x9000, 8);
        lift_render_flip(2, 22);                  /* another fiber flips while this sink is live */
        lift_render_note_pm4(0x7777, 4);          /* and another submit lands before it resumes */
        outer_after_first = job->spans[0].addr;
        printf("OUTER_REREAD count=%u first=0x%llx (job.spans=%p)\n", job->span_count,
               (unsigned long long)job->spans[0].addr, (const void *)job->spans);
    } else {
        nested_n = job->span_count;
        nested_first = job->spans[0].addr;
        printf("NESTED_JOB id=%llu count=%u first=0x%llx\n", (unsigned long long)job->flip_id,
               job->span_count, (unsigned long long)job->spans[0].addr);
    }
}

int main(int argc, char **argv) {
    const int carry = (argc > 1 && strcmp(argv[1], "carry") == 0);
    mode_carry = carry;
    const int expect_fixed = (argc > 2 && strcmp(argv[2], "fixed") == 0) ||
                             (argc > 1 && strcmp(argv[1], "fixed") == 0);
    lift_render_set_guest(guest, sizeof guest);
    lift_render_set_sink(sink, 0);

    if (carry) {
        lift_render_note_pm4(0x1000, 4);
        carry_phase = 0;
        lift_render_flip(1, 11);                  /* sink submits 0x9000 during this call */
        lift_render_flip(0, 0);                   /* next job */
        printf("FLIPS=%llu DROPPED=%llu\n", (unsigned long long)lift_render_flips(),
               (unsigned long long)lift_render_dropped_spans());
        printf("NEXT_COUNT=%u NEXT_FIRST=0x%llx\n", next_n, (unsigned long long)next_first);
        const int ok = expect_fixed ? (next_n == 1 && next_first == 0x9000) : next_n == 0;
        printf("%s mode=carry/%s\n", ok ? "PASS" : "FAIL", expect_fixed ? "fixed" : "bug");
        return ok ? 0 : 1;
    }

    lift_render_note_pm4(0x1000, 4);
    lift_render_flip(1, 11);
    printf("FLIPS=%llu DROPPED=%llu\n", (unsigned long long)lift_render_flips(),
           (unsigned long long)lift_render_dropped_spans());
    printf("OUTER_BEFORE_FIRST=0x%llx OUTER_AFTER_FIRST=0x%llx NESTED_COUNT=%u NESTED_FIRST=0x%llx\n",
           (unsigned long long)outer_before_first, (unsigned long long)outer_after_first, nested_n,
           (unsigned long long)nested_first);
    int ok;
    if (expect_fixed) {
        ok = outer_n == 1 && outer_before_first == 0x1000 && outer_after_first == 0x1000 &&
             nested_n == 1 && nested_first == 0x9000;
    } else {
        ok = outer_n == 1 && outer_before_first == 0x1000 && outer_after_first == 0x7777 &&
             nested_n == 2 && nested_first == 0x1000;
    }
    printf("%s mode=reentry/%s\n", ok ? "PASS" : "FAIL", expect_fixed ? "fixed" : "bug");
    return ok ? 0 : 1;
}
