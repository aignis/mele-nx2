#pragma once
#include <pthread.h>
#include <stdint.h>
#include <stddef.h>
typedef unsigned Result;
typedef struct { pthread_t id; void (*entry)(void*); void *arg; } Thread;
#define R_SUCCEEDED(r) ((r)==0)
#define R_FAILED(r) ((r)!=0)
Result threadCreate(Thread*,void(*)(void*),void*,void*,size_t,int,int);
Result threadStart(Thread*);
void svcSleepThread(int64_t);
_Noreturn void svcExitProcess(void);
void svcOutputDebugString(const char*,size_t);
Result smInitialize(void);
void smExit(void);
Result fsdevMountSdmc(void);
void fsdevUnmountDevice(const char*);
uint64_t armGetSystemTick(void);
void *consoleInit(void*);
void consoleExit(void*);
void consoleUpdate(void*);
