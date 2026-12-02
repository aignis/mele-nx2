#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "lift_guest_arena.h"
#include "lift_heap_core.h"
uint8_t *guest;
void me1_threads_init(void){} /* Not called: layout test exercises map only. */
int main(void){
 assert(LIFT_GUEST_SIZE==0x140000000ull);assert(!lift_arena_map());
 guest[0x90200000ull]=0x57;guest[LIFT_GUEST_SIZE-1]=0x78;
 LiftHeap h;lift_heap_init(&h,guest,0x10001000ull,0x90001000ull);
 assert(h.end-h.base==0x80000000ull);
 uint64_t p=lift_heap_malloc(&h,0x7ffffff0ull);assert(p==h.base+16);
 guest[p]=0x34;guest[p+0x7fffffefull]=0x56;
 assert(!lift_heap_malloc(&h,1));assert(!lift_heap_malloc(&h,UINT64_MAX));
 assert(!lift_heap_check(&h));assert(lift_heap_free(&h,p));assert(!lift_heap_check(&h));
 assert(guest[0x90200000ull]==0x57 && guest[LIFT_GUEST_SIZE-1]==0x78);
 puts("PASS_5G_ARENA_2G_HEAP_EXACT_BOUNDARY_DIRECT_SENTINELS");return 0;
}
