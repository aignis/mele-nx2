#include <stdint.h>
#include "guest_context.h"
void *recomp_lookup_guest(uint64_t x){
 // Deliberately corrupt host flags: bridge must restore saved PF/AF/DF.
 LiftGuestContext *c=lift_guest_context_current();c->pf=9;c->af=9;c->df=9;
 return x==0x2000?(void *)1:0;
}
