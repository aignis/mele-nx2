#pragma once
#include <stdint.h>
/* Opt-in observation only. One runtime-thread writer; nonwaiting atomic reader.
 * Slots are fibers, not evidence of the currently executing OS thread. */
#define LIFT_YP_FIELDS(X) X(lifetime) X(token) X(parent) X(depth) X(kind) X(phase) X(target) X(event) X(event_token) X(event_depth)
enum { YP_YIELD=1, YP_PM4, YP_CALLBACK };
enum { YP_ENTER=1, YP_PM4_RETURN, YP_DECISION, YP_SWITCH, YP_RESUME, YP_REENTRY, YP_LEAVE, YP_RESET, YP_ARRIVE };
typedef struct {
#define YP_MEMBER(n) uint64_t n;
 LIFT_YP_FIELDS(YP_MEMBER)
#undef YP_MEMBER
} LiftYieldValue;
typedef struct { uint64_t generation; LiftYieldValue value; } LiftYieldSnapshot;
typedef struct { int slot; LiftYieldValue previous, entered; } LiftYieldFrame;
#ifdef LIFT_YIELD_PROBE
void lift_yp_enter(unsigned kind, LiftYieldFrame *f);
void lift_yp_mark(unsigned phase, int target);
void lift_yp_leave(const LiftYieldFrame *f);
void lift_yp_reset(int slot);
void lift_yp_arrive(void);
/* 0 unknown, 1 valid, 2 busy; output zero on unknown/busy. No retries. */
int lift_yp_read(int slot, LiftYieldSnapshot *out);
#define YP_ARRIVAL() lift_yp_arrive()
#define YP_ENTER_FRAME(name,kind) LiftYieldFrame name; lift_yp_enter(kind,&name)
#define YP_MARK(phase,target) lift_yp_mark(phase,target)
#define YP_LEAVE_FRAME(name) lift_yp_leave(&name)
#else
#define YP_ARRIVAL() ((void)0)
#define YP_ENTER_FRAME(name,kind) ((void)0)
#define YP_MARK(phase,target) ((void)0)
#define YP_LEAVE_FRAME(name) ((void)0)
#endif
