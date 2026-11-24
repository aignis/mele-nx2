#define _GNU_SOURCE
#include "platform.h"
#ifdef __SWITCH__
uint64_t p_ticks(void){uint64_t v;__asm__ volatile("mrs %0, cntpct_el0":"=r"(v));return v;}
uint64_t p_frequency(void){uint64_t v;__asm__ volatile("mrs %0, cntfrq_el0":"=r"(v));return v;}
void p_sleep(uint64_t ns){svcSleepThread(ns);}
void p_yield(void){svcSleepThread(YieldType_WithCoreMigration);}
int p_init(uint64_t *mask,int cores[2]){
 cores[0]=cores[1]=-1;
 Result rc=svcGetInfo(mask,InfoType_CoreMask,CUR_PROCESS_HANDLE,0);if(R_FAILED(rc))return (int)rc;
 int n=0;for(int i=0;i<32 && n<2;i++)if(*mask&(1ull<<i))cores[n++]=i;
 if(n!=2)return -1;
 /* Keep the controller OFF the scheduling-test core. */
 rc=svcSetThreadCoreMask(CUR_THREAD_HANDLE,cores[1],1u<<cores[1]);if(R_FAILED(rc))return (int)rc;
 return (int)svcSetThreadPriority(CUR_THREAD_HANDLE,0x2c);
}
int p_spawn(PThread *t,void (*fn)(void*),void *arg,int core,int priority){
 Result rc=threadCreate(&t->thread,fn,arg,NULL,0x10000,priority,core);if(R_FAILED(rc))return (int)rc;
 rc=svcSetThreadCoreMask(t->thread.handle,core,1u<<core);
 if(R_FAILED(rc)){threadClose(&t->thread);return (int)rc;}return 0;
}
int p_start(PThread *t){return (int)threadStart(&t->thread);}
int p_join(PThread *t){return (int)threadWaitForExit(&t->thread);}
int p_close(PThread *t){return (int)threadClose(&t->thread);}
int p_self(int *core,int *priority,uint64_t *mask){
 s32 preferred;u64 m=0;s32 pr=0;Result rc=svcGetThreadCoreMask(&preferred,&m,CUR_THREAD_HANDLE);if(R_FAILED(rc))return (int)rc;
 rc=svcGetThreadPriority(&pr,CUR_THREAD_HANDLE);if(R_FAILED(rc))return (int)rc;
 *core=(int)svcGetCurrentProcessorNumber();*priority=pr;*mask=m;return 0;
}
#else
#include <time.h>
#include <sched.h>
static _Thread_local int my_core,my_priority;
uint64_t p_ticks(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
uint64_t p_frequency(void){return 1000000000;}
void p_sleep(uint64_t ns){struct timespec t={ns/1000000000,ns%1000000000};nanosleep(&t,0);}
void p_yield(void){sched_yield();}
int p_init(uint64_t *mask,int cores[2]){*mask=3;cores[0]=0;cores[1]=1;my_core=1;my_priority=0x2c;return 0;}
int p_spawn(PThread *t,void (*fn)(void*),void *arg,int core,int priority){t->fn=fn;t->arg=arg;t->core=core;t->priority=priority;return 0;}
static void *entry(void *v){PThread *t=v;my_core=t->core;my_priority=t->priority;t->fn(t->arg);return 0;}
int p_start(PThread *t){
#ifdef MC_INJECT_START
 static int starts;if(++starts==2)return 11;
#endif
 return pthread_create(&t->thread,0,entry,t);}
int p_join(PThread *t){return pthread_join(t->thread,0);}
int p_close(PThread *t){(void)t;return 0;}
int p_self(int *core,int *priority,uint64_t *mask){*core=my_core;*priority=my_priority;*mask=1ull<<my_core;
#ifdef MC_INJECT_AFFINITY
 *priority+=1;
#endif
 return 0;}
#endif
