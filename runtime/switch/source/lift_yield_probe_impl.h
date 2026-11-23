#pragma once
#include "lift_yield_probe.h"
#ifdef LIFT_YIELD_PROBE
_Static_assert(__atomic_always_lock_free(8,0), "probe requires lock-free u64");
extern int me1_current_slot(void);
extern unsigned lift_thread_switches;
/* Link anchors deliberately volatile: mixed activation cannot silently link. */
extern const volatile unsigned lift_yp_pm4_v2, lift_yp_dispatch_v2, lift_yp_io_v2;
void lift_yp_require_units(void) { (void)lift_yp_pm4_v2; (void)lift_yp_dispatch_v2; (void)lift_yp_io_v2; }
typedef struct {
#define YP_COUNT(n) uint64_t n;
 LIFT_YP_COUNTS(YP_COUNT)
#undef YP_COUNT
} YpCounts;
static LiftYieldSnapshot yp_published[50]; /* last = global live */
static LiftYieldValue yp_owner[49];
static YpCounts yp_counts[49], yp_totals;
static uint64_t yp_token, yp_serial;
static int yp_index(int slot) { return slot >= -1 && slot < 48 ? slot+1 : -1; }
static void yp_store(LiftYieldSnapshot *p,const LiftYieldValue *v) {
 uint64_t seq=__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST);
 __atomic_store_n(&p->generation,seq+1,__ATOMIC_SEQ_CST);
#ifdef LIFT_YIELD_PROBE_TEST
 extern void lift_yp_test_midpublish(void);
 lift_yp_test_midpublish();
#endif
#define YP_STORE(n) __atomic_store_n(&p->value.n,v->n,__ATOMIC_SEQ_CST);
 LIFT_YP_FIELDS(YP_STORE)
#undef YP_STORE
 __atomic_store_n(&p->generation,seq+2,__ATOMIC_SEQ_CST);
}
static void yp_publish(int slot) {
 int i=yp_index(slot); LiftYieldValue copy=yp_owner[i];
#define YP_COPY(n) copy.slot_##n=yp_counts[i].n; copy.global_##n=yp_totals.n;
 LIFT_YP_COUNTS(YP_COPY)
#undef YP_COPY
 copy.slot=(uint64_t)(int64_t)slot; copy.serial=++yp_serial;
 copy.effective_switches=__atomic_load_n(&lift_thread_switches,__ATOMIC_RELAXED);
 yp_store(&yp_published[i],&copy); yp_store(&yp_published[49],&copy);
#ifdef LIFT_YIELD_PROBE_TEST
 extern void lift_yp_test_event(int slot);
 lift_yp_test_event(slot);
#endif
}
int lift_yp_read(int slot,LiftYieldSnapshot *out) {
 *out=(LiftYieldSnapshot){0}; int i=slot==-2?49:yp_index(slot); if(i<0) return 0;
 LiftYieldSnapshot *p=&yp_published[i];
 uint64_t seq=__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST);
 if(!seq) return 0;
 if(seq&1) return 2;
 LiftYieldSnapshot copy={.generation=seq};
#define YP_LOAD(n) copy.value.n=__atomic_load_n(&p->value.n,__ATOMIC_SEQ_CST);
 LIFT_YP_FIELDS(YP_LOAD)
#undef YP_LOAD
#ifdef LIFT_YIELD_PROBE_TEST
 extern void lift_yp_test_midread(void);
 lift_yp_test_midread();
