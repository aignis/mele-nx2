#include "partial-mode.h"
#include <assert.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
extern const LiftSafeRow __lift_safe_rows_v2_begin[],__lift_safe_rows_v2_end[];
extern LiftSafeResult lift_bounded_resolve_frame(LiftSafeFrame*);
extern void hook_call(void),base_call(void),target(void);
static volatile uintptr_t sink;
void *recomp_lookup_guest(uint64_t x){return x==0x2000?(void*)target:0;}
int lift_partial_terminal_sink(void*p,const LiftSafeFrame*f){return 1;}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC_RAW,&t);return t.tv_sec*1e9+t.tv_nsec;}

__attribute__((noinline)) static void loop(int mode,unsigned n,LiftSafeFrame f){ for(unsigned i=0;i<n;i++){
 if(mode==0)sink=(uintptr_t)recomp_lookup_guest(f.target);
 else if(mode==1)base_call();
 else if(mode==2)hook_call();
 else {LiftSafeResult r=lift_bounded_resolve_frame(&f);sink=r.host;if(mode==6)assert(!r.host);else assert(r.host);}
 }
}
int main(int argc,char**argv){assert(lift_partial_start_linked());assert(lift_partial_enter());
 LiftSafeFrame f={.owner=0x1000,.site=0x1008,.target=0x2000,.operation=LIFT_SAFE_CALL};
 unsigned n=argc>2?atoi(argv[2]):1000;int mode=atoi(argv[1]);
 if(mode==4)f.operation=LIFT_SAFE_JUMP_LIVE;
 if(mode==5)f.target=0x1010,f.operation=LIFT_SAFE_JUMP_LIVE;
 if(mode==6)f.target=0xdead,f.operation=LIFT_SAFE_JUMP_LIVE;
 for(int i=0;i<20 && mode!=6;i++){LiftSafeResult r=lift_bounded_resolve_frame(&f);assert(r.host);}
 if(mode==0)for(int j=0;j<1000;j++)sink=(uintptr_t)recomp_lookup_guest(f.target);
 if(mode==1)for(int j=0;j<1000;j++)base_call();
 if(mode==2)for(int j=0;j<1000;j++)hook_call();
 if(mode!=6)loop(mode,1000,f);
 (void)now();
 double a=now();
 loop(mode,n,f);
 double b=now();printf("%.9f\n",(b-a)/n);return 0;}
