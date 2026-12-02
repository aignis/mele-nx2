#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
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
static void *oracle(uint64_t rip) {
 size_t lo=0,hi=recomp_dispatch_count;
 while(lo<hi){size_t m=(lo+hi)/2;if(recomp_dispatch_rows[m].key<rip)lo=m+1;else hi=m;}
 return lo<recomp_dispatch_count && recomp_dispatch_rows[lo].key==rip ? (void*)recomp_dispatch_rows[lo].fn:0;
}
static void compare(uint64_t k){assert(recomp_lookup_guest(k)==oracle(k));}
int main(void) {
 recomp_lookup_calls=65535; recomp_sample_enabled=0;
 for(size_t i=0;i<recomp_dispatch_count;i++) {
  assert(recomp_lookup_guest(recomp_dispatch_rows[i].key)==(void*)recomp_dispatch_rows[i].fn);
  if(i && recomp_dispatch_rows[i-1].key+1<recomp_dispatch_rows[i].key)
   assert(!recomp_lookup_guest(recomp_dispatch_rows[i-1].key+1));
 }
 compare(0); compare(UINT64_MAX);
 for(size_t i=0;i<recomp_dispatch_count;i++) {
  uint64_t k=recomp_dispatch_rows[i].key;compare(k-1);compare(k+1);
  compare(k|UINT64_C(0x100000000));compare(k|UINT64_C(0x8000000000000000));
 }
 uint64_t rng=123456789;
 for(unsigned i=0;i<200000;i++){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;compare(rng);}
 clock_t start=clock();volatile uintptr_t sink=0;
 for(unsigned i=0;i<500000;i++)sink^=(uintptr_t)recomp_lookup_guest(recomp_dispatch_rows[(i*7919ul)%recomp_dispatch_count].key);
 double hash_s=(double)(clock()-start)/CLOCKS_PER_SEC;start=clock();
 for(unsigned i=0;i<500000;i++)sink^=(uintptr_t)oracle(recomp_dispatch_rows[(i*7919ul)%recomp_dispatch_count].key);
 printf("LOCAL hash_seconds=%.6f binary_seconds=%.6f sink=%lu\n",hash_s,(double)(clock()-start)/CLOCKS_PER_SEC,(unsigned long)sink);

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
