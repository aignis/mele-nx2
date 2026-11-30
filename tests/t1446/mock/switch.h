#ifndef MOCK_SWITCH_H
#define MOCK_SWITCH_H
#include <stdint.h>
#include <stddef.h>
#include <pthread.h>
typedef uint8_t u8;typedef uint32_t u32;typedef uint64_t u64;typedef int64_t s64;typedef uint32_t Result;
#define CUR_THREAD_HANDLE 1
#define CUR_PROCESS_HANDLE 2
#define R_SUCCEEDED(x) ((x)==0)
enum {InfoType_HeapRegionAddress=4,InfoType_HeapRegionSize=5,InfoType_TotalMemorySize=6,InfoType_UsedMemorySize=7};
typedef struct {pthread_t tid;u32 handle;void(*entry)(void*);void*arg;} Thread;
typedef struct {u64 addr,size;} MemoryInfo;
typedef struct {u64 x;} MockReg;
typedef struct {u32 error_desc;MockReg pc,lr,far,sp,fp;u64 esr,pstate;MockReg cpu_gprs[29];} ThreadExceptionDump;
u64 armGetSystemTick(void);u64 armTicksToNs(u64);
Result svcGetInfo(u64*,u32,u32,u64);Result svcGetThreadId(u64*,u32);Result svcOutputDebugString(const char*,u64);Result svcQueryMemory(MemoryInfo*,u32*,u64);
void svcExitProcess(void) __attribute__((noreturn));void svcSleepThread(s64);u32 svcGetCurrentProcessorNumber(void);
Result svcBreak(u32,uintptr_t,uintptr_t);Thread *threadGetSelf(void);
Result threadCreate(Thread*,void(*)(void*),void*,void*,size_t,int,int);Result threadStart(Thread*);Result threadWaitForExit(Thread*);Result threadClose(Thread*);
#endif
