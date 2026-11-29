// Route counters live only in site-probes.cpp; concurrent accesses are uninstrumented.
#define T1134_AUDIT_PREFIX "t1134_stress_"
#include "ordered_model.h"
#include "lift_cpp_core_model.h"
#include "platform.h"
#include <pthread.h>
#include <sys/mman.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>
#include <assert.h>
static thread_local uint64_t events[4];
void t1134_event(unsigned k){++events[k];}
extern "C" uint64_t t1134_probe(unsigned,unsigned char*,uint64_t,uint64_t);
static uint64_t now(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static unsigned errors;
static void bad(const char *reason,unsigned off,uint64_t got,uint64_t expected){if(__atomic_fetch_add(&errors,1,__ATOMIC_RELAXED)<8)fprintf(stderr,"ERROR %s off=%u got=%llx expected=%llx\n",reason,off,(unsigned long long)got,(unsigned long long)expected);}
static unsigned policy;
static uint64_t writer_mask;
static inline uint64_t read32(unsigned char*m,uint64_t a){return policy?rd_site<0x605143>(m,a,4):rd(m,a,4);}
static inline void writeN(unsigned char*m,uint64_t a,unsigned n,uint64_t v){if(policy)wr_site<0x605390>(m,a,n,v);else wr(m,a,n,v);}
struct Shared {unsigned char *m;unsigned offset,count;bool producer,overlap,tearing;unsigned width;uint64_t reads,torn,counts[5];};
static void pin_worker(bool producer){unsigned order1[]={4,3,2,1,0,6,7,5},order2[]={5,4,3,2,1,0,6,7};auto order=producer?order1:order2;int chosen=-1;uint64_t excluded=0;if(!producer){while(!(excluded=__atomic_load_n(&writer_mask,__ATOMIC_ACQUIRE)))sched_yield();}for(unsigned i=0;i<8;i++){if(excluded&(1ull<<order[i]))continue;cpu_set_t set;CPU_ZERO(&set);CPU_SET(order[i],&set);if(!sched_setaffinity(0,sizeof set,&set)){chosen=order[i];break;}}if(chosen<0){fprintf(stderr,"no distinct worker CPU available\n");exit(22);}if(producer)__atomic_store_n(&writer_mask,t1134_affinity(),__ATOMIC_RELEASE);printf("WORKER role=%s cpu=%d actual=%u mask=%llx freq_khz=%ld\n",producer?"writer":"reader",chosen,t1134_cpu(),(unsigned long long)t1134_affinity(),t1134_freq(t1134_cpu()));}
static void *worker(void *arg){auto &x=*(Shared*)arg;pin_worker(x.producer);x.counts[4]=t1134_affinity();memset(events,0,sizeof events);uint64_t deadline=now()+30000000000ull;unsigned spins=0;auto m=x.m;unsigned pos=8192+x.offset;
 if(x.tearing){
  if(x.producer){for(unsigned i=0;i<x.count;i++)writeN(m,pos,x.width,i&1?0xaaaaaaaa:0x55555555);}
  else{uint64_t mask=x.width==2?0xffff:0xffffffff;for(unsigned i=0;i<x.count;i++){uint64_t v=x.width==4?read32(m,pos):(policy?rd_site<0x605382>(m,pos,2):rd(m,pos,2));x.reads++;if(v!=(0xaaaaaaaa&mask)&&v!=(0x55555555&mask))x.torn++;}}
 }else{
  for(unsigned seq=1;seq<=x.count;seq++){
   unsigned waitpos=x.producer?0:64;uint64_t target=x.producer?seq-1:seq;
   while(read32(m,waitpos)!=target){if((++spins&4095)==0 && now()>deadline){bad("timeout",x.offset,seq,target);goto done;}if((spins&255)==0)sched_yield();}
   uint32_t v=seq*0x1020305u^x.offset,expected=v;
   if(x.overlap)expected=(v&0xff0000ffu)|((seq&0xffffu)<<8);
   if(x.producer){writeN(m,pos,4,v);if(x.overlap)writeN(m+1,pos,2,seq);writeN(m,pos+8,4,~expected);writeN(m,64,4,seq);}
   else{uint64_t a=read32(m+1,pos-1),b=read32(m,pos+8);if(a!=expected||b!=uint32_t(~expected))bad("publication_alias_overlap",x.offset,a,expected);writeN(m,0,4,seq);x.reads++;}
  }
 }
 done:memcpy(x.counts,events,sizeof events);return nullptr;
}
int main(){t1134_platform_init();size_t page=sysconf(_SC_PAGESIZE);assert(page>=4096);auto mapping=(unsigned char*)mmap(nullptr,page*6,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(mapping!=MAP_FAILED);auto m=mapping+page;assert(!mprotect(m,page*4,PROT_READ|PROT_WRITE));
 const unsigned offsets[]={0,1,2,3,12,13,14,15,60,61,62,63,4092,4093,4094,4095};uint64_t handoffs=0,tearing_reads=0,unaligned_witnesses=0;
 // Every site and offset is probed sequentially, with route counts and guards.
 for(unsigned site=0;site<23;site++)for(unsigned off=0;off<128;off++){
  memset(m+8192+off,0x5a,16);memset(events,0,sizeof events);uint64_t v=t1134_probe(site,m,8192+off,0x12345678);(void)v;
  extern const unsigned widths[23],kinds[23],fixed[23];unsigned n=widths[site];bool fast=lift_cpp_access_mode&&!fixed[site]&&!((uintptr_t(m+8192+off))&(n-1));unsigned expected=kinds[site]?(fast?1:3):(fast?0:2);
  for(unsigned k=0;k<4;k++)if(events[k]!=(k==expected))bad("site_route",off,events[k],k==expected);
 }
 extern const unsigned widths[23];
 for(unsigned site=0;site<23;site++){t1134_probe(site,m,0,0x12345678);t1134_probe(site,m,page*4-widths[site],0x12345678);}
 printf("GUARD_EDGES PASS sites=23 endpoints=2 no_widened_access=1\n");
 for(policy=0;policy<2;policy++){
  for(unsigned overlap=0;overlap<2;overlap++)for(unsigned off:offsets){memset(m,0,page*4);Shared writer={m,off,25000,true,bool(overlap),false,4,0,0,{}},reader={m,off,25000,false,bool(overlap),false,4,0,0,{}};pthread_t a,b;writer_mask=0;assert(!pthread_create(&a,nullptr,worker,&writer));assert(!pthread_create(&b,nullptr,worker,&reader));assert(!pthread_join(a,nullptr));assert(!pthread_join(b,nullptr));assert(writer.counts[4]!=reader.counts[4]);handoffs+=reader.reads;printf("PUBLICATION policy=%u overlap=%u off=%u handoffs=%llu errors=%u\n",policy,overlap,off,(unsigned long long)reader.reads,errors);if(errors)return 2;}
  for(unsigned width=2;width<=4;width+=2)for(unsigned off:offsets){memset(m,0,page*4);writeN(m,8192+off,width,0xaaaaaaaa);Shared writer={m,off,250000,true,false,true,width,0,0,{}},reader={m,off,250000,false,false,true,width,0,0,{}};pthread_t a,b;writer_mask=0;assert(!pthread_create(&a,nullptr,worker,&writer));assert(!pthread_create(&b,nullptr,worker,&reader));assert(!pthread_join(a,nullptr));assert(!pthread_join(b,nullptr));assert(writer.counts[4]!=reader.counts[4]);tearing_reads+=reader.reads;bool aligned=!(uintptr_t(m+8192+off)&(width-1));if(aligned&&reader.torn)bad("aligned_tearing",off,reader.torn,0);if(!aligned)unaligned_witnesses+=reader.torn;printf("TEARING policy=%u width=%u off=%u aligned=%u reads=%llu witnesses=%llu nontearing_required=%u\n",policy,width,off,aligned,(unsigned long long)reader.reads,(unsigned long long)reader.torn,aligned);if(errors)return 3;}
 }
 printf("STRESS PASS rcpc=%u sites=23 offsets=128 publication_handoffs=%llu tearing_reads=%llu unaligned_witnesses=%llu errors=%u fallback_atomicity=NOT_GUARANTEED\n",t1134_rcpc,(unsigned long long)handoffs,(unsigned long long)tearing_reads,(unsigned long long)unaligned_witnesses,errors);return 0;
}
