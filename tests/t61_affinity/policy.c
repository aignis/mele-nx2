#include "lift_2c0.h"
#include <switch.h>
#include <assert.h>
#include <setjmp.h>
#include <stdio.h>
static uint64_t allowed,mask;
static int calls,fail_set,fail_after,readback_bad,core_bad,fail_info,fail_priority,fail_before,armed,sinks;
static jmp_buf trap;
Result svcGetInfo(u64*out,int type,Handle h,u64 arg){(void)type;(void)h;(void)arg;*out=allowed;return fail_info;}
Result svcGetThreadCoreMask(s32*ideal,u64*out,Handle h){(void)h;calls++;*ideal=mask?__builtin_ctzll(mask):-1;*out=(calls>1&&readback_bad)?allowed:mask;return calls>1?fail_after:fail_before;}
Result svcGetThreadPriority(s32*out,Handle h){(void)h;*out=0x2c;return fail_priority;}
Result svcSetThreadCoreMask(Handle h,s32 core,u64 value){(void)h;assert(core>=0&&value==(UINT64_C(1)<<core));if(fail_set)return fail_set;mask=value;return 0;}
s32 svcGetCurrentProcessorNumber(void){return core_bad?63:(mask?__builtin_ctzll(mask):-1);}
void __wrap_abort(void){assert(armed);longjmp(trap,1);}
static void sink(const Lift2c0Snapshot*s,void*ctx){(void)ctx;Lift2c0Snapshot copy;lift_2c0_snapshot(&copy);assert(copy.generation==s->generation);sinks++;}
static uint64_t nth(uint64_t v,unsigned n){while(n--&&v)v&=v-1;return v&(0-v);}
static void reset(uint64_t rights){allowed=mask=rights;calls=fail_set=fail_after=readback_bad=core_bad=fail_info=fail_priority=fail_before=0;}
static void trial(int role,int expect_fatal){int before=sinks;armed=1;int jumped=setjmp(trap);if(!jumped)lift_2c0_bind_role((Lift2c0Role)role);assert(!!jumped==expect_fatal);assert(sinks-before==expect_fatal);armed=0;}
int main(void){
 lift_2c0_set_fatal_sink(sink,NULL);const uint64_t rights[]={0x3f,0x15,0xb,3,1,0};
 for(unsigned k=0;k<sizeof(rights)/sizeof(rights[0]);k++)for(int role=0;role<4;role++){
  reset(rights[k]);uint64_t expected=nth(allowed,role?LIFT_T61_SERVICE_CORE_ORDINAL:0);trial(role,!expected);
  Lift2c0Snapshot s;lift_2c0_snapshot(&s);assert(s.roles[role].process==rights[k]);assert(s.roles[role].chosen==expected);
  if(expected)assert(s.roles[role].after==expected&&!s.roles[role].set_rc);
  if(!expected && role && rights[k]){assert(s.roles[role].set_rc==LIFT_2C0_PROFILE_UNAVAILABLE);assert(lift_2c0_profile_available()==0);}
 }
 for(int role=0;role<4;role++){reset(0x3f);trial(role,0);}
 assert(lift_2c0_profile_available()==1);
 for(int role=0;role<4;role++)for(int error=0;error<7;error++){
  reset(0x3f);switch(error){case 0:fail_info=9;break;case 1:fail_before=9;break;case 2:fail_priority=9;break;case 3:fail_set=9;break;case 4:fail_after=9;break;case 5:readback_bad=1;break;case 6:core_bad=1;break;}trial(role,1);
 }
 printf("T61_SVC_MODEL_PASS ordinal=%d sparse/insufficient/failure/readback/core/fatal-outside-mutex; not hardware rights\n",LIFT_T61_SERVICE_CORE_ORDINAL);
 return 0;
}
