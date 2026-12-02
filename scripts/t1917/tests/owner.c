#include "profiler.h"
#include <assert.h>
#include <pthread.h>
static int key;
static void *contend(void*x){(void)x;assert(pf_activate(&key,22)==PF_BIND_CONFLICT);return 0;}
static PfSample sample(unsigned owner){const PfSample *s;pf_sample_thread(1,owner);size_t n=pf_records(&s);assert(n);return s[n-1];}
int main(void){assert(!pf_configure(1));assert(!pf_activate(&key,11));pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x123,1000);PfSample a=sample(11);assert(a.coverage==PF_VALID);pthread_t t;pthread_create(&t,0,contend,0);pthread_join(t,0);PfSample b=sample(11);assert(b.function==a.function&&b.generation==a.generation&&b.coverage==PF_VALID);assert(!pf_activate(0,0));assert(!pf_activate(&key,33));PfSample c=sample(33);assert(c.generation==a.generation+1&&c.coverage!=PF_VALID);pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x456,1000);assert(!pf_activate(0,0));assert(!pf_activate(&key,33));c=sample(33);assert(c.generation==a.generation+1&&c.function==0x456&&c.coverage==PF_VALID);return 0;}
