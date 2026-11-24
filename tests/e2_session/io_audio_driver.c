#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stddef.h>
#include <pthread.h>
#include <time.h>
#include "switch.h"
#include "lift_audio_diag.h"
static pthread_t thread; static void (*entry)(void *); static void *entry_arg;
unsigned lift_hle_calls, lift_thread_switches; const char *lift_last_shim;
void mutexLock(Mutex *m) {(void)m;}
void mutexUnlock(Mutex *m) {(void)m;}
int me1_current_slot(void) {return 0;}
uint64_t randomGet64(void) {static uint64_t n;return ++n;}
uint64_t armGetSystemTick(void) {struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
uint64_t armTicksToNs(uint64_t x) {return x;}
Result fsdevMountSdmc(void) {return 0;}
void svcSleepThread(int64_t ns) {struct timespec t={ns/1000000000,ns%1000000000};nanosleep(&t,0);}
void svcOutputDebugString(const char *s,size_t n) {(void)s;(void)n;}
static void *start(void *p) {(void)p;entry(entry_arg);return NULL;}
Result threadCreate(Thread *t,void (*fn)(void *),void *arg,void *stack,size_t size,int prio,int core) {(void)t;(void)stack;(void)size;(void)prio;(void)core;entry=fn;entry_arg=arg;return 0;}
Result threadStart(Thread *t) {(void)t;return pthread_create(&thread,NULL,start,NULL);}
Result threadWaitForExit(Thread *t) {(void)t;return pthread_join(thread,NULL);}
void threadClose(Thread *t) {(void)t;}
extern void lift_log_open_sd(const char *);extern int lift_diag_enabled(void);extern int lift_sampler_start(void);
int main(void) {if(lift_diag_enabled())return 1;lift_log_open_sd("sdmc:/test-session.log");lift_audio_diag_open(0,3,48000,256,1);lift_audio_diag_add(0,AD_OUTPUT,7);if(lift_sampler_start())return 2;svcSleepThread(200000000);return 0;}
