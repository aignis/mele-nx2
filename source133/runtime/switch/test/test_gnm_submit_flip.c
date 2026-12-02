/* Host test: sceGnmSubmitAndFlipCommandBuffers (+ForWorkload) goes through VideoOut as a flip.
 *   native (Windows/clang): clang -DLIFT_VIDEOOUT_TEST -include win_compat.h test_gnm_submit_flip.c ../source/lift_videoout.c
 *   aarch64: aarch64-linux-gnu-gcc -static -DLIFT_VIDEOOUT_TEST test_gnm_submit_flip.c ../source/lift_videoout.c; qemu-aarch64-static ./a.out
 * No guest, no corpus: gnm / equeue are stubbed. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint8_t *guest;
uint64_t lift_videoout_test_tsc(void) { return 0x77; }
uint64_t hle_dispatch(const char *name, const uint64_t *a) {
    static uint64_t heap = 0x100000;
    if (strcmp(name, "malloc") == 0) { uint64_t p = heap; heap += (a[5] + 15) & ~15ull; return p; }
    return 0;
}
static unsigned gnm_submits;
static uint64_t gnm_ret;
static char gnm_last[64];
int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)a;
    strncpy(gnm_last, name, sizeof gnm_last - 1);
    if (strstr(name, "SubmitAndFlip")) gnm_submits++;
    *ret = gnm_ret;
    return 1;
}
static unsigned flip_events;
static int32_t last_handle;
static uint64_t last_arg;
void lift_equeue_trigger_flip(int32_t handle, uint64_t arg) { flip_events++; last_handle = handle; last_arg = arg; }
void me1_yield(void) {}
/* strong definition of the weak render-job hook: records what VideoOut hands to the render job */
static unsigned job_flips;
static int32_t job_index;
static int64_t job_arg;
void lift_render_flip(int32_t buffer_index, int64_t flip_arg) { job_flips++; job_index = buffer_index; job_arg = flip_arg; }
int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);

static int fails, checks;
#define CHECK(c, msg) do { checks++; if (!(c)) { fails++; printf("FAIL %s (line %d)\n", msg, __LINE__); } } while (0)
static void s64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }
static void s32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }
static uint64_t g64(uint64_t p) { uint64_t v; memcpy(&v, guest + p, 8); return v; }

/* shim args: a[5]=RDI a[4]=RSI a[3]=RDX a[2]=RCX a[10]=R8 a[11]=R9 a[7]=RSP */
static uint64_t call_regs(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx, uint64_t rcx, uint64_t r8) {
    uint64_t a[38] = {0}, r = 0xdead;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8;
    if (!lift_videoout_dispatch(name, a, &r)) { printf("NOT HANDLED %s\n", name); fails++; }
    return r;
}
static const uint64_t SP = 0x8000;   /* guest stack: [SP] = return address, then the stack arguments */
static uint64_t submit_flip(uint64_t count, uint64_t r9, uint64_t index, uint64_t mode, uint64_t arg, uint64_t sp) {
    uint64_t a[38] = {0}, r = 0xdead;
    a[5] = count; a[4] = 0x9000; a[3] = 0x9100; a[2] = 0; a[10] = 0; a[11] = r9; a[7] = sp;
    s64(SP, 0x1234); s64(SP + 8, index); s64(SP + 16, mode); s64(SP + 24, arg);
    if (!lift_videoout_dispatch("sceGnmSubmitAndFlipCommandBuffers", a, &r)) { printf("NOT HANDLED\n"); fails++; }
    return r;
}
static uint64_t submit_flip_wl(uint64_t handle, uint64_t index, uint64_t mode, uint64_t arg) {
    uint64_t a[38] = {0}, r = 0xdead;
    a[5] = 0xfeed /* workload */; a[4] = 1; a[3] = 0x9000; a[2] = 0x9100; a[10] = 0; a[11] = 0; a[7] = SP;
    s64(SP, 0x1234); s64(SP + 8, handle); s64(SP + 16, index); s64(SP + 24, mode); s64(SP + 32, arg);
    if (!lift_videoout_dispatch("sceGnmSubmitAndFlipCommandBuffersForWorkload", a, &r)) { printf("NOT HANDLED wl\n"); fails++; }
    return r;
}
static uint64_t flip_count(uint64_t h) {
    call_regs("sceVideoOutGetFlipStatus", h, 0xa000, 0, 0, 0);
    return g64(0xa000);
}

