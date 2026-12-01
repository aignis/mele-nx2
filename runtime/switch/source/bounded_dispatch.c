#include "lift_safe_dispatch.h"
#include "partial-mode.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
extern void *recomp_lookup_guest(uint64_t);
extern void _recomp_indirect_call(void);
typedef struct { uint64_t owner,site; uintptr_t host; } BoundedTail;
extern const BoundedTail __lift_bounded_tail_begin[],__lift_bounded_tail_end[];
typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } BoundedImport;
typedef struct { const char *name; void *fn; } BoundedShim;
extern const BoundedImport import_slots[];
extern const unsigned import_slots_len;
extern const BoundedShim shim_table[];
extern const unsigned shim_table_len;
/* Only existing dispatch-table entries and exact immutable native import/shim
 * identities take the unchanged baseline bridge. No host-address threshold. */
LiftSafeResult lift_bounded_resolve_frame(LiftSafeFrame *f){
 if(!lift_partial_stopped()){
  int normal=recomp_lookup_guest(f->target)!=0;
  for(unsigned i=0;!normal && i<import_slots_len;i++)
   normal=import_slots[i].fn && (uintptr_t)import_slots[i].fn==f->target;
  for(unsigned i=0;!normal && i<shim_table_len;i++)
   normal=shim_table[i].fn && (uintptr_t)shim_table[i].fn==f->target;
  if(normal){
   if(f->operation==LIFT_SAFE_CALL)return (LiftSafeResult){(uintptr_t)_recomp_indirect_call,LIFT_SAFE_ENTRY};
   const BoundedTail *found=0;
   for(const BoundedTail *p=__lift_bounded_tail_begin;p<__lift_bounded_tail_end;p++)
    if(p->owner==f->owner && p->site==f->site){if(found)return (LiftSafeResult){0,0};found=p;}
   if(found)return (LiftSafeResult){found->host,LIFT_SAFE_LOCAL};
  }
 }
 return lift_safe_resolve_frame(f);
}
#endif
