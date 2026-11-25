#include "lift_2c0.h"
#include "lift_affinity_policy.h"
#include <switch.h>
#include <assert.h>
#include <setjmp.h>
#include <stdio.h>
static uint64_t allowed,mask;
static int preferred_core,observed_override=-1,ideal_bad;
static int calls,fail_set,fail_after,readback_bad,core_bad,fail_info,fail_priority,fail_before,armed,sinks;
static jmp_buf trap;
Result svcGetInfo(u64*out,int type,Handle h,u64 arg){(void)type;(void)h;(void)arg;*out=allowed;return fail_info;}
Result svcGetThreadCoreMask(s32*ideal,u64*out,Handle h){(void)h;calls++;*ideal=ideal_bad?63:preferred_core;*out=(calls>1&&readback_bad)?(mask&(mask-1)):mask;return calls>1?fail_after:fail_before;}
Result svcGetThreadPriority(s32*out,Handle h){(void)h;*out=0x2c;return fail_priority;}
Result svcSetThreadCoreMask(Handle h,s32 core,u64 value){(void)h;assert(core>=0 && (value&(UINT64_C(1)<<core)) && value==allowed);if(fail_set)return fail_set;mask=value;preferred_core=core;return 0;}
s32 svcGetCurrentProcessorNumber(void){return core_bad?63:(observed_override>=0?observed_override:(mask?__builtin_ctzll(mask):-1));}
void __wrap_abort(void){assert(armed);longjmp(trap,1);}
static void sink(const Lift2c0Snapshot*s,void*ctx){(void)ctx;Lift2c0Snapshot copy;lift_2c0_snapshot(&copy);assert(copy.generation==s->generation);sinks++;}
static uint64_t nth(uint64_t v,unsigned n){while(n--&&v)v&=v-1;return v&(0-v);}
static void reset(uint64_t rights){allowed=mask=rights;preferred_core=rights?__builtin_ctzll(rights):-1;observed_override=-1;ideal_bad=0;calls=fail_set=fail_after=readback_bad=core_bad=fail_info=fail_priority=fail_before=0;}
static void trial(int role,int expect_fatal){int before=sinks;armed=1;int jumped=setjmp(trap);if(!jumped)lift_2c0_bind_role((Lift2c0Role)role);assert(!!jumped==expect_fatal);assert(sinks-before==expect_fatal);armed=0;}
int main(void){
 lift_2c0_set_fatal_sink(sink,NULL);const uint64_t rights[]={0x3f,0x7f,0x15f,0x3e,0x1f,3,1,0,UINT64_C(1)<<40};
 for(unsigned k=0;k<sizeof(rights)/sizeof(rights[0]);k++)for(int role=0;role<LIFT_2C0_ROLES;role++){
  reset(rights[k]);uint64_t expected=lift_affinity_six_available(allowed)?nth(allowed,role==LIFT_2C0_GUEST?0:(role==LIFT_2C0_CP||role==LIFT_2C0_PENDING_OPS?4:5)):0;trial(role,!expected);
  Lift2c0Snapshot s;lift_2c0_snapshot(&s);assert(s.roles[role].process==rights[k]);assert(s.roles[role].chosen==expected);
  if(expected)assert(s.roles[role].after==rights[k]&&!s.roles[role].set_rc);
  if(!expected && rights[k]){assert(s.roles[role].set_rc==LIFT_2C0_PROFILE_UNAVAILABLE);assert(lift_2c0_profile_available()==0);}
 }
 for(int role=0;role<LIFT_2C0_ROLES;role++){reset(0x3f);trial(role,0);}
 assert(lift_2c0_profile_available()==1);
 for(int role=0;role<LIFT_2C0_ROLES;role++)for(int error=0;error<8;error++){
  reset(0x3f);switch(error){case 0:fail_info=9;break;case 1:fail_before=9;break;case 2:fail_priority=9;break;case 3:fail_set=9;break;case 4:fail_after=9;break;case 5:readback_bad=1;break;case 6:core_bad=1;break;case 7:ideal_bad=1;break;}trial(role,1);
 }
 for(int role=0;role<LIFT_2C0_ROLES;role++) {
  reset(0x3f);observed_override=3;trial(role,0);
  Lift2c0Snapshot s;lift_2c0_snapshot(&s);
  assert(s.roles[role].core_now==3 && s.roles[role].after==0x3f);
  assert(s.roles[role].ideal!=3); /* observed CPU differs from every preference */
 }
 assert(lift_2c0_profile_available()==1);
 for(uint64_t m=0;m<1024;m++) {
  uint32_t selected=lift_affinity_guest_four(m);
  if(__builtin_popcountll(m)<6)assert(!selected);
  else {assert(__builtin_popcount(selected)==4);assert(!(selected&~m));assert(!(selected&lift_affinity_nth(m,4)));assert(!(selected&lift_affinity_nth(m,5)));}
 }
 assert(lift_affinity_guest_four(0x3f)==0xf);
 puts("T75_PREFERRED_CORE_FULL_MASK_MIGRATION_PASS");
 return 0;
}
