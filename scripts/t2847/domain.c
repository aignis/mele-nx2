#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
typedef struct { uint64_t key; void (*fn)(void); } Row;
extern const Row recomp_dispatch_rows[];
extern const size_t recomp_dispatch_count;
extern void *recomp_lookup_guest(uint64_t);
#ifdef LIFT_INDIRECT_ROW_CACHE
extern const Row *recomp_indirect_row_cache[4096];
#endif
static void check(uint64_t key,void *want){
 assert(recomp_lookup_guest(key)==want);
#ifdef LIFT_INDIRECT_ROW_CACHE
 if(want){const Row *r=__atomic_load_n(&recomp_indirect_row_cache[(key^(key>>12))&4095],__ATOMIC_ACQUIRE);assert(r->key==key && (void*)r->fn==want);}
#endif
}
int __wrap_main(void){
 assert(recomp_dispatch_count==75320);
 for(size_t i=0;i<recomp_dispatch_count;i++){
  const Row *r=&recomp_dispatch_rows[i];assert(r->fn);if(i)assert(r[-1].key<r->key);
  check(r->key,(void*)r->fn);
  if(r->key && (!i||r[-1].key!=r->key-1))check(r->key-1,0);
  if(i+1==recomp_dispatch_count||r[1].key!=r->key+1)check(r->key+1,0);
 }
 check(0,0);check(UINT64_MAX,0);check(1ull<<63,0);check(0x100000000ull,0);
 puts("FULL_CORPUS_LOOKUP_PASS rows=75320 exact_targets=75320 adjacent_absent=pass high=pass publication=pass");return 0;
}
