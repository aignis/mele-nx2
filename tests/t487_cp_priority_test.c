#include <assert.h>
#include <stdint.h>
#include <switch.h>
#include "lift_2c0.h"
static int priority=0x2c, sets;
Result svcGetInfo(u64* p,int t,Handle h,u64 a){*p=63;return 0;}
Result svcGetThreadCoreMask(s32* i,u64* m,Handle h){*i=0;*m=63;return 0;}
Result svcGetThreadPriority(s32* p,Handle h){*p=priority;return 0;}
Result svcSetThreadPriority(Handle h,s32 p){priority=p;sets++;return 0;}
Result svcSetThreadCoreMask(Handle h,s32 i,u64 m){return 0;}
s32 svcGetCurrentProcessorNumber(void){return 0;}
int main(void){lift_2c0_bind_role(LIFT_2C0_CP);assert(priority==0x2b && sets==1);priority=0x2c;lift_2c0_bind_role(LIFT_2C0_PENDING_OPS);assert(priority==0x2c && sets==1);return 0;}
