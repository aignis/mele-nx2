#include "lift_videocore_bridge.h"
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <stdio.h>
uint8_t *guest;
const char *lift_last_shim;
static volatile int wrote,finished;
void me1_threads_init(uint64_t); int me1_thread_create(uint64_t,uint64_t); void me1_yield(void);
void lift_hle_enter(void); void lift_hle_leave(void); void lift_quota_tick(void);
extern unsigned lift_yield_quota;
static uint64_t worker(uint64_t x){(void)x;wrote=1;return 0;}
void *recomp_lookup_guest(uint64_t x){(void)x;return (void*)worker;}
uint64_t call_guest_thread(uint64_t f,uint64_t b,uint64_t s,uint64_t t,uint64_t a){(void)b;(void)s;(void)t;return ((uint64_t(*)(uint64_t))(uintptr_t)f)(a);}
int lift_vc_init(void *w,uint32_t x,uint32_t y,void *g,size_t n){(void)w;(void)x;(void)y;(void)g;(void)n;return 0;}
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *b){(void)s;(void)n;(void)a;(void)b;return 0;}
int lift_vc_submit_gfx(const LiftVcSpan *d,uint32_t n,const LiftVcSpan *c,uint32_t m){(void)d;(void)n;(void)c;(void)m;for(int i=0;i<10000;i++)lift_quota_tick();assert(!wrote);finished=1;return 0;}
int lift_vc_present(uint32_t i,uint64_t a){(void)i;(void)a;return 0;}
void lift_vc_invalidate_memory(uint64_t a,size_t n){(void)a;(void)n;}
void lift_vc_shutdown(void){}
int main(void){guest=calloc(1,65536);assert(guest);me1_threads_init(0x1000);lift_yield_quota=1;assert(me1_thread_create(1,0)>=0);
 assert(!lift_vc_bridge_start(NULL,1,1,guest,65536));uint32_t w=3;LiftVcSpan d={128,&w,1},c={0};
 lift_hle_enter();assert(!lift_vc_bridge_submit(&d,1,&c,1,0,0));assert(finished && !wrote);lift_hle_leave();
 me1_yield();assert(wrote);lift_vc_bridge_stop();puts("VC_SYNC_FIBER_PASS");return 0;}
