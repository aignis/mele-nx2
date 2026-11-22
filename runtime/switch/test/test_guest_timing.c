/* Exercise immediate sink through the VideoOut -> render-job entry point. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "lift_guest_timing.h"

uint8_t *guest;
static uint64_t now;
static unsigned events, yields, active_calls;
uint64_t lift_videoout_test_tsc(void) { return now; }
int clock_gettime(clockid_t id, struct timespec *time) {
    (void)id;
    time->tv_sec = now / 1000000000;
    time->tv_nsec = now % 1000000000;
    return 0;
}
void me1_yield(void) { ++yields; }
uint64_t hle_dispatch(const char *name, const uint64_t *args) {
    (void)args;
    return strcmp(name, "malloc") ? 0 : 0x100000;
}
int me1_gnm_dispatch(const char *name, const uint64_t *args, uint64_t *result) {
    (void)name; (void)args; *result = 0; return 1;
}
void lift_equeue_trigger_flip(int32_t handle, uint64_t arg) {
    assert(handle == 1 && arg == events + 100);
    ++events;
}
int lift_videoout_dispatch(const char *, const uint64_t *, uint64_t *);
static uint64_t call(const char *name, uint64_t d, uint64_t s, uint64_t x, uint64_t c, uint64_t r8) {
    uint64_t args[38] = {0}, result;
    args[5] = d; args[4] = s; args[3] = x; args[2] = c; args[10] = r8;
    assert(lift_videoout_dispatch(name, args, &result));
    return result;
}
static void active_sink(const LiftRenderJob *job, void *user) {
    (void)user;
    assert(job->span_count == 1);
    ++active_calls;
    now += 5000000;
}
int main(void) {
    guest = calloc(1, 64u << 20);
    assert(guest);
    uint32_t attr[10] = {0};
    attr[3] = 1920; attr[4] = 1080; attr[5] = 1920;
    memcpy(guest + 0x1000, attr, sizeof attr);
    uint64_t address = 0x56420000;
    memcpy(guest + 0x2000, &address, sizeof address);
    assert(call("sceVideoOutOpen", 0xff, 0, 0, 0, 0) == 1);
    assert(call("sceVideoOutRegisterBuffers", 1, 0, 0x2000, 1, 0x1000) == 0);
    lift_render_set_guest(guest, 64u << 20);
    lift_render_set_sink(lift_guest_ceiling_sink, NULL);
    for (unsigned i = 0; i < 2; ++i) {
        now += 10000000;
        lift_render_note_pm4(0x4000, 1);
        assert(call("sceVideoOutSubmitFlip", 1, 0, 1, 100 + i, 0) == 0);
    }
    assert(lift_render_flips() == 2 && events == 2 && !active_calls && !yields);
    static char log[LIFT_GUEST_TIMING_DUMP_SIZE];
    lift_guest_timing_format(log, sizeof log);
    assert(strstr(log, "total=2 retained=2"));
    assert(strstr(log, "flip=2 begin_ns=20000000 interval_ns=10000000 outside_sink_ns=10000000 sink_ns=0"));
    assert(strstr(log, "buffer=0x56420000 arg=101 spans=1"));
    lift_render_set_sink(active_sink, NULL);
    now += 10000000;
    lift_render_note_pm4(0x4000, 1);
    assert(call("sceVideoOutSubmitFlip", 1, 0, 1, 102, 0) == 0);
    lift_guest_timing_format(log, sizeof log);
    assert(strstr(log, "flip=3 begin_ns=30000000 interval_ns=10000000 outside_sink_ns=10000000 sink_ns=5000000"));
    assert(events == 3 && active_calls == 1);
    assert(call("sceVideoOutClose", 1, 0, 0, 0, 0) == 0);
    free(guest);
    puts("guest timing: VideoOut open/register/flip events, immediate/active sink, close PASS");
}
