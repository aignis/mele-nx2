#include "switch.h"
#include <pthread.h>
#include <stdlib.h>
#include <assert.h>
#include <time.h>
#include <errno.h>
#include <unistd.h>
#include <stdatomic.h>
#include <sched.h>
#define N 160
static pthread_mutex_t gate=PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t init_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed=PTHREAD_COND_INITIALIZER;
static struct State{pthread_t pt;void(*fn)(void*);void*arg;int used,start,done,cancel,core;u64 mask,tid,final_cpu;clockid_t clock;Thread thread;} table[N];
static _Thread_local struct State* self;
int shim_fail_create,shim_fail_start,shim_fail_wait,shim_fail_query;static u64 tid_epoch;
extern int __real_pthread_create(pthread_t*,const pthread_attr_t*,void*(*)(void*),void*);
static pthread_mutex_t* mtx(Mutex*m){pthread_mutex_lock(&init_lock);if(!*m){pthread_mutex_t*p=malloc(sizeof*p);pthread_mutex_init(p,0);*m=(uintptr_t)p;}pthread_mutex_unlock(&init_lock);return (void*)*m;}
static pthread_cond_t* cv(CondVar*c){pthread_mutex_lock(&init_lock);if(!*c){pthread_cond_t*p=malloc(sizeof*p);pthread_condattr_t a;pthread_condattr_init(&a);pthread_condattr_setclock(&a,CLOCK_MONOTONIC);pthread_cond_init(p,&a);pthread_condattr_destroy(&a);*c=(uintptr_t)p;}pthread_mutex_unlock(&init_lock);return (void*)*c;}
void mutexInit(Mutex*m){*m=0;}void mutexLock(Mutex*m){pthread_mutex_lock(mtx(m));}void mutexUnlock(Mutex*m){pthread_mutex_unlock(mtx(m));}bool mutexTryLock(Mutex*m){return !pthread_mutex_trylock(mtx(m));}
void condvarInit(CondVar*c){*c=0;}void condvarWakeAll(CondVar*c){pthread_cond_broadcast(cv(c));}void condvarWakeOne(CondVar*c){pthread_cond_signal(cv(c));}
Result condvarWaitTimeout(CondVar*c,Mutex*m,u64 ns){int rc;if(ns==UINT64_MAX)rc=pthread_cond_wait(cv(c),mtx(m));else{struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);u64 end=(u64)t.tv_sec*1000000000+t.tv_nsec+ns;t.tv_sec=end/1000000000;t.tv_nsec=end%1000000000;rc=pthread_cond_timedwait(cv(c),mtx(m),&t);}return rc==ETIMEDOUT?0xea01:rc;}
u64 armGetSystemTick(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (u64)t.tv_sec*1000000000+t.tv_nsec;}u64 armGetSystemTickFreq(void){return 1000000000;}u64 armTicksToNs(u64 t){return t;}
static u64 cpu(void){struct timespec t;clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return (u64)t.tv_sec*1000000000+t.tv_nsec;}
static void finish(void*p){struct State*s=p;u64 ticks=cpu();pthread_mutex_lock(&gate);s->final_cpu=ticks;s->done=1;pthread_cond_broadcast(&changed);pthread_mutex_unlock(&gate);}
static void* entry(void*p){self=p;pthread_mutex_lock(&gate);pthread_getcpuclockid(pthread_self(),&self->clock);while(!self->start&&!self->cancel)pthread_cond_wait(&changed,&gate);int cancel=self->cancel;pthread_mutex_unlock(&gate);pthread_cleanup_push(finish,self);if(!cancel)self->fn(self->arg);pthread_cleanup_pop(1);return 0;}
static pthread_key_t cleanup_key;static pthread_once_t cleanup_once=PTHREAD_ONCE_INIT;static void make_key(void){pthread_key_create(&cleanup_key,finish);}
Thread* threadGetSelf(void){if(!self){pthread_mutex_lock(&gate);for(int i=1;i<N;i++)if(!table[i].used){self=&table[i];*self=(struct State){.used=1,.start=1,.pt=pthread_self(),.tid=++tid_epoch,.mask=3,.thread={i}};pthread_getcpuclockid(self->pt,&self->clock);break;}pthread_mutex_unlock(&gate);assert(self);pthread_once(&cleanup_once,make_key);pthread_setspecific(cleanup_key,self);}return &self->thread;}
Result threadCreate(Thread*t,void(*fn)(void*),void*arg,void*stack,size_t size,int priority,int core){(void)stack;(void)size;(void)priority;if(shim_fail_create){shim_fail_create=0;return 71;}pthread_mutex_lock(&gate);int i;for(i=1;i<N;i++)if(!table[i].used)break;assert(i<N);struct State*s=&table[i];*s=(struct State){.used=1,.fn=fn,.arg=arg,.core=core,.mask=1ull<<core,.tid=++tid_epoch,.thread={i}};*t=s->thread;int rc=__real_pthread_create(&s->pt,0,entry,s);if(rc)s->used=0;else pthread_getcpuclockid(s->pt,&s->clock);pthread_mutex_unlock(&gate);return rc;}
Result threadStart(Thread*t){pthread_mutex_lock(&gate);if(shim_fail_start){shim_fail_start=0;pthread_mutex_unlock(&gate);return 72;}table[t->handle].start=1;pthread_cond_broadcast(&changed);pthread_mutex_unlock(&gate);return 0;}
Result threadWaitForExit(Thread*t){pthread_mutex_lock(&gate);if(shim_fail_wait){shim_fail_wait=0;pthread_mutex_unlock(&gate);return 73;}while(!table[t->handle].done)pthread_cond_wait(&changed,&gate);pthread_mutex_unlock(&gate);return 0;}
Result threadClose(Thread*t){pthread_mutex_lock(&gate);struct State*s=&table[t->handle];if(!s->start){s->cancel=1;pthread_cond_broadcast(&changed);}pthread_t p=s->pt;pthread_mutex_unlock(&gate);int rc=pthread_join(p,0);pthread_mutex_lock(&gate);if(!rc)s->used=0;pthread_mutex_unlock(&gate);return rc;}
void threadExit(void){pthread_exit(0);}
static struct State* lookup(Handle h){if(h==CUR_THREAD_HANDLE){threadGetSelf();return self;}return h<N&&table[h].used?&table[h]:0;}
Result svcGetInfo(u64*out,int kind,Handle h,u64 sub){(void)sub;if(kind==InfoType_CoreMask){*out=3;return 0;}pthread_mutex_lock(&gate);struct State*s=lookup(h);if(!s||shim_fail_query){pthread_mutex_unlock(&gate);return 74;}struct timespec t;int rc=0;if(s->done)*out=s->final_cpu;else{rc=clock_gettime(s->clock,&t);*out=(u64)t.tv_sec*1000000000+t.tv_nsec;}pthread_mutex_unlock(&gate);return rc;}
Result svcGetThreadId(u64*out,Handle h){pthread_mutex_lock(&gate);struct State*s=lookup(h);if(s)*out=s->tid;pthread_mutex_unlock(&gate);return s?0:74;}
Result svcSetThreadCoreMask(Handle h,int c,u64 m){pthread_mutex_lock(&gate);struct State*s=lookup(h);if(s){s->core=c;s->mask=m;}pthread_mutex_unlock(&gate);return s?0:74;}
Result svcGetThreadCoreMask(s32*c,u64*m,Handle h){pthread_mutex_lock(&gate);struct State*s=lookup(h);if(s){*c=s->core;*m=s->mask;}pthread_mutex_unlock(&gate);return s?0:74;}
int svcGetCurrentProcessorNumber(void){threadGetSelf();return self->core;}Result svcSetThreadPriority(Handle h,int p){(void)h;(void)p;return 0;}void svcSleepThread(s64 ns){if(ns<0)sched_yield();else{struct timespec t={ns/1000000000,ns%1000000000};nanosleep(&t,0);}}

void shim_wait_done(uint32_t h){Thread t={h};assert(!threadWaitForExit(&t));}

