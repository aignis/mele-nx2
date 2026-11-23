#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <sys/mman.h>
#include <stdio.h>
#include "lift_videocore_bridge.h"
uint8_t *guest;
unsigned long long lift_tier2_counts[7];
static unsigned calls;
static uint64_t addresses[4], sizes[4];
uint64_t me1_heap_top(void) { return 0; }
void lift_vc_invalidate_memory(uint64_t a, size_t n) { assert(calls < 4); addresses[calls]=a; sizes[calls++]=n; }
int lift_vc_init(void *w, uint32_t x, uint32_t y, void *g, size_t s) { (void)w;(void)x;(void)y;(void)g;(void)s;return 0; }
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *b) { (void)s;(void)n;(void)a;(void)b;return 0; }
int lift_vc_submit_gfx(const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc) { (void)d;(void)nd;(void)c;(void)nc;return 0; }
int lift_vc_present(uint32_t i,uint64_t a) { (void)i;(void)a;return 0; }
void lift_vc_shutdown(void) {}
extern int lift_heap_dispatch(const char *,const uint64_t *,uint64_t *);
extern uint64_t lift_fast_heap_calloc(uint8_t *,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_realloc(uint8_t *,uint64_t,uint64_t,uint64_t);
static uint64_t alloc(uint64_t n) { uint64_t a[16]={0},r; a[5]=n; assert(lift_heap_dispatch("malloc",a,&r)); return r; }
int main(void) {
 guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0); assert(guest!=MAP_FAILED);
 alloc(8); assert(lift_fast_heap_calloc(guest,2,4,0) && !calls);
 assert(!lift_vc_bridge_start(NULL,1920,1080,guest,0xe0000000ULL));
 uint64_t p=lift_fast_heap_calloc(guest,5,9,0); assert(p && calls==1 && addresses[0]==p && sizes[0]==45);
 calls=0; assert(!lift_fast_heap_calloc(guest,UINT64_MAX,2,0) && !calls);
 assert(lift_fast_heap_realloc(guest,0x1234,8,0)==UINT64_MAX && !calls);
 assert(!lift_fast_heap_realloc(guest,p,UINT64_MAX,0) && !calls);
 assert(lift_fast_heap_realloc(guest,p,0,0)==p && !calls);
 alloc(32); uint64_t q=lift_fast_heap_realloc(guest,p,4096,0);
 assert(q && q!=p && calls==2 && addresses[0]==p && sizes[0]==48 && addresses[1]==q && sizes[1]==48);
 calls=0; assert(lift_fast_heap_realloc(guest,q,16,0)==q && calls==1 && addresses[0]==q+16 && sizes[0]==4080);
 calls=0; assert(lift_fast_heap_calloc(guest,0,4,0) && calls==1 && sizes[0]==1);
 calls=0; lift_vc_bridge_stop(); assert(lift_fast_heap_calloc(guest,2,4,0) && !calls);
 assert(lift_fast_heap_realloc(guest,q,8192,0) && !calls);
 puts("VC_TIER2_HEAP_PASS");
}
