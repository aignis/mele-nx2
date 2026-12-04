/* Synthetic graph: no captured guest memory or physical-layout claim. */
#define main inherited_cases
#include "point_base.c"
#undef main
static unsigned class_mutation;
static int checked_read(void *arg,uint64_t at,void *out,size_t n){
 int ok=rd(arg,at,out,n);
 if(class_mutation&&at==PAWN+0x24c){
  /* Change class metadata after the point has used it, before final validation. */
  u64(0x5a00+0x58,0);class_mutation=0;
 }
 return ok;
}
static void dense(void){
 fixture();cls(0x6600,"SFXActorWithALongButValidSyntheticClassNameForBudgetPressure");
 /* A unique controller already discovered early, as in the physical log;
  * remaining actors must still be enumerated to establish uniqueness. */
 obj(0x17000,0x6600,"Background");
 u32(LEVEL+0x70,400);u32(LEVEL+0x74,400);
 for(unsigned i=1;i<400;i++){
  uint64_t actor=0x40000+128ull*i;
  u64(actor+0x58,0x6600);u64(0x30000+8ull*i,actor);
 }
}
int main(void){
 inherited_cases();
 dense();LiftCalPoint p=point();
#ifdef LEGACY
 assert(!p.found&&p.identity.reads==16384&&p.controller==PC&&!p.pawn);
 printf("LEGACY exhaustion reads=%u bytes=%u controller=%llu pawn=%llu\n",p.identity.reads,p.identity.bytes,(unsigned long long)p.controller,(unsigned long long)p.pawn);
#else
 assert(p.found==63&&p.pawn==PAWN&&p.identity.reads<16384);
 printf("FIXED full point reads=%u bytes=%u reflected_xyz=%u rotation=%u\n",p.identity.reads,p.identity.bytes,p.location_offset,p.rotation_offset);
 dense();class_mutation=1;p=lift_cal_point(checked_read,0,&layout);
 assert(!p.found&&!strcmp(p.errors[0],"changed_during_snapshot"));
 puts("PASS snapshot-local class cache revalidation rejects late metadata mutation");
 fixture();u32(PAWN+0x244,0x7f800000);assert(!(point().found&CAL_TRANSFORM));
 fixture();u32(PAWN+0x248,0xff800000);assert(!(point().found&CAL_TRANSFORM));
 fixture();u64(0x20600+0x58,0x6000);assert(!(point().found&CAL_TRANSFORM));
 fixture();u32(0x20600+0x78,2);assert(!(point().found&CAL_TRANSFORM));
 fixture();u32(0x20600+0x8c,0x3ff);assert(!(point().found&CAL_TRANSFORM));
 fixture();memset(mem+PAWN+0x240,0,24);assert(point().found==63);
 puts("PASS reflected transform: rejects Inf, wrong rotation kind/dimension/bounds; accepts finite origin without guessing world bounds");
 /* More types than the fixed cache can store must still fail closed at the
  * unchanged global budget, rather than reuse another class or skip actors. */
 fixture();u32(LEVEL+0x70,161);u32(LEVEL+0x74,161);
 for(unsigned i=1;i<161;i++){
  uint64_t type=0x40000+256ull*i,actor=0x60000+128ull*i;
  cls(type,"SFXUniqueLongSyntheticTypeNameThatForcesTheGlobalReadBudgetToRemainAnEnforcedLimit");
  u64(actor+0x58,type);u64(0x30000+8ull*i,actor);
 }
 p=point();assert(!p.found&&p.identity.reads==LIFT_CAL_READS&&!strcmp(p.errors[0],"read_budget_exhausted"));
 puts("PASS uncached metadata pressure still stops at 16384 and invalidates the point");
#endif
 return 0;
}
