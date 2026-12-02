
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t split_store_witness(void),split_read_witness(void);
static int legal(uint64_t x){return x==0||x==0x100000001ULL||x==0x200000002ULL;}
int main(void){uint64_t w=split_store_witness(),r=split_read_witness();assert(w==0x100000002ULL&&!legal(w));assert(r==0x200000001ULL&&!legal(r));puts("EXACT_SPLIT_MUTANTS_REJECTED store=RA_KB read=RB_KA; deterministic instruction schedules, not physical stress");}
