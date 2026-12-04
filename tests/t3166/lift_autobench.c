/* SPDX-License-Identifier: MIT */
#include "lift_autobench.h"
#include <stdio.h>
#include <string.h>
/* Deliberately excludes sticks, Plus/Minus and triggers: no diagnostic/overlay
 * or exit chords can be scheduled by a load plan. A/B/X/Y and D-pad only. */
#define ALLOWED 0xf00full
int lift_bench_parse(LiftBenchPlan *out,const char *text) {
 LiftBenchPlan p={0};p.timeout_ms=180000;p.settle_ms=5000;
 unsigned enable_seen=0;const char *s=text;
 while(*s) {
  const char *end=strchr(s,'\n');size_t len=end?(size_t)(end-s):strlen(s);char line[160];
  if(len>=sizeof line)return 0;memcpy(line,s,len);line[len]=0;
  unsigned en;unsigned long long a,b,c;int n=0;
  if(!len || line[0]=='#'){}
  else if(sscanf(line,"enabled=%u%n",&en,&n)==1 && !line[n]){if(enable_seen++ || en>1)return 0;p.enabled=en;}
  else if(sscanf(line,"timeout_ms=%llu%n",&a,&n)==1 && !line[n]){if(a<1000 || a>600000)return 0;p.timeout_ms=a;}
  else if(sscanf(line,"settle_ms=%llu%n",&a,&n)==1 && !line[n]){if(a<1000 || a>60000)return 0;p.settle_ms=a;}
  else if(sscanf(line,"press=%llu,%llu,%llx%n",&a,&b,&c,&n)==3 && !line[n]) {
   if(p.count==LIFT_BENCH_MAX_STEPS || b<32 || b>10000 || a>600000 || a+b>600000 || !c || (c&~ALLOWED))return 0;
   if(p.count && a<p.press[p.count-1].at_ms+p.press[p.count-1].duration_ms)return 0;
   p.press[p.count++]=(LiftBenchPress){a,b,c};
  } else return 0;
  if(!end)break;s=end+1;
 }
 if(p.enabled && (!p.count || p.press[p.count-1].at_ms+p.press[p.count-1].duration_ms+p.settle_ms>=p.timeout_ms))return 0;
 *out=p;return 1;
}
void lift_bench_begin(LiftBench *s,const LiftBenchPlan *p,uint64_t now) {
 memset(s,0,sizeof *s);s->plan=*p;s->start_ms=s->last_ms=now;
#ifdef LIFT_BENCH_TEST_ENABLE
 s->state=p->enabled?LIFT_BENCH_LOADING:LIFT_BENCH_OFF;
#else
 s->state=LIFT_BENCH_OFF; /* Physical signals not validated: automatic activation disabled. */
#endif
}
int lift_bench_step_signals(LiftBench *s,uint64_t now,int gameplay_hint,int complete,int abort,uint64_t *buttons) {
 *buttons=0;
 if(s->state==LIFT_BENCH_OFF)return 0;
 if(s->state>=LIFT_BENCH_DONE)return 0;
 if(now<s->last_ms || abort){s->state=LIFT_BENCH_ABORT;return 0;}uint64_t previous=s->last_ms;s->last_ms=now;
 if(s->state==LIFT_BENCH_MEASURING) {
  if(now-s->mark_ms>=100000)s->state=LIFT_BENCH_DONE;
  return 0;
 }
 uint64_t elapsed=now-s->start_ms;
 /* First hint latches permanently: release current pulse and cancel future ones.
  * Loss of the hint can never resume the menu plan. */
 if(gameplay_hint || complete)s->game_seen=1;
 if(elapsed>=s->plan.timeout_ms){s->state=LIFT_BENCH_TIMEOUT;return 0;}
 if(!s->game_seen){
  for(unsigned i=0;i<s->plan.count;i++) {
   const LiftBenchPress *p=&s->plan.press[i];
   if(previous-s->start_ms<p->at_ms && elapsed>=p->at_ms+p->duration_ms){s->state=LIFT_BENCH_ABORT;return 0;}
   if(elapsed>=p->at_ms && elapsed-p->at_ms<p->duration_ms)*buttons=p->buttons;
  }
  s->ready_tracking=0;return 0;
 }
 if(!complete){s->ready_tracking=0;return 0;}
 if(!s->ready_tracking){s->ready_tracking=1;s->ready_since_ms=now;}
 if(now-s->ready_since_ms>=s->plan.settle_ms){s->state=LIFT_BENCH_MEASURING;s->marked=1;s->mark_ms=now;return 1;}
 return 0;
}

int lift_bench_step(LiftBench *s,uint64_t now,int ready,int abort,uint64_t *buttons){
 /* Legacy single signal cannot establish complete detection. */
 return lift_bench_step_signals(s,now,ready,0,abort,buttons);
}