#endif
 if(__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST)!=seq) return 2;
 *out=copy; return 1;
}
int lift_yp_capture(LiftYieldSnapshot *live,LiftYieldSnapshot *fiber,LiftHleSnapshot *hle) {
 *live=(LiftYieldSnapshot){0}; *fiber=(LiftYieldSnapshot){0}; *hle=(LiftHleSnapshot){0};
 LiftYieldSnapshot a,b,c; LiftHleSnapshot h;
 int r=lift_yp_read(-2,&a); if(r!=1) return r;
 if(a.value.event==YP_RESET || a.value.event==YP_SWITCH || a.value.event==YP_REJECT) return 2;
 int slot=(int)(int64_t)a.value.slot;
 if(lift_yp_read(slot,&b)!=1 || lift_hle_observer_read(slot,&h)!=LIFT_HLE_VALID || lift_yp_read(-2,&c)!=1) return 2;
 if(a.generation!=c.generation || a.value.serial!=b.value.serial ||
 h.value.probe_token!=a.value.hle_token || h.value.probe_epoch!=a.value.hle_epoch) return 2;
 *live=a; *fiber=b; *hle=h; return 1;
}
void lift_yp_enter(unsigned kind,LiftYieldFrame *f) {
 int slot=me1_current_slot(),i=yp_index(slot); *f=(LiftYieldFrame){.slot=slot}; if(i<0) return;
 f->previous=yp_owner[i];
 uint64_t token=++yp_token; /* sequenced before every use */
 LiftYieldValue v=f->previous;
 v.token=token; v.parent=f->previous.token; v.depth=f->previous.depth+1;
 v.kind=kind; v.phase=YP_ENTER; v.target=(uint64_t)(int64_t)-2;
 v.event=YP_ENTER; v.event_token=token; v.event_depth=v.depth;
 if(kind==YP_YIELD || kind==YP_DIRECT) { v.yield_token=token; v.yield_epoch=v.lifetime; }
 if(kind==YP_IO && f->previous.kind!=YP_IO) v.io_origin=f->previous.kind;
 if(kind==YP_YIELD) { yp_counts[i].yields++; yp_totals.yields++; }
 f->entered=v; yp_owner[i]=v; yp_publish(slot);
}
void lift_yp_shim(uint64_t identity,uint64_t site,LiftYieldFrame *f) {
 lift_yp_enter(YP_SHIM,f); int i=yp_index(f->slot); if(i<0) return;
 LiftYieldValue *v=&yp_owner[i]; v->hle_token=v->token; v->hle_epoch=v->lifetime;
 v->hle_identity=identity; v->hle_site=site; v->phase=YP_PREFIX; v->shim_phase=YP_PREFIX; v->event=YP_PREFIX;
 yp_counts[i].shims++; yp_totals.shims++; f->entered=*v; yp_publish(f->slot);
}
void lift_yp_hle_identity(uint64_t *token,uint64_t *epoch) {
 int i=yp_index(me1_current_slot()); *token=i<0?0:yp_owner[i].hle_token; *epoch=i<0?0:yp_owner[i].hle_epoch;
}
void lift_yp_mark(unsigned phase,int target) {
 int slot=me1_current_slot(),i=yp_index(slot); if(i<0 || !yp_owner[i].depth) return;
 LiftYieldValue *v=&yp_owner[i]; v->phase=phase; v->target=(uint64_t)(int64_t)target;
 if(v->kind==YP_SHIM && phase>=YP_PREFIX && phase<=YP_EPILOGUE) v->shim_phase=phase;
 if(phase==YP_DECISION) { yp_counts[i].decisions++; yp_totals.decisions++; }
 if(phase==YP_SWITCH) { yp_counts[i].switches++; yp_totals.switches++; }
 if(phase==YP_RESUME) { yp_counts[i].resumes++; yp_totals.resumes++; }
 v->event=phase; v->event_token=v->token; v->event_depth=v->depth; yp_publish(slot);
}
void lift_yp_leave(const LiftYieldFrame *f) {
 int i=yp_index(f->slot); if(i<0 || yp_owner[i].lifetime!=f->entered.lifetime || yp_owner[i].token!=f->entered.token) return;
 yp_owner[i]=f->previous; yp_owner[i].event=YP_LEAVE;
 yp_owner[i].event_token=f->entered.token; yp_owner[i].event_depth=f->entered.depth;
 yp_publish(f->slot);
}
int lift_yp_arrive(const LiftYieldFrame *f) {
 int slot=me1_current_slot(),i=yp_index(slot); if(i<0) return 0;
 LiftYieldValue *v=&yp_owner[i];
 if(f->slot!=slot || !v->lifetime || !v->depth || v->lifetime!=f->entered.lifetime || v->token!=f->entered.token || v->depth!=f->entered.depth) {
  yp_counts[i].rejected++; yp_totals.rejected++; v->event=YP_REJECT;
  v->event_token=f->entered.token; v->event_depth=f->entered.depth; yp_publish(slot); return 0;
 }
 yp_counts[i].arrivals++; yp_totals.arrivals++;
 v->event=YP_ARRIVE; v->event_token=v->token; v->event_depth=v->depth; yp_publish(slot); return 1;
}
void lift_yp_reset(int slot) {
 int i=yp_index(slot); if(i<0) return;
 yp_owner[i]=(LiftYieldValue){.lifetime=yp_owner[i].lifetime+1,.event=YP_RESET}; yp_publish(slot);
}
#endif
