#include "capture.h"
#include <assert.h>
#include <stdio.h>
static int fail_sink(const void*p,size_t n,void*u){(void)p;(void)n;(void)u;return 0;}
int main(void){PfCapture c={0};assert(!pc_configure(&c,1,0,45*PF_SECOND));assert(pc_mark(&c,1));assert(!pc_bind(&c,11,100));
 pc_tick(&c,300*PF_SECOND);assert(c.meta.state==PC_ARMED && !c.meta.ticks);assert(pc_mark(&c,99));
 assert(!pc_mark(&c,301*PF_SECOND));assert(pc_mark(&c,302*PF_SECOND));pc_tick(&c,301*PF_SECOND-1);assert(!c.meta.ticks);
 assert(!pf_activate(&c,11));pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,1,4096);
 pc_tick(&c,301*PF_SECOND+123);assert(c.meta.actual_start_ns==301*PF_SECOND+123 && c.meta.ticks==1);
 pc_tick(&c,346*PF_SECOND);assert(c.meta.state==PC_COMPLETE && c.meta.reason==PC_NORMAL && c.meta.ticks==1);
 assert(pc_mark(&c,347*PF_SECOND));assert(!pc_seal(&c,fail_sink,0) && c.meta.state==PC_FAILED && c.meta.reason==PC_IO);puts("PASS manual prebind, indefinite armed, one-shot, requested/effective, exclusive end");}
