/* Host diagnostic accounting contract; run as AArch64 under QEMU. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <sys/mman.h>
#include "lift_heap_core.h"
#define ME1_HOST_BENCH 1
#define LIFT_LOADING_MEMORY 1
#define LIFT_GUEST_SIZE (2u<<20)
static uint8_t *guest;
static LiftHeap g_heap;
#include "loading_memory_heap.h"
extern void *ooz_malloc(size_t);
extern void ooz_free(void*);
extern uint64_t loading_ooz_live(void);
long long me1_ooz_decompress(const unsigned char *s,size_t n,unsigned char *d,size_t z) {
 (void)s;(void)n;(void)d;(void)z;abort();
}
int main(void) {
 void *scratch=ooz_malloc(100);assert(scratch && loading_ooz_live()==100);
 assert(!ooz_malloc(SIZE_MAX) && loading_ooz_live()==100);
 ooz_free(scratch);ooz_free(NULL);assert(!loading_ooz_live());
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(guest!=MAP_FAILED);
 lift_heap_init(&g_heap,guest,4096,LIFT_GUEST_SIZE);
 uint64_t ret=0x441f8;memcpy(guest+128,&ret,8);
 /* The diagnostic peek must also work when the guest stack page is protected. */
 assert(mprotect(guest,4096,PROT_NONE)==0);
 uint64_t p=lift_heap_memalign(&g_heap,16,446664);
 uint64_t q=lift_heap_memalign(&g_heap,16,101);
 loading_alloc(p,446664,128);loading_alloc(q,101,128);
 assert(loading_oodle_requested==446765 && loading_oodle_blocks==2);
 assert(loading_oodle_usable==g_heap.live_bytes);
 assert(lift_heap_free(&g_heap,p));loading_release(p);
 assert(loading_oodle_requested==101 && loading_oodle_blocks==1);
 assert(lift_heap_free(&g_heap,q));loading_release(q);
 assert(!loading_oodle_blocks && !loading_oodle_requested && !loading_oodle_usable);
 /* Failed calls do not create blocks; freed address reuse does not double-count. */
 loading_alloc(0,446664,128);
 for(unsigned i=0;i<100;i++) {
  p=lift_heap_memalign(&g_heap,16,101);loading_alloc(p,101,128);
  assert(loading_oodle_requested==101);assert(lift_heap_free(&g_heap,p));loading_release(p);
 }
 assert(!loading_oodle_requested && !loading_oodle_overflow);
 assert(!lift_heap_check(&g_heap));
 puts("LOADING_MEMORY_FIXTURE PASS protected stack, nested bytes, free, failed allocation, reuse");
 return 0;
}
