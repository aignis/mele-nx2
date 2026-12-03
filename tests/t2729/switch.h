/* SYNTHETIC libnx doubles for host integrity tests; never a Switch header. */
#ifndef T2729_SWITCH_STUB
#define T2729_SWITCH_STUB
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef uint32_t u32;
typedef struct { uintptr_t addr; uint64_t size; unsigned perm; } MemoryInfo;
enum { Perm_R=1 };
#define R_FAILED(x) ((x)!=0)
static inline int svcQueryMemory(MemoryInfo *m,u32 *p,uintptr_t a){m->addr=a;m->size=4096;m->perm=1;*p=0;return 0;}
typedef struct { unsigned dummy; } Sha256Context;
static inline void sha256ContextCreate(Sha256Context *c){c->dummy=0;}
static inline void sha256ContextUpdate(Sha256Context *c,const void *b,size_t n){(void)c;(void)b;(void)n;}
static inline void sha256ContextGetHash(Sha256Context *c,void *h){(void)c;memset(h,0,32);}
uint64_t armGetSystemTick(void);
static inline uint64_t armTicksToNs(uint64_t t){return t;}
#endif
