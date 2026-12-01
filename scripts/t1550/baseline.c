#include <stdint.h>
#include "guest_context.h"
typedef struct { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; } Import;
typedef struct { const char *name; void *fn; } Shim;
const Import import_slots[]={{0,0,(void (*)(void))0x3000,"fixture"}};
const unsigned import_slots_len=1;
const Shim shim_table[]={{0,0}};const unsigned shim_table_len=0;
void *recomp_lookup_guest(uint64_t x){
 // Deliberately corrupt host flags: bridge must restore saved PF/AF/DF.
 LiftGuestContext *c=lift_guest_context_current();c->pf=9;c->af=9;c->df=9;
 return x==0x2000?(void *)1:0;
}
