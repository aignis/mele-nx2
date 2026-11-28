#include "capability.h"
#include <assert.h>
#include <stdio.h>
typedef struct { uint64_t hb; unsigned p,r,u; bool paused,dead,initial_dead;
 uint32_t pause_rc,read_rc,resume_rc; } Mock;
static uint64_t hb(void *u) { return ((Mock *)u)->hb; }
static void tick(void *u) { Mock *m=u; if (!m->paused&&!m->dead&&!m->initial_dead) ++m->hb; }
static uint32_t pause_m(void *u) { Mock *m=u; ++m->p; if (!m->pause_rc) m->paused=true; return m->pause_rc; }
static uint32_t read_m(void *u) { Mock *m=u; ++m->r; assert(m->paused); return m->read_rc; }
static uint32_t resume_m(void *u) { Mock *m=u; ++m->u; if (!m->resume_rc) m->paused=false; return m->resume_rc; }
static void run(Mock m,TcStatus expected) {
 TcReport r={0}; TcOps o={&m,hb,tick,pause_m,read_m,resume_m};
 tc_protocol(&o,&r,3);
 assert(r.status==expected); assert(r.profiler_eligible==(expected==TC_PASS));
 assert(r.pause_rc==m.pause_rc); assert(r.read_rc==m.read_rc);
 assert(r.resume_rc==m.resume_rc);
 if (m.p&&!m.pause_rc) { assert(m.r==1); assert(m.u==1); assert(r.resume_attempted); }
 if (m.pause_rc) { assert(!m.r&&!m.u); }
 if (expected==TC_PASS) assert(r.after!=r.before);
}
int main(void) {
 run((Mock){0},TC_PASS);
 run((Mock){.pause_rc=0xe401},TC_PAUSE_FAILED);
 run((Mock){.read_rc=0xe402},TC_READ_FAILED);
 run((Mock){.resume_rc=0xe403},TC_RESUME_FAILED);
 run((Mock){.read_rc=0xe402,.resume_rc=0xe403},TC_RESUME_FAILED);
 run((Mock){.initial_dead=true},TC_NO_HEARTBEAT);
 /* Dead only after pause/read so preflight has passed. */
 Mock m={0}; TcReport r={0}; TcOps o={&m,hb,tick,pause_m,read_m,resume_m};
 /* Separate callback stops heartbeat when reading. */
 extern uint32_t read_dead(void *);
 o.read_context=read_dead; tc_protocol(&o,&r,3);
 assert(r.status==TC_HEARTBEAT_STOPPED&&!r.profiler_eligible&&m.u==1);
 puts("PASS: 7 protocol cases; mocks only, no Horizon capability claim");
}
uint32_t read_dead(void *u) { Mock *m=u; m->dead=true; return read_m(u); }