int main(void) {
    guest = calloc(1, 64u << 20);
    if (!guest) return 2;
    const uint64_t ATTR = 0x1000, ADDRS = 0x2000, OUT = 0x3000;

    /* before Open: the submit reaches gnm, the flip fails with INVALID_HANDLE and raises no event */
    gnm_ret = 0;
    CHECK(submit_flip(1, 1, 0, 1, 5, SP) == 0x8029000Bu, "flip before Open: invalid handle");
    CHECK(gnm_submits == 1 && flip_events == 0, "submit reached gnm, no flip event");

    uint64_t h = call_regs("sceVideoOutOpen", 0xff, 0, 0, 0, 0);
    CHECK(h == 1, "Open");
    s32(ATTR + 12, 1920); s32(ATTR + 16, 1080); s32(ATTR + 20, 1920);
    s64(ADDRS, 0xb520000); s64(ADDRS + 8, 0xb520000 + 1920ull * 1080 * 4);
    CHECK(call_regs("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR) == 0, "RegisterBuffers");
    CHECK(call_regs("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0) == 16, "label address");
    const uint64_t label = g64(OUT);
    CHECK(g64(label) == 0 && g64(label + 8) == 0, "labels start at 0");

    /* register variant */
    unsigned s0 = gnm_submits, e0 = flip_events;
    CHECK(submit_flip(1, h, 0, 1, 777, SP) == 0, "SubmitAndFlip ok");
    CHECK(gnm_submits == s0 + 1 && strcmp(gnm_last, "sceGnmSubmitAndFlipCommandBuffers") == 0, "forwarded to the gnm driver");
    CHECK(flip_events == e0 + 1 && last_handle == 1 && last_arg == 777, "flip event with the flip arg");
    CHECK(job_flips == 1 && job_index == 0 && job_arg == 777, "render job raised once per flip (index, arg)");
    CHECK(g64(label) == 1 && g64(label + 8) == 0, "buffer 0 label set");
    CHECK(flip_count(h) == 1, "FlipStatus.flipCount == 1");
    CHECK(g64(0xa000 + 24) == 777, "FlipStatus.flipArg");

    CHECK(submit_flip(1, h, 1, 1, 888, SP) == 0, "second flip");
    CHECK(g64(label) == 0 && g64(label + 8) == 1, "previous label released, new one set");
    CHECK(flip_events == e0 + 2 && last_arg == 888, "second flip event");

    /* same buffer again: label is cleared then set (driver.cpp Flip) */
    CHECK(submit_flip(1, h, 1, 1, 999, SP) == 0 && g64(label + 8) == 1 && g64(label) == 0, "repeat of the same buffer");

    /* workload variant: every argument shifts, the handle comes from the stack */
    e0 = flip_events;
    CHECK(submit_flip_wl(h, 0, 1, 4242) == 0, "ForWorkload ok");
    CHECK(strcmp(gnm_last, "sceGnmSubmitAndFlipCommandBuffersForWorkload") == 0, "workload name forwarded");
    CHECK(flip_events == e0 + 1 && last_arg == 4242, "workload flip event");
    CHECK(job_index == 0 && job_arg == 4242, "workload render job");
    CHECK(g64(label) == 1 && g64(label + 8) == 0, "workload flip labels");
    CHECK(flip_count(h) == 4, "flip count after workload");

    /* a failed submit (queue out of memory): error propagated, no flip, labels untouched */
    uint64_t fc = flip_count(h);
    e0 = flip_events;
    gnm_ret = (uint64_t)-1;
    CHECK((int64_t)submit_flip(1, h, 1, 1, 1, SP) == -1, "submit failure propagated");
    CHECK(flip_events == e0 && flip_count(h) == fc && g64(label) == 1, "no flip after a failed submit");
    CHECK(job_flips == 4, "no render job after a failed submit or a rejected flip");
    gnm_ret = 0;

    /* bad arguments */
    CHECK(submit_flip(1, h, 99, 1, 1, SP) == 0x8029000Au, "invalid buffer index");
    CHECK(submit_flip(1, 7, 0, 1, 1, SP) == 0x8029000Bu, "invalid handle");
    CHECK(submit_flip(1, h, 0, 1, 1, 0) == 0x80290002u, "no stack: invalid address");
    CHECK(flip_count(h) == fc, "rejected flips are not counted");

    /* blank index (-1): event raised, previous label released, none set */
    e0 = flip_events;
    CHECK(submit_flip(1, h, 0xffffffffull, 1, 5, SP) == 0, "blank flip ok");
    CHECK(flip_events == e0 + 1 && g64(label) == 0 && g64(label + 8) == 0, "blank flip releases the label");

    printf("gnm submit+flip via VideoOut: %d checks, %d failures\n", checks, fails);
    printf(fails ? "FAIL\n" : "PASS\n");
    return fails ? 1 : 0;
}
