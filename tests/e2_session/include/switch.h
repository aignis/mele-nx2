#ifndef SESSION_MOCK_SWITCH_H
#define SESSION_MOCK_SWITCH_H
#include <stdint.h>
#include <stddef.h>
typedef uint32_t Result; typedef uint64_t u64; typedef uint32_t u32;
typedef struct { int unused; } Thread; typedef int Mutex; typedef int CondVar;
int mutexTryLock(Mutex *); void condvarInit(CondVar*); Result condvarWaitTimeout(CondVar*,Mutex*,uint64_t); void condvarWakeOne(CondVar*);void condvarWakeAll(CondVar*);
void mutexInit(Mutex *); void mutexLock(Mutex *); void mutexUnlock(Mutex *); uint32_t appletGetFocusState(void);
#define R_FAILED(x) ((x)!=0)
#define R_SUCCEEDED(x) ((x)==0)
#define CUR_THREAD_HANDLE 0
#define CUR_PROCESS_HANDLE 0
#define InfoType_ThreadTickCount 0
#define InfoType_TotalMemorySize 1
#define InfoType_UsedMemorySize 2
#define TickCountInfo_Total 0
uint64_t randomGet64(void); uint64_t armGetSystemTick(void);uint64_t armTicksToNs(uint64_t);
static inline Result svcGetThreadId(uint64_t *id, int handle) { (void)handle; *id=1; return 0; }
Result svcGetInfo(uint64_t *,int,int,int);void svcSleepThread(int64_t);void svcOutputDebugString(const char *,size_t);
static inline Result fsdevCommitDevice(const char *s) { (void)s; return 0; }
Result fsdevMountSdmc(void);Result nxlinkStdio(void);
Result threadCreate(Thread *,void (*)(void *),void *,void *,size_t,int,int);Result threadStart(Thread *);Result threadWaitForExit(Thread *);void threadClose(Thread *);
#endif
