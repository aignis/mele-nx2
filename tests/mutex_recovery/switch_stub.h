/* Minimal host stubs for lift_mutex_failure.c (LIFT_MUTEX_DIAG_TEST).
 * Only what the observer references before/after a real svcArbitrateLock. */
#ifndef LIFT_MUTEX_TEST_STUB_H
#define LIFT_MUTEX_TEST_STUB_H
#include <stdint.h>
#include <stddef.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef uint32_t Handle;
typedef uint32_t Result;
#define R_SUCCEEDED(x) ((x)==0)
#define R_FAILED(x) ((x)!=0)
#define CUR_THREAD_HANDLE 0xFFFF8000u
#define Perm_R 1u
typedef struct { uint32_t perm; uintptr_t addr; size_t size; } MemoryInfo;
static inline Result svcQueryMemory(MemoryInfo*m,u32*page,uintptr_t addr){(void)m;(void)page;(void)addr;return 1;}
static inline Result svcGetThreadId(u64*out,Handle h){(void)h;*out=1;return 0;}
static inline void svcOutputDebugString(const char*s,size_t n){(void)s;(void)n;}
#endif
