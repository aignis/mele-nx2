/* Test double for lifecycle argument/result verification only. */
#include <stdint.h>
#include <stddef.h>
typedef uint32_t Result;
typedef uint64_t u64;
typedef void (*ThreadFunc)(void*);
typedef struct { uint32_t handle; } Thread;
Result svcGetThreadId(u64*,uint32_t);
