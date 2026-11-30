// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH && !defined(LIFT_SAFE_TEST_ONLY) && !defined(LIFT_SAFE_CERTIFIED_SESSION)
#error Safe dispatch ON requires a certified session/producer contract; use TEST_ONLY only for isolated tests
#endif
#define LIFT_SAFE_ABI_ENTRY 1u
#define LIFT_SAFE_ABI_LOCAL 2u
#define LIFT_SAFE_ABI_CALL_VENEER 3u
enum { LIFT_SAFE_ENTRY=1, LIFT_SAFE_LOCAL=2, LIFT_SAFE_CALL_VENEER=3 };
enum { LIFT_SAFE_CALL=1, LIFT_SAFE_JUMP_LIVE=2 };
enum { LIFT_SAFE_RUNNING=0, LIFT_SAFE_STOPPING=1, LIFT_SAFE_PARTIAL=2, LIFT_SAFE_CLEAN=3 };
enum { LIFT_SAFE_MISSING=1, LIFT_SAFE_AMBIGUOUS=2, LIFT_SAFE_STOPPED=3, LIFT_SAFE_UNBOUND=4 };
/* Rows are immutable for the entire session, sorted by exact RIP. They describe
 * ABI boundaries, never inferred function entries or rounded instruction PCs. */
typedef struct { uint64_t rip, owner; uintptr_t host; uint32_t kind, abi; } LiftSafeRow;
_Static_assert(sizeof(LiftSafeRow)==32,"metadata row ABI");
typedef struct {
 uint64_t x29,x30,target,owner,site,operation,nzcv,fpcr,fpsr,host_sp;
 uint64_t gpr[16]; uint8_t vectors[32][16];
 uintptr_t host; uint64_t mode,error,soft_flags;
} LiftSafeFrame;
_Static_assert(sizeof(LiftSafeFrame)==752,"safe bridge frame ABI");
_Static_assert(offsetof(LiftSafeFrame,gpr)==80,"GPR offset");
_Static_assert(offsetof(LiftSafeFrame,vectors)==208,"SIMD offset");
_Static_assert(offsetof(LiftSafeFrame,host)==720,"decision offset");
typedef void (*LiftSafeProfile)(void *,const LiftSafeFrame *,unsigned kind);
typedef struct {
 LiftSafeProfile profile; void *profile_cookie;
 const LiftSafeRow *rows; size_t count; uint64_t required;
 /* admission packs STOP in bit 63 and outstanding work in the low bits. */
 _Atomic uint64_t admission,registered,acknowledged;
 _Atomic unsigned armed,phase,fault_state,close_claimed;
 _Atomic uint64_t entries,locals,veneers;
 LiftSafeFrame fault;
} LiftSafeState;
typedef struct { uintptr_t host; uint64_t mode; } LiftSafeResult;
typedef void (*LiftSafeAbort)(void *);
int lift_safe_orphan_snapshot(LiftSafeFrame *);
int lift_safe_init(LiftSafeState *,const LiftSafeRow *,size_t,uint64_t required);
int lift_safe_set_profile(LiftSafeState *,LiftSafeProfile,void *);
int lift_safe_register(LiftSafeState *,unsigned producer);
int lift_safe_arm(LiftSafeState *);
int lift_safe_enter(LiftSafeState *);
void lift_safe_leave(LiftSafeState *);
int lift_safe_stop_requested(const LiftSafeState *);
void lift_safe_request_stop(LiftSafeState *);
int lift_safe_acknowledge(LiftSafeState *,unsigned producer);
/* Deadline is supplied by the supervisor's monotonic clock. No blocking calls. */
unsigned lift_safe_poll(LiftSafeState *,int deadline_expired);
int lift_safe_close_once(LiftSafeState *,void (*close_resources)(void *),void *);
int lift_safe_bind(LiftSafeState *,unsigned producer,LiftSafeAbort,void *);
void lift_safe_unbind(void);
LiftSafeResult lift_safe_resolve_frame(LiftSafeFrame *);
_Noreturn void lift_safe_unresolved(LiftSafeFrame *);
