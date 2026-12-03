/* Separate stress harness only. Call from serialized pad HLE path, never a signal handler. */
#ifndef T2450_ACTIVE_H
#define T2450_ACTIVE_H
#include "lift_hle_io.h"
#include <stdint.h>
#include <string.h>
static unsigned t2450_phase;
static uint64_t t2450_start;
static uint64_t (*t2450_clock)(void);
static int t2450_sampler(Me1PadSample *s) {
 me1_pad_neutral(s); s->connected=1;
 uint64_t elapsed=t2450_clock()-t2450_start;
 t2450_phase=elapsed<2000000?1:elapsed<4000000?2:elapsed<6000000?3:4;
 s->lx=t2450_phase==1?0:t2450_phase==3?255:128;
 return 1;
}
/* Arm once after PASS_TYPED_RESTORATION; navigation sampler remains installed until then. */
static int t2450_arm(uint64_t (*clock_us)(void)) {
 if(t2450_clock)return 0;
 t2450_clock=clock_us;t2450_start=clock_us();t2450_phase=1;
 me1_io_set_pad_sampler(t2450_sampler);return 1;
}
/* After successful scePadRead/ReadState: dst is validated guest buffer, not sampler output.
 * Return phase only on exact returned input. This proves HLE delivery, not engine use. */
static unsigned t2450_delivered(const unsigned char *dst,size_t bytes,int success) {
 if(!t2450_clock || !success || bytes<8)return 0;
 unsigned char x=t2450_phase==1?0:t2450_phase==3?255:128;
 uint32_t buttons;memcpy(&buttons,dst,4);
 return !buttons && dst[4]==x && dst[5]==128 && dst[6]==128 && dst[7]==128?t2450_phase:0;
}
#endif
