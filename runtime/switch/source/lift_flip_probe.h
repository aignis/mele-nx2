/* SPDX-License-Identifier: MIT. T2624 diagnostic ABI; existing layouts untouched. */
#ifndef LIFT_FLIP_PROBE_H
#define LIFT_FLIP_PROBE_H
#include <stdint.h>
#ifndef LIFT_FLIP_DIAGNOSTIC
#define LIFT_FLIP_DIAGNOSTIC 0
#endif
#if LIFT_FLIP_DIAGNOSTIC != 0 && LIFT_FLIP_DIAGNOSTIC != 1
#error LIFT_FLIP_DIAGNOSTIC must be 0 or 1
#endif
enum {
 LIFT_FLIP_SUBMIT_BEGIN=512,LIFT_FLIP_SUBMIT_END,
 LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,
 LIFT_FLIP_ACQUIRE_BEGIN,LIFT_FLIP_ACQUIRE_END,
 LIFT_FLIP_PRESENT_BEGIN,LIFT_FLIP_PRESENT_END,
 LIFT_FLIP_TICKETS,LIFT_FLIP_ENQUEUED,LIFT_FLIP_COMPLETED,LIFT_FLIP_JOB_BEGIN,LIFT_FLIP_JOB_END,LIFT_FLIP_FIFO_STATE,LIFT_FLIP_OBSERVER_TICKETS,LIFT_FLIP_OBSERVER_FIFO,LIFT_FLIP_OBSERVER_UNSTABLE,LIFT_FLIP_WAIT_CPU,LIFT_FLIP_SUBMIT_WORK_BEGIN,LIFT_FLIP_SUBMIT_WORK_END,LIFT_FLIP_PENDING_STATE,LIFT_FLIP_DESCRIPTOR
};
enum {
 LIFT_FLIP_API_MUTEX=1,LIFT_FLIP_API_ADMISSION,LIFT_FLIP_API_COMPLETION,
 LIFT_FLIP_VO_MUTEX,LIFT_FLIP_EQUEUE,LIFT_FLIP_VBLANK,
 LIFT_FLIP_CP_PENDING,LIFT_FLIP_CP_IDLE,LIFT_FLIP_PRESENT_SLOT,
 LIFT_FLIP_BRIDGE_MUTEX,LIFT_FLIP_RENDER_MUTEX
};
typedef struct {uint64_t id,frame,previous_id,previous_frame;} LiftFlipProbeToken;
#ifdef __cplusplus
extern "C" {
#endif
#if LIFT_FLIP_DIAGNOSTIC
LiftFlipProbeToken lift_flip_probe_begin(unsigned,uint64_t,uint64_t);
void lift_flip_probe_end(unsigned,LiftFlipProbeToken,uint64_t,uint64_t);
void lift_flip_probe_pair(unsigned,uint64_t,uint64_t,uint64_t);
LiftFlipProbeToken lift_flip_probe_current(void);
LiftFlipProbeToken lift_flip_probe_submission_context(void);
LiftFlipProbeToken lift_flip_probe_swap(LiftFlipProbeToken);
#else
static inline LiftFlipProbeToken lift_flip_probe_begin(unsigned k,uint64_t o,uint64_t v){(void)k;(void)o;(void)v;LiftFlipProbeToken t={0,0,0,0};return t;}
static inline void lift_flip_probe_end(unsigned k,LiftFlipProbeToken t,uint64_t o,uint64_t v){(void)k;(void)t;(void)o;(void)v;}
static inline void lift_flip_probe_pair(unsigned k,uint64_t o,uint64_t a,uint64_t b){(void)k;(void)o;(void)a;(void)b;}
static inline LiftFlipProbeToken lift_flip_probe_current(void){LiftFlipProbeToken t={0,0,0,0};return t;}
static inline LiftFlipProbeToken lift_flip_probe_submission_context(void){return lift_flip_probe_current();}
static inline LiftFlipProbeToken lift_flip_probe_swap(LiftFlipProbeToken t){(void)t;return lift_flip_probe_current();}
#endif
#ifdef __cplusplus
}
#include <exception>
#if LIFT_FLIP_DIAGNOSTIC
#define LIFT_FLIP_CAPTURE(name) ,name
#define LIFT_FLIP_BIND(name,value) T2624::Bind name(value)
#else
#define LIFT_FLIP_CAPTURE(name)
#define LIFT_FLIP_BIND(name,value) ((void)0)
#endif
namespace T2624 {
#if LIFT_FLIP_DIAGNOSTIC
struct Bind {
 LiftFlipProbeToken old;
 explicit Bind(LiftFlipProbeToken context):old(lift_flip_probe_swap(context)){}
 ~Bind(){lift_flip_probe_swap(old);}
};
struct Scope {
 LiftFlipProbeToken token;unsigned end;uint64_t object;int exceptions;
 Scope(unsigned begin,unsigned finish,uint64_t o,uint64_t value=0):token(lift_flip_probe_begin(begin,o,value)),end(finish),object(o),exceptions(std::uncaught_exceptions()){}
 ~Scope(){lift_flip_probe_end(end,token,object,std::uncaught_exceptions()>exceptions?UINT64_MAX:0);}
};
#else
struct Bind {explicit Bind(LiftFlipProbeToken){}};
struct Scope {Scope(unsigned,unsigned,uint64_t,uint64_t=0){}};
#endif
}
#endif
#endif
