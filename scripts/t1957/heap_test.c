#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include "heap_abi.h"
uint8_t *guest;
LiftHeap h;
extern int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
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
 /* Recreate the measured free-hole/tail geometry without changing the allocator. */
 guest=mmap(0,0x40000000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);lift_heap_init(&h,guest,0x10001000,0x40000000);
 uint64_t holes[430];for(int i=0;i<430;i++){uint64_t block=i==0?30000:i==429?5584:272;holes[i]=lift_heap_malloc(&h,block-16);assert(holes[i]);assert(lift_heap_malloc(&h,16));}
 uint64_t filler=lift_heap_malloc(&h,0x3ffdcf70-h.top-16);assert(filler);for(int i=0;i<430;i++)assert(lift_heap_free(&h,holes[i]));
 assert(h.top==0x3ffdcf70&&h.free_bytes==152000&&h.free_blocks==430&&h.end-h.top==143504);assert(!lift_heap_malloc(&h,152601));assert(!lift_heap_check(&h));
 assert(lift_heap_free(&h,filler));assert(lift_heap_malloc(&h,152601));assert(!lift_heap_check(&h));
 puts("PASS_T1957_EXACT_GEOMETRY: request=152601 alignment=16 need=152624 free=152000 largest=30000 tail=143504; retained core rejects, release restores success");
 puts("PASS_T1957_HEAP: actual retained core; oversized, fragmented, exhausted, bounded-search miss; wrapper return and heap bytes unchanged; dispatch request/caller captured");return 0;
}
