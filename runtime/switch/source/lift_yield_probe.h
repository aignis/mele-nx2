#pragma once
#include <stdint.h>
/* Single cooperative runtime writer. Snapshot reads are bounded, never wait. */
#define LIFT_YP_ACTIVE(X) X(lifetime) X(token) X(parent) X(depth) X(kind) X(phase) X(target) X(event) X(event_token) X(event_depth) X(hle_token) X(hle_epoch) X(hle_site) X(hle_identity) X(shim_phase) X(yield_token) X(yield_epoch) X(io_origin)
#define LIFT_YP_COUNTS(X) X(yields) X(decisions) X(switches) X(arrivals) X(resumes) X(rejected) X(shims)
#define LIFT_YP_SLOT_COUNT(n) uint64_t slot_##n, global_##n;
#define LIFT_YP_COUNT_FIELDS(X) X(slot_yields) X(global_yields) X(slot_decisions) X(global_decisions) X(slot_switches) X(global_switches) X(slot_arrivals) X(global_arrivals) X(slot_resumes) X(global_resumes) X(slot_rejected) X(global_rejected) X(slot_shims) X(global_shims)
#define LIFT_YP_FIELDS(X) LIFT_YP_ACTIVE(X) LIFT_YP_COUNT_FIELDS(X) X(slot) X(serial) X(effective_switches)
enum { YP_YIELD=1, YP_PM4, YP_CALLBACK, YP_SHIM, YP_DIRECT, YP_START, YP_IO, YP_CRUMB };
enum { YP_ENTER=1, YP_PM4_RETURN, YP_DECISION, YP_SWITCH, YP_RESUME, YP_REENTRY, YP_LEAVE, YP_RESET, YP_ARRIVE, YP_PREFIX, YP_BODY, YP_EPILOGUE, YP_REJECT };
typedef struct {
#define YP_MEMBER(n) uint64_t n;
 LIFT_YP_FIELDS(YP_MEMBER)
#undef YP_MEMBER
} LiftYieldValue;
typedef struct { uint64_t generation; LiftYieldValue value; } LiftYieldSnapshot;
typedef struct { int slot; LiftYieldValue previous, entered; } LiftYieldFrame;
#ifdef LIFT_YIELD_PROBE
#ifndef LIFT_HLE_OBSERVER
#error LIFT_YIELD_PROBE_requires_LIFT_HLE_OBSERVER_in_every_instrumented_TU
#endif
void lift_yp_enter(unsigned kind, LiftYieldFrame *f);
void lift_yp_shim(uint64_t identity,uint64_t site,LiftYieldFrame *f);
void lift_yp_hle_identity(uint64_t *token,uint64_t *epoch);
void lift_yp_mark(unsigned phase,int target);
void lift_yp_leave(const LiftYieldFrame *f);
void lift_yp_reset(int slot);
int lift_yp_arrive(const LiftYieldFrame *f);
void lift_yp_require_units(void);
/* slot -2 selects coherent latest runtime publication; -1..47 fiber views.
 * 0 unknown, 1 valid, 2 busy. Outputs zero on unknown/busy; no retry. */
int lift_yp_read(int slot,LiftYieldSnapshot *out);
/* One attempt: global/slot/HLE/global. 0 unknown, 1 correlated, 2 busy/moved.
 * All outputs zero on failure; no mixed-old fallback. */
#include "lift_hle_observer.h"
int lift_yp_capture(LiftYieldSnapshot *live,LiftYieldSnapshot *fiber,LiftHleSnapshot *hle);
#define YP_ARRIVAL(frame) lift_yp_arrive(&(frame))
#define YP_ENTER_FRAME(name,kind) LiftYieldFrame name; lift_yp_enter(kind,&name)
#define YP_SHIM_FRAME(name,identity,site) LiftYieldFrame name; lift_yp_shim(identity,site,&name)
#define YP_MARK(phase,target) lift_yp_mark(phase,target)
#define YP_LEAVE_FRAME(name) lift_yp_leave(&name)
/* GNU C expression, only used with non-void stdio operations. */
#define YP_IO_EXPR(expr) ({ LiftYieldFrame yp_io_frame; lift_yp_enter(YP_IO,&yp_io_frame); __auto_type yp_io_result=(expr); lift_yp_leave(&yp_io_frame); yp_io_result; })
#else
#define YP_ARRIVAL(frame) ((void)0)
#define YP_ENTER_FRAME(name,kind) ((void)0)
#define YP_SHIM_FRAME(name,identity,site) ((void)0)
#define YP_MARK(phase,target) ((void)0)
#define YP_LEAVE_FRAME(name) ((void)0)
#define YP_IO_EXPR(expr) (expr)
#endif
