
#pragma once
#include <stdint.h>
#include <pthread.h>
typedef uint64_t u64;typedef int32_t s32;typedef uint32_t Result,Handle;
typedef pthread_mutex_t Mutex;
static inline void mutexLock(Mutex* m){pthread_mutex_lock(m);}static inline void mutexUnlock(Mutex* m){pthread_mutex_unlock(m);}
#define CUR_PROCESS_HANDLE 0xffff8001u
#define CUR_THREAD_HANDLE 0xffff8000u
#define InfoType_CoreMask 0
#define R_SUCCEEDED(x) ((x)==0)
#define R_FAILED(x) ((x)!=0)
Result svcGetInfo(u64*,int,Handle,u64);
Result svcGetThreadCoreMask(s32*,u64*,Handle);
Result svcGetThreadPriority(s32*,Handle);
Result svcSetThreadPriority(Handle,s32);
Result svcSetThreadCoreMask(Handle,s32,u64);
s32 svcGetCurrentProcessorNumber(void);
