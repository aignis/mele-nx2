#include "switch.h"
#include <time.h>
#include <unistd.h>
#include <assert.h>
#include <stdlib.h>
int creates,starts,closes;
u64 armGetSystemTick(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (u64)t.tv_sec*1000000000ull+t.tv_nsec;}
u64 armTicksToNs(u64 t){return t;}
Result svcGetInfo(u64 *p,u32 type,u32 h,u64 sub){(void)h;(void)sub;*p=UINT64_MAX;return UINT32_MAX;}
Result svcGetThreadId(u64*p,u32 h){(void)h;*p=(uintptr_t)pthread_self();return 0;}
Result svcOutputDebugString(const char*p,u64 n){(void)p;(void)n;return 0;}
Result svcQueryMemory(MemoryInfo*p,u32*i,u64 a){(void)a;p->addr=0x1000;p->size=0x100000;*i=0;return 0;}
void svcExitProcess(void){_exit(86);}void svcSleepThread(s64 ns){struct timespec t={ns/1000000000ll,ns%1000000000ll};nanosleep(&t,NULL);}
u32 svcGetCurrentProcessorNumber(void){return 1;}

Thread *threadGetSelf(void){static _Thread_local Thread t;t.handle=17;return &t;}
Result threadCreate(Thread*t,void(*fn)(void*),void*a,void*s,size_t z,int p,int c){assert(!s && z==0x10000 && p==0x2e && c==-2);creates++;if(getenv("FAIL_CREATE"))return 0x559;t->entry=fn;t->arg=a;return 0;}
static void *entry(void*p){Thread*t=p;t->entry(t->arg);return NULL;}
Result threadStart(Thread*t){starts++;if(getenv("FAIL_START"))return 0xe401;return pthread_create(&t->tid,NULL,entry,t);}
Result threadWaitForExit(Thread*t){return pthread_join(t->tid,NULL);}Result threadClose(Thread*t){(void)t;closes++;return 0;}

int me1_current_slot(void){return -2147483647;}
uint64_t me1_terminal_generation(void){return UINT64_MAX;}
