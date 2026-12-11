#include "switch.h"
#include <assert.h>
#include <stdatomic.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <time.h>
#include <errno.h>
#include <sched.h>
static pthread_mutex_t map_lock=PTHREAD_MUTEX_INITIALIZER;
static Thread *handles[16];static _Thread_local Thread *self;
static atomic_uint bad,reads;static _Thread_local unsigned fail_close;
unsigned backend_bad_queries(void){return atomic_load(&bad);}
unsigned backend_cpu_reads(void){return atomic_load(&reads);}
void backend_fail_close(void){fail_close=1;}
static void *run(void *arg){Thread *t=arg;self=t;__atomic_store_n(&t->tid,syscall(SYS_gettid),__ATOMIC_RELEASE);while(!__atomic_load_n(&t->start,__ATOMIC_ACQUIRE))sched_yield();t->entry(t->arg);return 0;}
Result threadCreate(Thread *t,ThreadFunc e,void *arg,void *s,size_t n,int p,int c){(void)s;(void)n;(void)p;(void)c;*t=(Thread){.entry=e,.arg=arg};pthread_mutex_lock(&map_lock);unsigned h;for(h=1;h<16 && handles[h];h++);assert(h<16);handles[h]=t;t->handle=h;pthread_mutex_unlock(&map_lock);assert(!pthread_create(&t->native,0,run,t));while(!__atomic_load_n(&t->tid,__ATOMIC_ACQUIRE))sched_yield();return 0;}
Result threadStart(Thread *t){__atomic_store_n(&t->start,1,__ATOMIC_RELEASE);return 0;}
Result threadWaitForExit(Thread *t){__atomic_store_n(&t->stop,1,__ATOMIC_RELEASE);assert(!pthread_join(t->native,0));__atomic_store_n(&t->joined,1,__ATOMIC_RELEASE);return 0;}
Result threadClose(Thread *t){if(fail_close){fail_close=0;return EBUSY;}assert(t->joined);pthread_mutex_lock(&map_lock);assert(handles[t->handle]==t);handles[t->handle]=0;pthread_mutex_unlock(&map_lock);return 0;}
Thread *threadGetSelf(void){return self;}
Result svcGetThreadId(u64 *out,Handle h){if(h==CUR_THREAD_HANDLE){*out=syscall(SYS_gettid);return 0;}pthread_mutex_lock(&map_lock);Thread *t=h<16?handles[h]:0;if(t)*out=t->tid;else atomic_fetch_add(&bad,1);pthread_mutex_unlock(&map_lock);return t?0:EBADF;}
Result svcGetInfo(u64 *out,int info,Handle h,int sub){assert(info==InfoType_ThreadTickCount&&sub==TickCountInfo_Total);pthread_mutex_lock(&map_lock);Thread *t=h<16?handles[h]:0;Result rc=EBADF;if(t){/* Linux per-TID kernel CPU clock; safe after pthread_join (returns EINVAL/ESRCH). */
 clockid_t clock=(clockid_t)((~(uint32_t)t->tid<<3)|6u);struct timespec ts;
 if(!clock_gettime(clock,&ts)){*out=(uint64_t)ts.tv_sec*1000000000ull+ts.tv_nsec;rc=0;atomic_fetch_add(&reads,1);}else rc=ESRCH;}
 else atomic_fetch_add(&bad,1);pthread_mutex_unlock(&map_lock);return rc;}
uint64_t armGetSystemTickFreq(void){return 1000000000ull;}
