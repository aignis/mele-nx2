/* Driver snapshot diagnostics; sampler owns snapshots, writer owns output. */
#pragma once
#include <ouncevk/profile.h>
#include "capture.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
extern void lift_overlay_log(const char *, ...);
typedef struct {struct ouncevk_profile value; uint64_t before_ns,after_ns; int ok;} PdSnapshot;
typedef struct {PdSnapshot start,end; unsigned started,closed;} PdCapture;
static void pd_read(PdSnapshot*s,uint64_t(*clock_ns)(void)) {
 s->before_ns=clock_ns(); s->ok=ouncevk_profile_read(&s->value,false); s->after_ns=clock_ns();
}
static void pd_start(PdCapture*c,uint64_t(*clock_ns)(void)) {
 if(c->started)return;
 c->started=1; pd_read(&c->start,clock_ns);
}
static void pd_close(PdCapture*c,uint64_t(*clock_ns)(void)) {
 if(!c->started||c->closed)return;
 c->closed=1; pd_read(&c->end,clock_ns);
}
#define PD_U(x) ((unsigned long long)(x))
static void pd_dump(PdCapture*c,uint64_t actual_start,uint64_t end,unsigned state) {
 if(!c->started)return;
 lift_overlay_log("PF_DRIVER window actual_start_ns=%llu end_ns=%llu state=%u start_read_before_ns=%llu start_read_after_ns=%llu end_read_before_ns=%llu end_read_after_ns=%llu start_ok=%d end_ok=%d closed=%u scope=process_global reset=0 timer_totals_overlap=1",
 PD_U(actual_start),PD_U(end),state,PD_U(c->start.before_ns),PD_U(c->start.after_ns),PD_U(c->end.before_ns),PD_U(c->end.after_ns),c->start.ok,c->end.ok,c->closed);
 if(!actual_start||end<actual_start||!c->closed||!c->start.ok||!c->end.ok){lift_overlay_log("PF_DRIVER invalid reason=read_failed_or_incomplete no_deltas=1");return;}
 struct ouncevk_profile*a=&c->start.value,*b=&c->end.value;
 int valid=b->execs>=a->execs&&b->exec_bytes>=a->exec_bytes&&b->flushes>=a->flushes&&b->signals>=a->signals&&b->syncs>=a->syncs;
 for(unsigned t=0;t<OUNCEVK_PROFILE_TIMER_COUNT;t++) {
  valid=valid&&b->timers[t].count>=a->timers[t].count&&b->timers[t].total_us>=a->timers[t].total_us;
  for(unsigned j=0;j<OUNCEVK_PROFILE_BUCKETS;j++)valid=valid&&b->timers[t].buckets[j]>=a->timers[t].buckets[j];
 }
 if(!valid){lift_overlay_log("PF_DRIVER invalid reason=counter_regression no_deltas=1");return;}
 lift_overlay_log("PF_DRIVER totals execs_delta=%llu exec_bytes_delta=%llu flushes_delta=%llu signals_delta=%llu syncs_delta=%llu counts_unit=events bytes_unit=bytes peak_inflight_start_cumulative=%u peak_inflight_end_cumulative=%u peak_scope=process_lifetime",
 PD_U(b->execs-a->execs),PD_U(b->exec_bytes-a->exec_bytes),PD_U(b->flushes-a->flushes),PD_U(b->signals-a->signals),PD_U(b->syncs-a->syncs),a->peak_inflight_submissions,b->peak_inflight_submissions);
 static const char*names[]={"flush","join","acquire","present"};
 for(unsigned t=0;t<OUNCEVK_PROFILE_TIMER_COUNT;t++) {
  struct ouncevk_profile_timer_stats*x=&a->timers[t],*y=&b->timers[t];
  lift_overlay_log("PF_DRIVER timer=%s count_delta=%llu total_us_delta=%llu max_us_start_cumulative=%llu max_us_end_cumulative=%llu max_scope=since_last_driver_reset independent_total_do_not_sum=1",names[t],PD_U(y->count-x->count),PD_U(y->total_us-x->total_us),PD_U(x->max_us),PD_U(y->max_us));
  for(unsigned j=0;j<OUNCEVK_PROFILE_BUCKETS;j++)lift_overlay_log("PF_DRIVER histogram timer=%s bucket=%u count_delta=%u lower_us=%llu upper_us_exclusive=%llu open_upper=%u",names[t],j,y->buckets[j]-x->buckets[j],PD_U(j?1ull<<j:0),PD_U(1ull<<(j+1)),j==OUNCEVK_PROFILE_BUCKETS-1);
 }
}

/* Same clock as capture; snapshot bounds expose read cost and closure slippage. */
static void pd_tick(PdCapture*d,PfCapture*c,uint64_t(*clock_ns)(void)) {
 uint64_t tick_ns=clock_ns();
 if(!c->finished && c->meta.state!=PC_OFF && !c->meta.actual_start_ns &&
    c->meta.owner && c->meta.start_ns && tick_ns>=c->next &&
    tick_ns<c->meta.start_ns+c->meta.duration_ns) {
  pd_start(d,clock_ns);tick_ns=clock_ns();
 }
 pc_tick(c,tick_ns);
 if(c->finished)pd_close(d,clock_ns);
}
