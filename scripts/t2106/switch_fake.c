#include <switch.h>
#include <time.h>
extern unsigned t2106_thread_create_calls;
Result threadCreate(Thread*t,void(*fn)(void*),void*a,void*b,unsigned s,int p,int c){(void)t;(void)fn;(void)a;(void)b;(void)s;(void)p;(void)c;++t2106_thread_create_calls;return 1;}
Result threadStart(Thread*t){(void)t;return 1;}
void threadWaitForExit(Thread*t){(void)t;}
void threadClose(Thread*t){(void)t;}
void svcSleepThread(int64_t n){(void)n;}
uint64_t armGetSystemTick(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
