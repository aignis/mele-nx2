#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
typedef uint64_t u64;typedef uint32_t u32;typedef int32_t s32;typedef int64_t s64;typedef uint32_t Handle;typedef int Result;typedef uintptr_t Mutex;typedef uintptr_t CondVar;typedef struct {uint32_t handle;} Thread;
#define CUR_THREAD_HANDLE 0xffff8000u
#define CUR_PROCESS_HANDLE 0xffff8001u
#define R_SUCCEEDED(x) ((x)==0)
#define R_FAILED(x) ((x)!=0)
#define InfoType_ThreadTickCount 1
#define InfoType_CoreMask 2
#define TickCountInfo_Total 0
#define YieldType_WithCoreMigration -1
void mutexInit(Mutex*);void mutexLock(Mutex*);void mutexUnlock(Mutex*);bool mutexTryLock(Mutex*);
void condvarInit(CondVar*);void condvarWakeAll(CondVar*);void condvarWakeOne(CondVar*);Result condvarWaitTimeout(CondVar*,Mutex*,u64);
Result threadCreate(Thread*,void(*)(void*),void*,void*,size_t,int,int);Result threadStart(Thread*);Result threadWaitForExit(Thread*);Result threadClose(Thread*);Thread* threadGetSelf(void);void threadExit(void);
u64 armGetSystemTick(void);u64 armGetSystemTickFreq(void);u64 armTicksToNs(u64);
Result svcGetInfo(u64*,int,Handle,u64);Result svcGetThreadId(u64*,Handle);Result svcSetThreadCoreMask(Handle,int,u64);Result svcGetThreadCoreMask(s32*,u64*,Handle);int svcGetCurrentProcessorNumber(void);Result svcSetThreadPriority(Handle,int);void svcSleepThread(s64);

