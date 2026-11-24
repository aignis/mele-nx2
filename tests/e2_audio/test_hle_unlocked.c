/* SPDX-License-Identifier: GPL-2.0-or-later
 * Composition contract: with ME1_AUDIO the real sink (open/submit/drain) runs with no
 * runtime lock held, so it may wait; IO state stays reachable (no IO4 held) from inside
 * the sink; Outputs keeps entry order/first-len/error semantics across chunking. */
#include "lift_hle_io.h"
#include "lift_audio_sw2.h"
#include "lift_sync.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
_Thread_local unsigned lift_sync_depth;
_Thread_local const LiftMutex *lift_sync_stack[16];
static unsigned opened, submitted, drained, reentered; static uint64_t last_ptr_off;
static int device_ok = 1;
static uint8_t *g_mem;
static void inside_sink(void) {
    assert(lift_sync_depth == 0);            /* no IO4 / runtime lock held */
    me1_io_set_strict(1);                    /* takes io_lock: would self-deadlock if held */
    reentered++;
}
int lift_audio_open(void) { inside_sink(); opened++; return device_ok; }
void lift_audio_submit(const void *p, unsigned n, unsigned c, const int32_t v[8]) {
    (void)n; (void)c; (void)v; inside_sink(); submitted++; last_ptr_off = (uint64_t)((const uint8_t *)p - g_mem);
}
void lift_audio_submit_port(unsigned port,const void *p,unsigned n,unsigned fmt,const int32_t v[8]) { (void)port;lift_audio_submit(p,n,fmt,v); }
void lift_audio_drain(void) { inside_sink(); drained++; }
static uint64_t call(const char *name, uint8_t *mem, uint64_t a0, uint64_t a1, uint64_t a2, uint64_t a3, uint64_t a4, uint64_t a5) {
    uint64_t a[38] = {0}, ret = 0; a[5] = a0; a[4] = a1; a[3] = a2; a[2] = a3; a[10] = a4; a[11] = a5;
    assert(me1_io_hle(name, a, mem, 1u << 20, &ret)); assert(lift_sync_depth == 0); return ret;
}
static uint8_t mem[1u << 20];
int main(void) {
    g_mem = mem; me1_io_reset();
    assert(call("sceAudioOutInit", mem, 0, 0, 0, 0, 0, 0) == 0);
    uint64_t h = call("sceAudioOutOpen", mem, 0, 0, 0, 256, 48000, 1);
    assert(opened == 1 && reentered == 1);
    assert(call("sceAudioOutOutput", mem, h, 0x1000, 0, 0, 0, 0) == 256 && submitted == 1 && last_ptr_off == 0x1000);
    assert(call("sceAudioOutOutput", mem, h, 0, 0, 0, 0, 0) == 0 && drained == 1);
    /* 40 entries > one 16-entry chunk: all submitted in order, returns entry 0 len. */
    for (unsigned i = 0; i < 40; i++) { uint64_t p = 0x10000 + 0x1000ull * i; memcpy(mem + 0x300 + 16 * i, &h, 8); memcpy(mem + 0x308 + 16 * i, &p, 8); }
    assert(call("sceAudioOutOutputs", mem, 0x300, 40, 0, 0, 0, 0) == 256);
    assert(submitted == 41 && last_ptr_off == 0x10000 + 0x1000ull * 39);
    /* error at entry 20: entries 0..19 keep effect, then INVALID_PORT */
    uint64_t bad = 0x12345; memcpy(mem + 0x300 + 16 * 20, &bad, 8);
    assert(call("sceAudioOutOutputs", mem, 0x300, 40, 0, 0, 0, 0) == ME1_AUDIO_ERROR_INVALID_PORT);
    assert(submitted == 61 && last_ptr_off == 0x10000 + 0x1000ull * 19);
    /* NULL entry pointer = drain */
    uint64_t z = 0; memcpy(mem + 0x300, &h, 8); memcpy(mem + 0x308, &z, 8);
    assert(call("sceAudioOutOutputs", mem, 0x300, 1, 0, 0, 0, 0) == 256 && drained == 2);
    assert(call("sceAudioOutOutputs", mem, 0x300, 0, 0, 0, 0, 0) == ME1_AUDIO_ERROR_INVALID_POINTER);
    assert(call("sceAudioOutClose", mem, h, 0, 0, 0, 0, 0) == 0);
    assert(call("sceAudioOutOutput", mem, h, 0x1000, 0, 0, 0, 0) == ME1_AUDIO_ERROR_NOT_OPENED && submitted == 61);
    /* Accepted fallback (integration 03 / #513): device unavailable keeps a silent HLE port.
     * Two opens while the backend reports failure: both get distinct valid handles, Output is
     * accepted with the port length (the real sink drops it while inactive), Close frees both
     * slots and a later open reuses them. */
    device_ok = 0; unsigned before_open = opened;
    uint64_t f1 = call("sceAudioOutOpen", mem, 0, 0, 0, 256, 48000, 1);
    uint64_t f2 = call("sceAudioOutOpen", mem, 0, 0, 0, 256, 48000, 1);
    assert(opened == before_open + 2 && f1 != f2 && (f1 & 0x20000000ull) && (f2 & 0x20000000ull));
    assert(call("sceAudioOutOutput", mem, f1, 0x1000, 0, 0, 0, 0) == 256);
    assert(call("sceAudioOutOutput", mem, f2, 0x1000, 0, 0, 0, 0) == 256);
    assert(call("sceAudioOutClose", mem, f1, 0, 0, 0, 0, 0) == 0 && call("sceAudioOutClose", mem, f2, 0, 0, 0, 0, 0) == 0);
    assert(call("sceAudioOutOutput", mem, f1, 0x1000, 0, 0, 0, 0) == ME1_AUDIO_ERROR_NOT_OPENED);
    uint64_t f3 = call("sceAudioOutOpen", mem, 0, 0, 0, 256, 48000, 1);
    assert((f3 & 0xffff) == (f1 & 0xffff) || (f3 & 0xffff) == (f2 & 0xffff));
    assert(call("sceAudioOutClose", mem, f3, 0, 0, 0, 0, 0) == 0);
    puts("AUDIO_HLE_SILENT_FALLBACK_PASS");
    printf("AUDIO_UNLOCKED_SINK_PASS opened=%u submitted=%u drained=%u reentered=%u\n", opened, submitted, drained, reentered);
    return 0;
}
