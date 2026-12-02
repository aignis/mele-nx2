/* Real Linux pthread/CPU-clock backend for exercising the candidate Switch path.
 * Does not implement any debug enumeration or fabricate CPU ticks. */
#ifndef T2290_SWITCH_H
#define T2290_SWITCH_H
#include <stdint.h>
#include <stddef.h>
#include <pthread.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t Result;typedef uint32_t Handle;typedef uint64_t u64;
typedef void (*ThreadFunc)(void*);
typedef pthread_mutex_t Mutex;
typedef struct {Handle handle;pthread_t native;ThreadFunc entry;void *arg;uint64_t tid;int start,stop,joined;} Thread;
#define CUR_THREAD_HANDLE 0xffff8000u
#define InfoType_ThreadTickCount 25
#define TickCountInfo_Total 0
static inline void mutexLock(Mutex *m){pthread_mutex_lock(m);}
static inline void mutexUnlock(Mutex *m){pthread_mutex_unlock(m);}
Result threadCreate(Thread*,ThreadFunc,void*,void*,size_t,int,int);
Result threadClose(Thread*);
Result threadStart(Thread*);
Result threadWaitForExit(Thread*);
Thread *threadGetSelf(void);
Result svcGetThreadId(u64*,Handle);
Result svcGetInfo(u64*,int,Handle,int);
uint64_t armGetSystemTickFreq(void);
unsigned backend_bad_queries(void);
unsigned backend_cpu_reads(void);
void backend_fail_close(void);
#ifdef __cplusplus
}
#endif
#endif
