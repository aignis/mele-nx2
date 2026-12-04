#include "counters.c"
#include <pthread.h>
#include <assert.h>
#include <stdio.h>
static void *job(void *x){uintptr_t i=(uintptr_t)x;for(unsigned n=0;n<10000;n++){t3081_event(0x1000+i*16,0x5000+i,1,0,0);t3081_event(0x1000+i*16,0x5000+i,1,1,n%7?0:UINT64_MAX);}return 0;}
int main(void){pthread_t t[8];atomic_store(&t3081_enabled,1);for(uintptr_t i=0;i<8;i++)assert(!pthread_create(t+i,0,job,(void*)i));for(int i=0;i<8;i++)pthread_join(t[i],0);atomic_store(&t3081_enabled,0);assert(t3081_count==8&&!t3081_active&&!t3081_thread_overflow);uint64_t total=0;for(int i=0;i<8;i++){assert(t3081_threads[i].tid&&!t3081_threads[i].overflow);for(int j=0;j<512;j++){Row*r=&t3081_threads[i].rows[j];assert(r->entry==r->done);if(r->entry){assert(r->entry==10000&&r->maxret==1429);total+=r->entry;}}}assert(total==80000);job(0);assert(t3081_count==8);puts("PASS eight threads 80000 exact entries/returns; per-thread max1429; disabled call ignored");}
