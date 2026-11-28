
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <pthread.h>
#include <string.h>
uint8_t arena[4096],*guest=arena;static _Thread_local int slot=-1;static int next;
int me1_current_slot(void){return slot;}
int __real_me1_thread_create(uint64_t e,uint64_t a){(void)e;(void)a;return next++%2;}
uint64_t __real_lift_fast_timecounter(uint8_t*g,uint64_t a,uint64_t b,uint64_t c){return 12345;}
extern int __wrap_me1_thread_create(uint64_t,uint64_t);
extern int t907_replay(const char*,const uint64_t*,uint64_t*);
extern uint64_t t907_record(const char*,const uint64_t*,uint64_t);
static void call(const char*n,uint64_t *a,uint64_t want){
 uint64_t v=0;if(!t907_replay(n,a,&v)){v=want;t907_record(n,a,v);}
 if(v!=want)exit(4);
}
static void *worker(void*p){
 slot=(int)(intptr_t)p;uint64_t a[12]={0};a[5]=64+slot*64;
 call("sceKernelGetTscFrequency",a,1000000000);
 call("sceKernelGetProcessTimeCounter",a,900+slot);
 memset(guest+a[5],37+slot,16);
 if(getenv("T907_MODE")[0]=='r'&&!strcmp(getenv("T907_MODE"),"replay"))memset(guest+a[5],0,16);
 call("sceKernelGettimeofday",a,0);
 for(int i=0;i<16;i++)if(guest[a[5]+i]!=37+slot)exit(5);
 if(getenv("BAD_API"))call("time",a,0);
 if(getenv("BAD_ORD"))call("sceKernelGettimeofday",a,0);
 return 0;
}
int main(void){
 for(int generation=0;generation<2;generation++){
 int s[2];for(int j=0;j<2;j++)s[j]=__wrap_me1_thread_create(100+j,0);
 pthread_t threads[2];for(int k=0;k<2;k++){int j=!strcmp(getenv("T907_MODE"),"replay")?1-k:k;
 pthread_create(&threads[k],0,worker,(void*)(intptr_t)s[j]);}
 for(int k=0;k<2;k++){pthread_join(threads[k],0);}
 }return 0;
}
