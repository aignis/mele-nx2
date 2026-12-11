/* Error-only SVC observer. Link with --wrap=svcArbitrateLock.
 * Does not replace mutexLock, retry arbitration, change the lock or swallow errors.
 * Frame-pointer trace is bounded and may be incomplete for frameless callers. */
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#ifdef LIFT_MUTEX_DIAG_TEST
#include "switch_stub.h"
#else
#include <switch.h>
#endif
extern Result __real_svcArbitrateLock(Handle,u32*,Handle);
extern void lift_terminal_values(const char*,uint64_t,uint64_t,uint64_t,uint64_t);
static unsigned reporting; /* First failure only: also prevents sink recursion. */
/* Retained even if the terminal sink fails/reenters. Read from a crash dump. */
volatile struct {
 uint64_t sequence,mutex,caller,tid,fp[12],lr[12];
 uint32_t result,owner,requester,state,state_valid,frames,stop;
} lift_mutex_failure;
static int readable(uintptr_t p,size_t n){
 MemoryInfo m;u32 page;
 if(!p || p+n<p || R_FAILED(svcQueryMemory(&m,&page,p)))return 0;
 return (m.perm&Perm_R) && p>=m.addr && p-m.addr<=m.size && n<=m.size-(p-m.addr);
}
__attribute__((noinline)) Result __wrap_svcArbitrateLock(Handle owner,u32 *mutex,Handle requester){
 Result rc=__real_svcArbitrateLock(owner,mutex,requester);
 if(R_SUCCEEDED(rc) || __atomic_exchange_n(&reporting,1,__ATOMIC_ACQ_REL))return rc;
 int saved=errno;
 /* No mutex/heap/stdio needed to retain the original failure. */
 lift_mutex_failure.sequence++;
 lift_mutex_failure.result=rc;lift_mutex_failure.owner=owner;
 lift_mutex_failure.requester=requester;lift_mutex_failure.mutex=(uintptr_t)mutex;
 lift_mutex_failure.caller=(uintptr_t)__builtin_extract_return_addr(__builtin_return_address(0));
 u64 tid=0;svcGetThreadId(&tid,CUR_THREAD_HANDLE);lift_mutex_failure.tid=tid;
 lift_mutex_failure.state_valid=readable((uintptr_t)mutex,sizeof(*mutex));
 lift_mutex_failure.state=lift_mutex_failure.state_valid?__atomic_load_n(mutex,__ATOMIC_RELAXED):0;
 uintptr_t *fp=__builtin_frame_address(0);unsigned n=0,stop=0;
 while(n<12){
  uintptr_t a=(uintptr_t)fp;
  if((a&15) || !readable(a,2*sizeof(*fp))){stop=1;break;}
  uintptr_t next=fp[0],lr=fp[1];lift_mutex_failure.fp[n]=a;lift_mutex_failure.lr[n++]=lr;
  if(next<=a || next-a>1024*1024){stop=2;break;}fp=(uintptr_t*)next;
 }
 lift_mutex_failure.frames=n;lift_mutex_failure.stop=stop;
 svcOutputDebugString("ME1 mutex arbitration failed; retained lift_mutex_failure",56);
 lift_terminal_values("mutex_failure",rc,(uintptr_t)mutex,owner,requester);
 lift_terminal_values("mutex_state",lift_mutex_failure.state,lift_mutex_failure.state_valid,tid,lift_mutex_failure.caller);
 for(unsigned i=0;i<n;i++)lift_terminal_values("mutex_frame",i,lift_mutex_failure.fp[i],lift_mutex_failure.lr[i],0);
 lift_terminal_values("mutex_trace_end",n,stop,12,0);
 errno=saved;return rc; /* mutexLock still performs its original svcBreak. */
}
