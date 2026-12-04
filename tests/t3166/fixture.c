#include "lift_autobench.h"
#include <assert.h>
#include <stdio.h>
static LiftBench init(void){LiftBench s;LiftBenchPlan p={.enabled=1,.count=3,.timeout_ms=5000,.settle_ms=1000,.press={{100,500,1},{1200,200,1},{2500,200,1}}};lift_bench_begin(&s,&p,0);return s;}
static int step(LiftBench*s,unsigned t,int hint,int full){uint64_t buttons=99;int mark=lift_bench_step_signals(s,t,hint,full,0,&buttons);if(s->game_seen)assert(buttons==0);return mark;}
int main(void){
 LiftBench s=init();uint64_t buttons=99;
#ifndef LIFT_BENCH_TEST_ENABLE
 assert(!step(&s,100,1,1));assert(s.state==LIFT_BENCH_OFF);puts("DEFAULT_DISABLED_PASS");return 0;
#endif
 assert(!lift_bench_step_signals(&s,100,0,0,0,&buttons)&&buttons==1);
 assert(!step(&s,200,1,0)); /* First indication during Cross releases it. */
 for(unsigned t=201;t<5000;t++)assert(!step(&s,t,0,0));
 assert(!step(&s,5000,0,0));assert(s.state==LIFT_BENCH_TIMEOUT&&!s.marked);puts("PARTIAL_LOSS_TIMEOUT_PASS");
 s=init();assert(!step(&s,200,1,1));assert(!step(&s,700,0,0));
 assert(!step(&s,1200,1,1));assert(!step(&s,2199,1,1));assert(step(&s,2200,1,1));assert(s.mark_ms==2200);assert(!step(&s,2500,1,1));puts("CONTINUOUS_COMPLETE_NEUTRAL_PASS");
 s=init();for(unsigned t=0;t<=5000;t+=100)assert(!step(&s,t,0,0));assert(s.state==LIFT_BENCH_TIMEOUT&&!s.marked);puts("NO_DETECTION_TIMEOUT_PASS");
 s=init();buttons=99;assert(!lift_bench_step(&s,200,1,0,&buttons)&&buttons==0);for(unsigned t=201;t<=5000;t++)assert(!step(&s,t,1,0));assert(!s.marked);puts("LEGACY_INCOMPLETE_NO_MARK_PASS");
 return 0;
}
