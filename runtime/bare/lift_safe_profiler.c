// SPDX-License-Identifier: GPL-2.0-or-later
#include "lift_safe_dispatch.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
/* T1205/T1214 ABI, kept as a separate optional adapter. No profiler-core changes. */
extern void pf_event(unsigned kind,uint64_t fn,uintptr_t host_sp);
void lift_safe_profiler_event(void *unused,const LiftSafeFrame *f,unsigned kind){
 (void)unused;
 if(!kind){pf_event(3,f->owner,f->host_sp);return;}
 if(kind==LIFT_SAFE_LOCAL)return; /* existing owner frame remains active */
 if(f->operation==LIFT_SAFE_JUMP_LIVE){
  /* The caller's saved LR frame is removed only after this hook. */
  pf_event(9,f->target,f->host_sp+16);return;
 }
 if(kind==LIFT_SAFE_CALL_VENEER){
  /* A typed veneer creates a native frame but is not a normal guest function.
   * Its interior RET already carries the owning function's PF_RETURN. */
  pf_event(1,f->owner,f->host_sp-sizeof(LiftSafeFrame));
 }
 /* Ordinary CALL entry executes its own existing PF_ENTER. */
}

#endif /* LIFT_SAFE_DISPATCH */
