#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
extern unsigned long recomp_lookup_calls;
extern int recomp_sample_enabled;
extern void *recomp_lookup_guest(uint64_t);
typedef struct { uint64_t key; void (*fn)(void); } Row;
extern const Row recomp_dispatch_rows[];
extern const size_t recomp_dispatch_count;
static unsigned long callbacks, seen[32];
static int reenter;
void recomp_note_target(uint64_t rip,unsigned long n) {
 assert(!(n&65535)); assert(n/65536<32);
 __atomic_add_fetch(&seen[n/65536],1,__ATOMIC_RELAXED);
 __atomic_add_fetch(&callbacks,1,__ATOMIC_RELAXED);
 if(reenter) assert(recomp_lookup_guest(rip)==(void*)recomp_dispatch_rows[0].fn);
}
static void *worker(void *unused) {
 (void)unused;
 for(unsigned i=0;i<100000;i++) {
  size_t k=(i*7919ul)%recomp_dispatch_count;
  assert(recomp_lookup_guest(recomp_dispatch_rows[k].key)==(void*)recomp_dispatch_rows[k].fn);
 }
 return 0;
}
int main(void) {
 recomp_lookup_calls=65535; recomp_sample_enabled=0;
 for(size_t i=0;i<recomp_dispatch_count;i++) {
  assert(recomp_lookup_guest(recomp_dispatch_rows[i].key)==(void*)recomp_dispatch_rows[i].fn);
  if(i && recomp_dispatch_rows[i-1].key+1<recomp_dispatch_rows[i].key)
   assert(!recomp_lookup_guest(recomp_dispatch_rows[i-1].key+1));
 }
 assert(!recomp_lookup_guest(UINT64_MAX));
 assert(recomp_lookup_calls==65535 && !callbacks);
 recomp_sample_enabled=1; reenter=1;
 assert(recomp_lookup_guest(recomp_dispatch_rows[0].key)==(void*)recomp_dispatch_rows[0].fn);
 assert(recomp_lookup_calls==65537 && callbacks==1 && seen[1]==1);
 reenter=0;
 pthread_t t[8];
 for(int i=0;i<8;i++) assert(!pthread_create(t+i,0,worker,0));
 for(int i=0;i<8;i++) assert(!pthread_join(t[i],0));
 assert(recomp_lookup_calls==865537 && callbacks==13);
 for(int i=1;i<=13;i++) assert(seen[i]==1);
 recomp_sample_enabled=0; worker(0); assert(recomp_lookup_calls==865537);
 puts("COUNTER_PASS OFF/all-rows/misses ON/cross65536/reentry threads=8 calls=800000 cadence=13");
}
