#include "profiler.h"
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
static int keys[65];
static void*contender(void*p){(void)p;assert(pf_activate(keys,22)==PF_BIND_CONFLICT);return 0;}
int main(void){
 assert(!pf_configure(1));assert(!pf_activate(keys,11));pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x123,0x1000);
 pthread_t t;assert(!pthread_create(&t,0,contender,0));pthread_join(t,0);
 const PfSample*s;pf_sample_thread(1,11);assert(pf_records(&s)==1&&s[0].coverage==PF_VALID&&s[0].function==0x123);
 uint64_t gen=s[0].generation;assert(!pf_activate(0,0));pf_reset(keys);assert(!pf_activate(keys,33));
 pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x456,0x1000);pf_sample_thread(2,33);
 assert(pf_records(&s)==2&&s[1].generation>gen&&s[1].thread==33&&s[1].coverage==PF_VALID&&s[1].function==0x456);
 assert(!pf_activate(0,0));for(unsigned i=1;i<64;i++)assert(!pf_activate(&keys[i],44));
 assert(pf_activate(&keys[64],55)==PF_BIND_CAPACITY);
 PfRejections r;pf_rejections(&r);assert(r.capacity==1&&r.conflict==1&&r.result==PF_BIND_CAPACITY&&r.key==(uintptr_t)&keys[64]&&r.requested_owner==55&&!r.existing_owner);
 assert(!pf_activate(keys,66));assert(!pthread_create(&t,0,contender,0));pthread_join(t,0);pf_rejections(&r);
 assert(r.conflict==2&&r.result==PF_BIND_CONFLICT&&r.key==(uintptr_t)keys&&r.requested_owner==22&&r.existing_owner==66);
 puts("PASS retirement generation reuse, foreign conflict preserves owner, capacity diagnostic");
}
