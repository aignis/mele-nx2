#include <time.h>
static unsigned repetitions;
static uint64_t timing_ns,timing_traversals,timing_checksum;
extern "C" uint64_t candidate_budget(GuestContext*,uint64_t);
static uint64_t now_ns(){timespec t;assert(!clock_gettime(CLOCK_MONOTONIC_RAW,&t));return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
template<bool CountCallbacks> static bool execute_tree(GuestContext&c,unsigned quota){
 while(c.rip!=0x1234cafe){
  if(!quota)return false;
  if(c.rip==0x300000){
   if constexpr(CountCallbacks)callbacks++;
   c.rax=1;memcpy(&c.rip,c.mem_base+c.rsp,8);c.rsp+=8;quota--;continue;
  }
  uint64_t consumed=candidate_budget(&c,quota);
  if(!consumed||consumed>quota)return false;
  quota-=consumed;
 }
 return true;
}
static bool run(GuestContext&c,unsigned quota){
 if(!quota)return false;
 const size_t page=4096,n=c.mem_size;GuestContext initial=c;
 uint8_t*before=(uint8_t*)malloc(n),*after=(uint8_t*)malloc(n);assert(before&&after);memcpy(before,c.mem_base,n);
 assert(execute_tree<true>(c,quota));GuestContext expected=c;memcpy(after,c.mem_base,n);
 // Check the actual diagnostics-OFF candidate against instruction semantics before timing.
 memcpy(c.mem_base,before,n);c=initial;unsigned reference_quota=quota;
 while(c.rip!=0x1234cafe){assert(reference_quota--);if(c.rip==0x300000){c.rax=1;memcpy(&c.rip,c.mem_base+c.rsp,8);c.rsp+=8;}else tree_step(&c);}
 assert(!memcmp(&c,&expected,sizeof c));assert(!memcmp(c.mem_base,after,n));
 size_t*dirty=(size_t*)malloc((n/page+1)*sizeof(size_t));assert(dirty);size_t changed=0;
 for(size_t p=0;p<n;p+=page)if(memcmp(before+p,after+p,n-p<page?n-p:page))dirty[changed++]=p;
 for(unsigned repeat=0;repeat<repetitions;repeat++){
  for(size_t j=0;j<changed;j++){size_t p=dirty[j];memcpy(c.mem_base+p,before+p,n-p<page?n-p:page);}
  c=initial;
  uint64_t t0=now_ns();bool done=execute_tree<false>(c,quota);uint64_t t1=now_ns();
  assert(done);timing_ns+=t1-t0;timing_traversals++;
  assert(!memcmp(&c,&expected,sizeof c));
  for(size_t j=0;j<changed;j++){size_t p=dirty[j];assert(!memcmp(c.mem_base+p,after+p,n-p<page?n-p:page));}
  timing_checksum+=c.rax+c.rsp+c.pf+c.af;
 }
 assert(!memcmp(c.mem_base,after,n));free(dirty);free(after);free(before);return true;
}
