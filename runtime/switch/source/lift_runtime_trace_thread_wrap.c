/* SPDX-License-Identifier: MIT. Diagnostic-only libnx lifecycle interception. */
#include "lift_runtime_trace.h"
#if LIFT_RUNTIME_TRACE && defined(__SWITCH__)
#include <switch.h>
Result __real_threadCreate(Thread*,ThreadFunc,void*,void*,size_t,int,int);
Result __real_threadClose(Thread*);
Result __wrap_threadCreate(Thread *t,ThreadFunc entry,void *arg,void *stack,size_t bytes,int priority,int core){
 Result rc=__real_threadCreate(t,entry,arg,stack,bytes,priority,core);
 if(!rc){u64 tid=0;Result query=svcGetThreadId(&tid,t->handle);
  if(!query)lift_rt_native_created(t->handle,tid,(uintptr_t)entry);
  else lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,0,0,t->handle,query);
 }
 return rc;
}
Result __wrap_threadClose(Thread *t){
 uint64_t handle=t->handle;lift_rt_native_before_close(handle);
 Result rc=__real_threadClose(t);lift_rt_native_after_close(handle,(int)rc);return rc;
}
#endif
