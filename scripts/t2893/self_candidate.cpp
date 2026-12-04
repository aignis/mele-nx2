#include "contract.h"
// Harness self-check only: instruction reference used as candidate, no block speedup claim.
void reference_step(GuestContext*);
extern "C" uint64_t candidate_budget(GuestContext*c,uint64_t q){
 if(!q||c->rip==0x300000||c->rip==0x1234cafe)return 0;
 t2893_dispatch();reference_step(c);return 1;
}
