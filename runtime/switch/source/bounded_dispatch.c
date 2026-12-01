#include "lift_safe_dispatch.h"
#include "partial-mode.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
extern void *recomp_lookup_guest(uint64_t);
extern void _recomp_indirect_call(void);
typedef struct { uint64_t owner,site; int64_t host_rel; uint64_t tag; } BoundedTail;
typedef struct { uint64_t tag; int64_t host_rel; } BoundedNative;
extern const BoundedTail __lift_bounded_tail_v2_begin[],__lift_bounded_tail_v2_end[];
extern const BoundedNative __lift_bounded_native_v2_begin[],__lift_bounded_native_v2_end[];
int lift_bounded_metadata_v2_validate(void){
 static _Atomic unsigned checked;
 unsigned old=atomic_load_explicit(&checked,memory_order_acquire);if(old)return old==2;
 uintptr_t tb=(uintptr_t)__lift_bounded_tail_v2_begin,te=(uintptr_t)__lift_bounded_tail_v2_end;
 uintptr_t nb=(uintptr_t)__lift_bounded_native_v2_begin,ne=(uintptr_t)__lift_bounded_native_v2_end;
 int valid=te>=tb && ne>=nb && (te-tb)%sizeof(BoundedTail)==0 && (ne-nb)%sizeof(BoundedNative)==0;
 for(const BoundedTail *p=__lift_bounded_tail_v2_begin;valid && p<__lift_bounded_tail_v2_end;p++){
  valid=p->tag==0x32544c494154ull && lift_safe_relative_host(&p->host_rel);
  if(p!=__lift_bounded_tail_v2_begin){const BoundedTail *q=p-1;
   if(q->owner>p->owner || (q->owner==p->owner && q->site>=p->site))valid=0;
  }
 }
 for(const BoundedNative *p=__lift_bounded_native_v2_begin;valid && p<__lift_bounded_native_v2_end;p++)
  valid=p->tag==0x32564954414eull && lift_safe_relative_host(&p->host_rel);
 atomic_store_explicit(&checked,valid?2:1,memory_order_release);return valid;
}
/* Only existing dispatch-table entries and exact immutable native import/shim
 * identities take the unchanged baseline bridge. No host-address threshold. */
LiftSafeResult lift_bounded_resolve_frame(LiftSafeFrame *f){
 if(!lift_bounded_metadata_v2_validate())return (LiftSafeResult){0,0};
 if(!lift_partial_stopped()){
  int normal=recomp_lookup_guest(f->target)!=0;
  for(const BoundedNative *p=__lift_bounded_native_v2_begin;p<__lift_bounded_native_v2_end;p++){
   uintptr_t host=lift_safe_relative_host(&p->host_rel);
   if(p->tag!=0x32564954414eull || !host)return (LiftSafeResult){0,0};
   if(host==f->target)normal=1;
  }
  if(normal){
   if(f->operation==LIFT_SAFE_CALL)return (LiftSafeResult){(uintptr_t)_recomp_indirect_call,LIFT_SAFE_ENTRY};
   const BoundedTail *found=0;
   for(const BoundedTail *p=__lift_bounded_tail_v2_begin;p<__lift_bounded_tail_v2_end;p++)
    if(p->tag!=0x32544c494154ull || !lift_safe_relative_host(&p->host_rel))return (LiftSafeResult){0,0};
    else if(p->owner==f->owner && p->site==f->site){if(found)return (LiftSafeResult){0,0};found=p;}
   if(found)return (LiftSafeResult){lift_safe_relative_host(&found->host_rel),LIFT_SAFE_LOCAL};
  }
 }
 return lift_safe_resolve_frame(f);
}
#endif
