#include "profiler.h"
#include <pthread.h>
#include <assert.h>
#include <stdatomic.h>
#include <stdio.h>
static int key;static atomic_uint done;
static void*producer(void*p){(void)p;assert(!pf_activate(&key,11));pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,1,4096);pf_event(PF_HLE_IN,0,0);
 for(unsigned i=0;i<200000;i++)pf_hle_publish(-1,i+1,((uint64_t)(i+1)<<32)|i,1,1,0);
 atomic_store(&done,1);return 0;}
int main(void){assert(!pf_configure(1));pthread_t t;assert(!pthread_create(&t,0,producer,0));
 while(!atomic_load(&done)){pf_sample_thread(1,11);}
 pthread_join(t,0);const PfSample*s;size_t n=pf_records(&s);unsigned valid=0;
 for(size_t i=0;i<n;i++)if(s[i].hle_known){assert(s[i].coverage==PF_HLE && (s[i].site>>32)==s[i].shim && (uint32_t)s[i].site==s[i].shim-1);valid++;}
 assert(valid);printf("PASS coherent concurrent records=%zu known=%u lost=%llu\n",n,valid,(unsigned long long)pf_lost());}
