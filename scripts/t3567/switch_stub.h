#include <stdint.h>
#include <stddef.h>
typedef uint32_t Result;typedef uint32_t Handle;typedef uint32_t u32;typedef uint64_t u64;
typedef struct {uint64_t addr,size;uint32_t perm;} MemoryInfo;
#define Perm_R 1
#define CUR_THREAD_HANDLE 0xffff8000
#define R_FAILED(x) ((x)!=0)
#define R_SUCCEEDED(x) ((x)==0)
Result svcQueryMemory(MemoryInfo*,u32*,uintptr_t);
Result svcGetThreadId(u64*,Handle);
Result svcOutputDebugString(const char*,uint64_t);
