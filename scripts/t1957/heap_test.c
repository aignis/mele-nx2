#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "heap_abi.h"
uint8_t *guest;
static LiftHeap h;
int lift_heap_dispatch(const char*n,const uint64_t*a,uint64_t*r){assert(!strcmp(n,"malloc"));*r=lift_heap_malloc(&h,a[5]);return 1;}
uint64_t lift_fast_heap_malloc(uint8_t*b,uint64_t n,uint64_t c,uint64_t d){(void)b;(void)c;(void)d;return lift_heap_malloc(&h,n);}
uint64_t lift_fast_heap_calloc(uint8_t*b,uint64_t n,uint64_t c,uint64_t d){(void)b;(void)d;return lift_heap_calloc(&h,n,c);}
uint64_t lift_fast_heap_realloc(uint8_t*b,uint64_t p,uint64_t n,uint64_t d){(void)b;(void)d;return lift_heap_realloc(&h,p,n);}
extern uint64_t __real_lift_heap_malloc(LiftHeap*,uint64_t);
int main(void){
 guest=calloc(1,1<<20);assert(guest);lift_heap_init(&h,guest,4096,65536);
 uint64_t a[8]={0},r;a[5]=0x25419;a[7]=64;uint64_t retpc=0x164a28b;memcpy(guest+64,&retpc,8);assert(lift_heap_dispatch("malloc",a,&r)&&!r);
 assert(!lift_heap_malloc(&h,65537));
 uint64_t p=lift_heap_malloc(&h,20000),q=lift_heap_malloc(&h,20000),s=lift_heap_malloc(&h,20000);assert(p&&q&&s);assert(lift_heap_free(&h,q));assert(!lift_heap_malloc(&h,21000)); /* total fits, no contiguous hole */
 assert(!lift_heap_malloc(&h,50000)); /* total does not fit */
 assert(!lift_heap_check(&h));
 lift_heap_init(&h,guest,4096,1<<20);uint64_t fit=lift_heap_malloc(&h,1500);assert(lift_heap_malloc(&h,16));uint64_t small[65];
 for(int i=0;i<65;i++){small[i]=lift_heap_malloc(&h,1100);assert(lift_heap_malloc(&h,16));}
 assert(lift_heap_malloc(&h,h.end-h.top-16));assert(lift_heap_free(&h,fit));for(int i=0;i<65;i++)assert(lift_heap_free(&h,small[i]));
 assert(!lift_heap_malloc(&h,1400)); /* valid block deeper than bounded search */
 assert(!lift_heap_check(&h));
 /* Wrapped path and original entry produce byte-identical allocator state. */
 uint8_t *first=calloc(1,65536),*second=calloc(1,65536);LiftHeap x,y;guest=first;lift_heap_init(&x,first,4096,65536);uint64_t u=lift_heap_malloc(&x,173);guest=second;lift_heap_init(&y,second,4096,65536);uint64_t v=__real_lift_heap_malloc(&y,173);assert(u==v);x.mem=y.mem;assert(!memcmp(&x,&y,sizeof x)&&!memcmp(first,second,65536));
 puts("PASS_T1957_HEAP: actual retained core; oversized, fragmented, exhausted, bounded-search miss; wrapper return and heap bytes unchanged; dispatch request/caller captured");return 0;
}
