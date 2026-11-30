#include "lift_safe_adapters.h"
#include "profiler.h"
#include <assert.h>
#include <stdio.h>
static void sample(uint64_t fn,uint64_t depth,unsigned coverage){pf_sample(1);const PfSample*r;size_t n=pf_records(&r);assert(n);assert(r[n-1].function==fn && r[n-1].depth==depth && r[n-1].coverage==coverage);}
int main(void){int identity;assert(pf_configure(1)==0);pf_activate(&identity,1);pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x1000,0x10000);
 LiftSafeFrame f={0};f.owner=0x1000;f.site=0x1008;f.host_sp=0xfff0;f.target=0x1010;f.operation=LIFT_SAFE_JUMP_LIVE;
 lift_safe_profiler_event(0,&f,LIFT_SAFE_LOCAL);sample(0x1000,1,PF_VALID);
 f.operation=LIFT_SAFE_CALL;f.target=0x2000;lift_safe_profiler_event(0,&f,LIFT_SAFE_ENTRY);pf_event(PF_ENTER,0x2000,0xfff0-sizeof(LiftSafeFrame));sample(0x2000,2,PF_VALID);pf_event(PF_RETURN,0x2000,0xfff0-sizeof(LiftSafeFrame));sample(0x1000,1,PF_VALID);
 f.target=0x1020;lift_safe_profiler_event(0,&f,LIFT_SAFE_CALL_VENEER);sample(0x1000,2,PF_VALID);pf_event(PF_RETURN,0x1000,0xfff0-sizeof(LiftSafeFrame));sample(0x1000,1,PF_VALID);
 for(unsigned i=0;i<4;i++)pf_event(PF_ENTER,0x1000,0xfff0-(i+1)*(sizeof(LiftSafeFrame)+16));sample(0x1000,5,PF_VALID);for(unsigned i=4;i;i--)pf_event(PF_RETURN,0x1000,0xfff0-i*(sizeof(LiftSafeFrame)+16));sample(0x1000,1,PF_VALID);
 f.target=0x2000;f.operation=LIFT_SAFE_JUMP_LIVE;lift_safe_profiler_event(0,&f,LIFT_SAFE_ENTRY);sample(0,1,PF_PENDING);pf_event(PF_ENTER,0x2000,0x10000);sample(0x2000,1,PF_VALID);pf_event(PF_RETURN,0x2000,0x10000);sample(0,0,PF_UNROOTED);
 pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x1000,0x10000);lift_safe_profiler_event(0,&f,0);sample(0,1,PF_EXIT);PfFailure errors[4];assert(pf_failures(errors,4)==0);puts("PASS real T1205/T1214 profiler: continuation, entry, typed CALL veneer, recursion, tail and failure have distinct correct transitions");return 0;}
