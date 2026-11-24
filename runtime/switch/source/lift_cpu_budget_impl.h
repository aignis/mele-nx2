/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once
#include "lift_cpu_budget.h"
#ifdef LIFT_CPU_BUDGET
#include <string.h>
#include <stdio.h>
#include <inttypes.h>
#if defined(__SWITCH__)
#include <switch.h>
#else
#include <time.h>
#endif
_Static_assert(LIFT_CPU_BUDGET_WINDOW>0 && LIFT_CPU_BUDGET_WINDOW<=LIFT_CPU_BUDGET_PERIOD,"budget sampling bounds");
_Static_assert(__atomic_always_lock_free(8,0),"budget publication requires lock-free u64");
#ifndef LIFT_CPU_BUDGET_NOW
static uint64_t budget_now_ns(void) {
#ifdef __SWITCH__
 uint64_t t=armGetSystemTick(),f=armGetSystemTickFreq();
 return f?(t/f)*1000000000ull+(t%f)*1000000000ull/f:0;
#else
 struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;
 return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec;
#endif
}
#define LIFT_CPU_BUDGET_NOW() budget_now_ns()
#endif
typedef struct {LiftCpuBudgetSnapshot v;uint64_t last,start,hle_start;unsigned depth,remaining,scheduled,hint,cadence;} BudgetOwner;
typedef struct {uint64_t seq;LiftCpuBudgetSnapshot v;} BudgetPublished;
static BudgetOwner budget_owner[LIFT_CPU_BUDGET_SLOTS];
static BudgetPublished budget_pub[LIFT_CPU_BUDGET_SLOTS];
static int budget_index(int s){return s>=-1&&s<48?s+1:-1;}
static uint64_t budget_clock(BudgetOwner *o){o->v.clock_reads++;return LIFT_CPU_BUDGET_NOW();}
static uint64_t budget_delta(BudgetOwner *o,uint64_t a,uint64_t b){if(b<a){o->v.clock_errors++;return 0;}return b-a;}
static void budget_publish(int i){
 BudgetOwner *o=&budget_owner[i];o->v.phase=!o->v.active?0:!o->scheduled?3:o->depth?2:1;
 BudgetPublished *p=&budget_pub[i];uint64_t seq=__atomic_load_n(&p->seq,__ATOMIC_SEQ_CST);
 __atomic_store_n(&p->seq,seq+1,__ATOMIC_SEQ_CST);
#define BUDGET_STORE(n) __atomic_store_n(&p->v.n,budget_owner[i].v.n,__ATOMIC_SEQ_CST);
 LIFT_CPU_BUDGET_FIELDS(BUDGET_STORE)
#undef BUDGET_STORE
 __atomic_store_n(&p->seq,seq+2,__ATOMIC_SEQ_CST);
}
static void budget_charge(BudgetOwner *o,uint64_t t){
 uint64_t d=budget_delta(o,o->last,t);
 if(!o->scheduled)o->v.suspended_ns+=d;else if(o->depth)o->v.hle_ns+=d;else o->v.guest_ns+=d;
 o->last=t;o->v.at_ns=t;
}
void lift_cpu_budget_reset(int s){int i=budget_index(s);if(i<0)return;BudgetOwner *o=&budget_owner[i];
 if(o->v.active){uint64_t t=budget_clock(o);budget_charge(o,t);o->v.sample_wall_ns+=budget_delta(o,o->start,t);o->v.partial_windows++;if(o->depth){uint64_t d=budget_delta(o,o->hle_start,t);o->v.hle_inclusive_ns+=d;if(o->hint)o->v.wait_hint_inclusive_ns+=d;}}
 o->v.lifetime++;o->v.active=0;o->depth=0;o->remaining=0;o->hint=0;o->cadence=0;budget_publish(i);
}
void lift_cpu_budget_enter(int s,LiftCpuBudgetFrame *f){
 int i=budget_index(s);*f=(LiftCpuBudgetFrame){.slot=s};if(i<0)return;BudgetOwner *o=&budget_owner[i];f->lifetime=o->v.lifetime;o->v.calls++;
 if(o->depth++){return;}o->v.outer_calls++;o->cadence++;
 if(!o->v.active && (o->cadence-1)%LIFT_CPU_BUDGET_PERIOD==0){uint64_t t=budget_clock(o);o->v.active=1;o->remaining=LIFT_CPU_BUDGET_WINDOW;o->scheduled=1;o->start=o->last=t;o->v.at_ns=t;}
 else if(o->v.active){uint64_t t=budget_clock(o);/* entry came from guest */o->depth=0;budget_charge(o,t);o->depth=1;}
 if(o->v.active){o->hle_start=o->last;o->hint=0;o->v.sampled_calls++;budget_publish(i);}
}
void lift_cpu_budget_wait_hint(int s){int i=budget_index(s);if(i>=0&&budget_owner[i].v.active&&budget_owner[i].depth)budget_owner[i].hint=1;}
void lift_cpu_budget_leave(const LiftCpuBudgetFrame *f){int i=budget_index(f->slot);if(i<0)return;BudgetOwner *o=&budget_owner[i];if(o->v.lifetime!=f->lifetime||!o->depth)return;
 if(o->depth>1){o->depth--;return;}
 if(o->v.active){uint64_t t=budget_clock(o);budget_charge(o,t);uint64_t inclusive=budget_delta(o,o->hle_start,t);o->v.hle_inclusive_ns+=inclusive;if(o->hint)o->v.wait_hint_inclusive_ns+=inclusive;
  if(!--o->remaining){o->v.sample_wall_ns+=budget_delta(o,o->start,t);o->v.windows++;o->v.active=0;}o->depth=0;budget_publish(i);
 }o->depth=0;
}
void lift_cpu_budget_switch(int from,int to){int a=budget_index(from),b=budget_index(to);if(a<0||b<0||a==b)return;BudgetOwner *x=&budget_owner[a],*y=&budget_owner[b];if(!x->v.active&&!y->v.active)return;
 uint64_t t=LIFT_CPU_BUDGET_NOW();if(x->v.active){x->v.clock_reads++;budget_charge(x,t);x->scheduled=0;budget_publish(a);}if(y->v.active){if(!x->v.active)y->v.clock_reads++;budget_charge(y,t);y->scheduled=1;budget_publish(b);}
}
int lift_cpu_budget_read(int s,LiftCpuBudgetSnapshot *out){memset(out,0,sizeof *out);int i=budget_index(s);if(i<0)return 0;BudgetPublished *p=&budget_pub[i];uint64_t q=__atomic_load_n(&p->seq,__ATOMIC_SEQ_CST);if(!q||(q&1))return 0;LiftCpuBudgetSnapshot v;
#define BUDGET_LOAD(n) v.n=__atomic_load_n(&p->v.n,__ATOMIC_SEQ_CST);
 LIFT_CPU_BUDGET_FIELDS(BUDGET_LOAD)
#undef BUDGET_LOAD
 if(q!=__atomic_load_n(&p->seq,__ATOMIC_SEQ_CST))return 0;
 *out=v;return 1;
}
int lift_cpu_budget_format(int s,const LiftCpuBudgetSnapshot *v,char *out,size_t cap){return snprintf(out,cap,"LIFT_CPU_BUDGET schema=1 slot=%d period=%u window=%u life=%"PRIu64" calls=%"PRIu64" outer=%"PRIu64" sampled=%"PRIu64" windows=%"PRIu64" partial=%"PRIu64" guest_ns=%"PRIu64" hle_ns=%"PRIu64" suspended_ns=%"PRIu64" wall_ns=%"PRIu64" hle_inclusive_ns=%"PRIu64" wait_hint_inclusive_ns=%"PRIu64" clock_reads=%"PRIu64" clock_errors=%"PRIu64" active=%"PRIu64" at_ns=%"PRIu64" phase=%"PRIu64,s,LIFT_CPU_BUDGET_PERIOD,LIFT_CPU_BUDGET_WINDOW,v->lifetime,v->calls,v->outer_calls,v->sampled_calls,v->windows,v->partial_windows,v->guest_ns,v->hle_ns,v->suspended_ns,v->sample_wall_ns,v->hle_inclusive_ns,v->wait_hint_inclusive_ns,v->clock_reads,v->clock_errors,v->active,v->at_ns,v->phase);}
#endif
