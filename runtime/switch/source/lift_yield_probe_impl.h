#pragma once
#include "lift_yield_probe.h"
#ifdef LIFT_YIELD_PROBE
_Static_assert(__atomic_always_lock_free(8,0), "probe requires lock-free u64");
extern int me1_current_slot(void);
static LiftYieldSnapshot yp_published[49];
static LiftYieldValue yp_owner[49];
static uint64_t yp_token;
static int yp_index(int slot) { return slot >= -1 && slot < 48 ? slot+1 : -1; }
static void yp_publish(int slot) {
 int i=yp_index(slot); LiftYieldSnapshot *p=&yp_published[i];
 uint64_t seq=__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST);
 __atomic_store_n(&p->generation,seq+1,__ATOMIC_SEQ_CST);
#define YP_STORE(n) __atomic_store_n(&p->value.n,yp_owner[i].n,__ATOMIC_SEQ_CST);
 LIFT_YP_FIELDS(YP_STORE)
#undef YP_STORE
 __atomic_store_n(&p->generation,seq+2,__ATOMIC_SEQ_CST);
#ifdef LIFT_YIELD_PROBE_TEST
 extern void lift_yp_test_event(int slot);
 lift_yp_test_event(slot); /* test-only, after complete publication */
#endif
}
int lift_yp_read(int slot,LiftYieldSnapshot *out) {
 *out=(LiftYieldSnapshot){0}; int i=yp_index(slot); if(i<0) return 0;
 LiftYieldSnapshot *p=&yp_published[i];
 uint64_t seq=__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST);
 if(!seq) return 0;
 if(seq&1) return 2;
 LiftYieldSnapshot copy={.generation=seq};
#define YP_LOAD(n) copy.value.n=__atomic_load_n(&p->value.n,__ATOMIC_SEQ_CST);
 LIFT_YP_FIELDS(YP_LOAD)
#undef YP_LOAD
 if(__atomic_load_n(&p->generation,__ATOMIC_SEQ_CST)!=seq) return 2;
 *out=copy; return 1;
}
void lift_yp_enter(unsigned kind,LiftYieldFrame *f) {
 int slot=me1_current_slot(),i=yp_index(slot); *f=(LiftYieldFrame){.slot=slot}; if(i<0) return;
 f->previous=yp_owner[i];
 LiftYieldValue v={.lifetime=f->previous.lifetime,.token=++yp_token,.parent=f->previous.token,
 .depth=f->previous.depth+1,.kind=kind,.phase=YP_ENTER,.target=(uint64_t)(int64_t)-2,
 .event=YP_ENTER,.event_token=yp_token,.event_depth=f->previous.depth+1};
 f->entered=v; yp_owner[i]=v; yp_publish(slot);
}
void lift_yp_mark(unsigned phase,int target) {
 int slot=me1_current_slot(),i=yp_index(slot); if(i<0 || !yp_owner[i].depth) return;
 LiftYieldValue *v=&yp_owner[i]; v->phase=phase; v->target=(uint64_t)(int64_t)target;
 v->event=phase; v->event_token=v->token; v->event_depth=v->depth; yp_publish(slot);
}
void lift_yp_leave(const LiftYieldFrame *f) {
 int i=yp_index(f->slot); if(i<0 || yp_owner[i].lifetime!=f->entered.lifetime) return;
 yp_owner[i]=f->previous; yp_owner[i].event=YP_LEAVE;
 yp_owner[i].event_token=f->entered.token; yp_owner[i].event_depth=f->entered.depth;
 yp_publish(f->slot);
}
void lift_yp_arrive(void) {
 int slot=me1_current_slot(),i=yp_index(slot); if(i<0) return;
 yp_owner[i].event=YP_ARRIVE; yp_owner[i].event_token=yp_owner[i].token;
 yp_owner[i].event_depth=yp_owner[i].depth; yp_publish(slot);
}
void lift_yp_reset(int slot) {
 int i=yp_index(slot); if(i<0) return;
 yp_owner[i]=(LiftYieldValue){.lifetime=yp_owner[i].lifetime+1,.event=YP_RESET}; yp_publish(slot);
}
#endif
