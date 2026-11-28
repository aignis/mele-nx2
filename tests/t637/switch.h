#pragma once
#include <stdint.h>
#include <stddef.h>
typedef uint64_t u64;typedef uint32_t u32;typedef uint8_t u8;typedef u32 Result;
#define CUR_THREAD_HANDLE 0xffff8000u
#define R_SUCCEEDED(x) ((x)==0)
typedef union {u64 x;} Reg;
typedef struct {Reg cpu_gprs[29],fp,lr,sp,pc,far;u64 esr,pstate;u32 error_desc;} ThreadExceptionDump;
typedef struct {u64 addr,size;} MemoryInfo;
typedef struct {u32 handle;} Thread;
Result svcQueryMemory(MemoryInfo*,u32*,u64);Result svcGetThreadId(u64*,u32);
int svcGetCurrentProcessorNumber(void);Thread *threadGetSelf(void);
void svcOutputDebugString(const char*,size_t);void svcSleepThread(int64_t);
void svcExitProcess(void) __attribute__((noreturn));
