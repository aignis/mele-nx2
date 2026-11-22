// Existing incident-test platform declarations, reused for DIAG-OFF RAM tests.
#pragma once
#include <stdint.h>
#include <stddef.h>
typedef int Result;
typedef int Mutex;
typedef int Thread;
#define R_SUCCEEDED(rc) ((rc) == 0)
#define R_FAILED(rc) (!R_SUCCEEDED(rc))
void svcSleepThread(int64_t ns);
void svcOutputDebugString(const char *buf, size_t bytes);
void mutexLock(Mutex *mutex);
void mutexInit(Mutex *mutex);
void mutexUnlock(Mutex *mutex);
uint64_t armGetSystemTick(void);
uint64_t armTicksToNs(uint64_t tick);
enum { InfoType_ThreadTickCount = 25, InfoType_TotalMemorySize = 6, InfoType_UsedMemorySize = 7 };
#define CUR_THREAD_HANDLE 0xffff8000u
#define CUR_PROCESS_HANDLE 0xffff8001u
#define TickCountInfo_Total UINT64_MAX
Result svcGetInfo(uint64_t *, uint32_t, uint32_t, uint64_t);
Result fsdevMountSdmc(void);
Result nxlinkStdio(void);
Result threadCreate(Thread *, void (*fn)(void *), void *, void *, size_t, int, int);
Result threadStart(Thread *);
void threadWaitForExit(Thread *);
void threadClose(Thread *);

unsigned appletGetFocusState(void);
