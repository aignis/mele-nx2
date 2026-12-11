#include "lift_hle_route.h"
/* Included after the existing T1987 production-dispatch fixture support. */
extern int reference_math_dispatch_frame(const char*,const uint64_t*,uint64_t*,uint64_t,LiftHleResult*);
static unsigned pairs;
static void math_pair(const char *name,void *shim,uint64_t site) {
 uint64_t a[38]={0};a[22]=UINT64_C(0x3fe0000000000000);a[24]=UINT64_C(0x4008000000000000);
 a[5]=0x1000;a[4]=0x2000;
 unsigned char before[128],after[128];memcpy(before,guest+0x1000,128);
 LiftHleResult expected={0};uint64_t value=0;
 assert(reference_math_dispatch_frame(name,a,&value,UINT64_C(0x100000000),&expected));expected.value=value;
 memcpy(after,guest+0x1000,128);memcpy(guest+0x1000,before,128);
 LiftHleCall frame={0};memcpy(frame.args,a,sizeof a);
 lock_calls=broadcast_calls=0;host_shim_hit(shim,site,&frame);
 assert(!memcmp(&expected,&frame.result,sizeof expected));assert(!memcmp(after,guest+0x1000,128));
 assert(!memcmp(a,frame.args,sizeof a));assert(!lock_calls && !broadcast_calls);
 pairs++;
}
static unsigned nested_active,nested_calls;
void t2592_nested_trace(void) {
 if(!nested_active)return;
 nested_active=0;
 LiftHleCall inner={0};inner.args[22]=UINT64_C(0x4022000000000000);
 host_shim_hit((void*)0xdef0,UINT64_C(0x10001000),&inner);
 assert(inner.result.fp_set==1 && inner.result.fp_bits==UINT64_C(0x4008000000000000));
 nested_calls++;
}
int main(void) {
 guest=mmap(NULL,UINT64_C(0x100000000),PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 static const struct {const char *name;unsigned operation;} ops[]={
#include "math-operations.inc"
 };
 for(unsigned i=0;i<57;i++) {
   LiftHleRoute rt;hle_resolve_route(ops[i].name,&rt);
   assert(!rt.provider && !rt.lock && !rt.can_block);
#ifdef TEST_CANDIDATE
   assert(rt.operation==ops[i].operation);
#else
   assert(rt.operation==0);
#endif
   /* Identity-based name resolution: a changed shim invalidates the same site. */
   selected_name=ops[i].name;
   for(unsigned j=0;j<3;j++) math_pair(selected_name,(void*)(uintptr_t)(0x10000+16*i),0xdead00);
 }
 /* Two sites with the same cache index; stable name from immutable identity. */
 selected_name="sqrt";
 for(unsigned j=0;j<4;j++) {
   unsigned before=resolve_calls;
   math_pair("sqrt",(void*)0x9990,0x1000);assert(resolve_calls==before+1);
   before=resolve_calls;math_pair("sqrt",(void*)0x9990,0x1000);assert(resolve_calls==before);
   math_pair("sqrt",(void*)0x9990,0x10001000);assert(resolve_calls==before+1);
 }
 selected_name="sqrt";nested_active=1;math_pair("sqrt",(void*)0xabc0,UINT64_C(0x1000));assert(nested_calls==1);
 LiftHleRoute rt;hle_resolve_route("unknown_math_candidate",&rt);assert(!rt.operation && !rt.provider);
 uint64_t a[38]={0};LiftHleResult r={0};assert(hle_dispatch_route("unknown_math_candidate",a,&r,&rt)==0);
 memcpy(guest+0x1000,"hello",6);hle_resolve_route("strlen",&rt);assert(rt.operation==LIFT_OP_strlen);
 a[5]=0x1000;assert(hle_dispatch_route("strlen",a,&r,&rt)==5);
 hle_resolve_route("pthread_mutex_lock",&rt);assert(rt.lock && rt.can_block);
 puts("PASS nested real dispatcher FP result preserved across colliding cache replacement");
 puts("PASS UNKNOWN and nonmath fallback; unchanged lock classification");
 printf("PASS real host_shim_hit/cache/body: %u exact pairs; cold/hot/collision/changed shim; no math locks\n",pairs);
 return 0;
}
