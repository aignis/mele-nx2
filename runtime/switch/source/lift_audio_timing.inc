/* SPDX-License-Identifier: GPL-2.0-or-later
 * Producers use fixed TLS, atomics and one try-gate: no I/O/formatting/allocation.
 * Reader emits at most once/5s. History retains at most 8 events, accepted at
 * most 8 per monotonic 5s bucket. Repeated seq IDs must be deduplicated. */
#include "lift_audio_timing.h"
#define AT_EVENT_CAP 8u
#define AT_PERIOD_NS 5000000000ull
#define AT_EXCEPTION_NS 21333333ull
typedef struct {
 uint64_t calls,origin0,outside,dispatch,lock,body,native,full,mutex;
 uint64_t outside_max,dispatch_max,lock_max,body_max,native_max,full_max,mutex_max;
 uint64_t tag,guest,seq;
} AudioTimingTotals;
static AudioTimingTotals at_totals[4][3];
static struct { uint64_t full,mutex,full_ns,mutex_ns,native_ns,native_calls; } at_native[AUDIO_DIAG_PORTS];
static uint64_t at_tags,at_sequence,at_events_total,at_dropped,at_contention;
static _Thread_local uint64_t at_tag;
static _Thread_local struct { uint64_t end,generation; } at_last[49][4];
static _Thread_local LiftAudioTiming *at_current[49];
static LiftAudioTiming at_events[AT_EVENT_CAP];
static unsigned at_busy,at_bucket_count;
static uint64_t at_bucket;
extern int me1_current_slot(void) __attribute__((weak));
static unsigned at_key(void) {int g=me1_current_slot?me1_current_slot():-1;return g>=-1 && g<48?(unsigned)(g+1):0;}
static int at_enter(void) {unsigned e=0;return __atomic_compare_exchange_n(&at_busy,&e,1,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED);}
static void at_leave(void) {__atomic_store_n(&at_busy,0,__ATOMIC_RELEASE);}
unsigned lift_audio_timing_op(const char *n) {
 if(!n)return 0;
 return !strcmp(n,"sceAudio3dBedWrite")?1:!strcmp(n,"sceAudio3dPortAdvance")?2:!strcmp(n,"sceAudio3dPortPush")?3:0;
}
static void at_begin(LiftAudioTiming *t,unsigned p,unsigned op,uint64_t site,unsigned bridged) {
 memset(t,0,sizeof *t);t->port=p;t->op=op;t->site=site;t->bridged=bridged;t->native_slot=-1;
 if(p>=4 || !op || op>3)return;
 t->start=lift_audio_cadence_ns();if(!at_tag)at_tag=ADD(&at_tags,1);t->tag=at_tag;
 unsigned k=at_key();t->guest_slot=(int)k-1;t->generation=LOAD(&at_generation[p]);
 if(at_last[k][p].generation==t->generation && at_last[k][p].end && t->start>=at_last[k][p].end)
  t->outside=t->start-at_last[k][p].end;
 t->seq=ADD(&at_sequence,1);t->previous=at_current[k];at_current[k]=t;
}
void lift_audio_timing_dispatch_begin(LiftAudioTiming *t,unsigned p,unsigned op,uint64_t site) {at_begin(t,p,op,site,1);}
LiftAudioTiming *lift_audio_timing_hle_begin(LiftAudioTiming *f,unsigned p,unsigned op) {
 LiftAudioTiming *t=at_current[at_key()];
 if(!t || !t->bridged || t->port!=p || t->op!=op || t->entry){at_begin(f,p,op,0,0);t=f;}
 if(p<4 && op && op<=3){t->entry=lift_audio_cadence_ns();t->phase=1;}
 return t;
}
void lift_audio_timing_locked(LiftAudioTiming *t) {if(t->port<4 && t->op && t->op<=3){t->locked=lift_audio_cadence_ns();t->phase=2;}}
static void at_event(const LiftAudioTiming *t,uint64_t now) {
 if(!at_enter()){ADD(&at_contention,1);return;}
 uint64_t bucket=now/AT_PERIOD_NS;if(bucket!=at_bucket){at_bucket=bucket;at_bucket_count=0;}
 if(at_bucket_count>=AT_EVENT_CAP){ADD(&at_dropped,1);at_leave();return;}
 ++at_bucket_count;uint64_t n=ADD(&at_events_total,1);
 at_events[(n-1)%AT_EVENT_CAP]=*t;at_events[(n-1)%AT_EVENT_CAP].previous=0;at_leave();
}
static void at_record(LiftAudioTiming *t) {
 if(t->port>=4 || !t->op || t->op>3)return;
 uint64_t now=lift_audio_cadence_ns();unsigned k=(unsigned)(t->guest_slot+1);
 at_last[k][t->port].end=now;at_last[k][t->port].generation=t->generation;at_current[k]=t->previous;
 if(t->phase!=3 || t->entry<t->start || t->locked<t->entry || t->end<t->locked)return;
 uint64_t dispatch=t->entry-t->start,lock=t->locked-t->entry,body=t->end-t->locked;
 AudioTimingTotals *a=&at_totals[t->port][t->op-1];ADD(&a->calls,1);if(!t->bridged)ADD(&a->origin0,1);
 #define AT_ADD(n,v) do {ADD(&a->n,(v));cadence_max(&a->n##_max,(v));} while(0)
 AT_ADD(outside,t->outside);AT_ADD(dispatch,dispatch);AT_ADD(lock,lock);AT_ADD(body,body);
 AT_ADD(native,t->native_ns);AT_ADD(full,t->full_ns);AT_ADD(mutex,t->mutex_ns);
 #undef AT_ADD
 STORE(&a->tag,t->tag);STORE(&a->guest,(uint64_t)(int64_t)t->guest_slot);STORE(&a->seq,t->seq);
 if(t->outside<=AT_EXCEPTION_NS && dispatch<=AT_EXCEPTION_NS && lock<=AT_EXCEPTION_NS && body<=AT_EXCEPTION_NS)return;
 at_event(t,now);
}
void lift_audio_timing_dispatch_end(LiftAudioTiming *t) {at_record(t);}
void lift_audio_timing_hle_end(LiftAudioTiming *t) {
 if(t->port>=4 || !t->op || t->op>3)return;
 t->end=lift_audio_cadence_ns();t->phase=3;if(!t->bridged)at_record(t);
}
void lift_audio_timing_native(unsigned p,uint64_t begin,uint64_t end) {
 if(p>=AUDIO_DIAG_PORTS || end<begin)return;
 ADD(&at_native[p].native_calls,1);ADD(&at_native[p].native_ns,end-begin);
 LiftAudioTiming *t=at_current[at_key()];if(t){t->native_ns+=end-begin;t->native_slot=(int)p;}
}
void lift_audio_timing_wait(unsigned p,int full,uint64_t begin,uint64_t end) {
 if(p>=AUDIO_DIAG_PORTS || end<begin)return;
 ADD(full?&at_native[p].full:&at_native[p].mutex,1);
 ADD(full?&at_native[p].full_ns:&at_native[p].mutex_ns,end-begin);
 LiftAudioTiming *t=at_current[at_key()];
 if(t){if(full)t->full_ns+=end-begin;else t->mutex_ns+=end-begin;t->native_slot=(int)p;}
}
void lift_audio_timing_empty(unsigned index,uint64_t ns) {
 LiftAudioTiming t={0};t.start=t.entry=t.locked=t.end=ns;t.native_slot=-1;t.guest_slot=-1;
 if(!at_tag)at_tag=ADD(&at_tags,1);
 t.tag=at_tag;t.seq=ADD(&at_sequence,1);t.empty_index=index;at_event(&t,ns);
}
static void emit_audio_timing(AudioDiagReader *reader,uint64_t ms,uint64_t batch,AudioDiagSink sink,void *ctx) {
 if(reader->timing_started && (ms<reader->timing_ms || ms-reader->timing_ms<5000))return;
 reader->timing_started=1;reader->timing_ms=ms;
 char line[1536];
 for(unsigned p=0;p<4;p++)for(unsigned op=0;op<3;op++){
  AudioTimingTotals *a=&at_totals[p][op];if(!LOAD(&a->calls))continue;
  #define T(n) LOAD(&a->n)
  snprintf(line,sizeof line,"LIFT_AUDIO_TIMING schema=1 batch=%"PRIu64" ms=%"PRIu64" port=%u op=%u calls=%"PRIu64" origin0=%"PRIu64" outside_ns=%"PRIu64" dispatch_ns=%"PRIu64" lock_ns=%"PRIu64" body_ns=%"PRIu64" native_ns=%"PRIu64" full_ns=%"PRIu64" mutex_ns=%"PRIu64" outside_max_ns=%"PRIu64" dispatch_max_ns=%"PRIu64" lock_max_ns=%"PRIu64" body_max_ns=%"PRIu64" native_max_ns=%"PRIu64" full_max_ns=%"PRIu64" mutex_max_ns=%"PRIu64" tag=%"PRIu64" guest=%"PRId64" seq=%"PRIu64,
   batch,ms,p,op+1,T(calls),T(origin0),T(outside),T(dispatch),T(lock),T(body),T(native),T(full),T(mutex),T(outside_max),T(dispatch_max),T(lock_max),T(body_max),T(native_max),T(full_max),T(mutex_max),T(tag),(int64_t)T(guest),T(seq));sink(ctx,line);
  #undef T
 }
 for(unsigned p=0;p<AUDIO_DIAG_PORTS;p++)if(LOAD(&at_native[p].native_calls)){
  snprintf(line,sizeof line,"LIFT_AUDIO_NATIVE_WAIT schema=1 batch=%"PRIu64" ms=%"PRIu64" slot=%u full=%"PRIu64" mutex=%"PRIu64" full_ns=%"PRIu64" mutex_ns=%"PRIu64" native_calls=%"PRIu64" native_ns=%"PRIu64,
   batch,ms,p,LOAD(&at_native[p].full),LOAD(&at_native[p].mutex),LOAD(&at_native[p].full_ns),LOAD(&at_native[p].mutex_ns),LOAD(&at_native[p].native_calls),LOAD(&at_native[p].native_ns));sink(ctx,line);
 }
 LiftAudioTiming copy[AT_EVENT_CAP];uint64_t n=0;
 if(at_enter()){
  uint64_t end=at_events_total,begin=end>AT_EVENT_CAP?end-AT_EVENT_CAP:0;
  for(uint64_t i=begin;i<end;i++)copy[n++]=at_events[i%AT_EVENT_CAP];
  at_leave();
 }
 snprintf(line,sizeof line,"LIFT_AUDIO_TIMING_EVENTS schema=1 batch=%"PRIu64" ms=%"PRIu64" retained=%"PRIu64" total=%"PRIu64" dropped=%"PRIu64" contention=%"PRIu64" cap=8 window_ms=5000 repeated=1",
  batch,ms,n,LOAD(&at_events_total),LOAD(&at_dropped),LOAD(&at_contention));sink(ctx,line);
 for(uint64_t i=0;i<n;i++){LiftAudioTiming *t=&copy[i];
  snprintf(line,sizeof line,"LIFT_AUDIO_TIMING_EVENT schema=1 batch=%"PRIu64" ms=%"PRIu64" seq=%"PRIu64" kind=%s tag=%"PRIu64" guest=%d port=%d op=%u slot=%d generation=%"PRIu64" site=0x%"PRIx64" origin=%u start_ns=%"PRIu64" entry_ns=%"PRIu64" locked_ns=%"PRIu64" end_ns=%"PRIu64" outside_ns=%"PRIu64" native_ns=%"PRIu64" full_ns=%"PRIu64" mutex_ns=%"PRIu64" empty_index=%u",
   batch,ms,t->seq,t->op?"call":"empty",t->tag,t->guest_slot,t->op?(int)t->port:-1,t->op,t->native_slot,t->generation,t->site,t->bridged,t->start,t->entry,t->locked,t->end,t->outside,t->native_ns,t->full_ns,t->mutex_ns,t->empty_index);sink(ctx,line);
 }
}
