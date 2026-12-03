/* SPDX-License-Identifier: MIT */
#include "lift_autobench.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdarg.h>
static uint64_t tick;static unsigned marks;
unsigned lift_overlay_is_open(void){return 0;}
void lift_overlay_log(const char *fmt,...){char line[512];va_list ap;va_start(ap,fmt);vsnprintf(line,sizeof line,fmt,ap);va_end(ap);puts(line);if(strstr(line,"OVERLAY MARK"))marks++;}
#ifndef NO_READY
int lift_autobench_load_ready(void){return tick>=500;}
#endif
int lift_diag_enabled(void){return 0;}
int envHasNextLoad(void){return 0;}
const char *lift_session_build(void){return "fixture-build";}
const char *lift_session_run(void){return "fixture-run";}
int lift_session_path(char *p,size_t n,const char *name){return snprintf(p,n,"%s",name)>0;}
void lift_session_log_line(const char *line){if(strstr(line,"OVERLAY MARK"))marks++;}
int main(int argc,char **argv){
 assert(argc==2);
 if(!strcmp(argv[1],"core")) {
  LiftBenchPlan p;assert(lift_bench_parse(&p,"enabled=0\n"));LiftBench b;lift_bench_begin(&b,&p,0);uint64_t pad=123;assert(!lift_bench_step(&b,100,1,0,&pad)&&pad==123);
  assert(!lift_bench_parse(&p,"enabled=1\npress=0,100,30\n")); /* stick diagnostic chord */
  assert(!lift_bench_parse(&p,"enabled=1\npress=0,100,400\n")); /* overlay chord part */
  assert(!lift_bench_parse(&p,"enabled=1\npress=0,100,1\npress=50,100,2\n"));
  assert(!lift_bench_parse(&p,"enabled=1\n"));assert(!lift_bench_parse(&p,"enabled=1\npress=1,1,1\n"));
  assert(lift_bench_parse(&p,"enabled=1\ntimeout_ms=3000\nsettle_ms=1000\npress=100,100,1\n"));
  lift_bench_begin(&b,&p,0);pad=0;lift_bench_step(&b,250,0,0,&pad);assert(b.state==LIFT_BENCH_ABORT); /* missed entire pulse */
  lift_bench_begin(&b,&p,100);lift_bench_step(&b,99,0,0,&pad);assert(b.state==LIFT_BENCH_ABORT);
  puts("CORE_PASS");return 0;
 }
 int disabled=!strcmp(argv[1],"disabled"),abort=!strcmp(argv[1],"abort");
 lift_autobench_init(0);
 for(tick=0;tick<=110000;tick++) {
  uint64_t pad=disabled?123:(abort&&tick==300?1:0);
  int stop=lift_autobench_poll(tick*1000000,&pad);
  if(disabled){assert(pad==123 && !stop && !lift_autobench_active());break;}
  if(tick>=100 && tick<200)assert(pad==1);
  if(stop){
#ifdef NO_READY
   assert(tick==3000 && marks==0);
#else
   if(abort)assert(tick==300 && marks==0);
   else assert(tick==101500 && marks==1);
#endif
   puts("ADAPTER_PASS");return 0;
  }
 }
 assert(disabled);puts("DISABLED_PASS");return 0;
}
