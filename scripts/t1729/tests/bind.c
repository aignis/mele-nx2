#include "profiler.h"
#include <assert.h>
#include <pthread.h>
static void *contend(void*x){assert(pf_activate(x,22)==PF_BIND_CONFLICT);return 0;}
int main(void){int key;assert(!pf_configure(1));assert(!pf_activate(&key,11));pthread_t t;pthread_create(&t,0,contend,&key);pthread_join(t,0);assert(!pf_activate(0,0));assert(!pf_activate(&key,33));PfBindTrace a[512];size_t n=pf_bind_trace(a,512);assert(n==4);assert(a[0].kind==1&&a[0].requested==11);assert(a[1].kind==3&&a[1].existing==11&&a[1].requested==22);assert(a[2].kind==2);assert(a[3].kind==1&&a[3].generation==2);assert(pf_bind_trace(a,2)==2);for(int i=0;i<600;i++)pf_activate(&key,33);assert(pf_bind_trace(a,512)==512);return 0;}
