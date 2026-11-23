#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "lift_ceiling.h"
#include "lift_render_job.h"
static uint64_t tick;
static void sink(const LiftRenderJob *job,void *u) {(void)job;(void)u; lift_ceiling_record(tick);}
int main(void){uint8_t guest[16]={0}; char output[256]; lift_render_set_guest(guest,sizeof guest); lift_render_set_sink(sink,0);
 tick=1000000000;lift_render_flip(0,0);tick=1010000000;lift_render_flip(0,0);tick=1030000000;lift_render_flip(0,0);tick=1060000000;lift_render_flip(0,0);
 if(lift_render_flips()!=4 || !lift_ceiling_format(output,sizeof output) || !strstr(output,"flips=4 intervals=3 window=3 mean_ms=20.000000 median_ms=20.000000 p95_ms=30.000000"))return 1;
 puts("E2_T4_NOOP_SINK_PASS");return 0;}
