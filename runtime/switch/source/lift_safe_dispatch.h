// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH && !defined(LIFT_SAFE_TEST_ONLY) && !defined(LIFT_SAFE_CERTIFIED_SESSION) && (!defined(LIFT_SAFE_PARTIAL_MODE) || !LIFT_SAFE_PARTIAL_MODE)
#error Safe dispatch ON requires a certified session/producer contract; use TEST_ONLY only for isolated tests
#endif
#define LIFT_SAFE_METADATA_VERSION 2u
#define LIFT_SAFE_ABI_TAG 0x32500000u
#define lift_safe_init lift_safe_init_v2
#define lift_safe_resolve_frame lift_safe_resolve_frame_v2
#define LIFT_SAFE_ABI_ENTRY (LIFT_SAFE_ABI_TAG|1u)
#define LIFT_SAFE_ABI_LOCAL (LIFT_SAFE_ABI_TAG|2u)
#define LIFT_SAFE_ABI_CALL_VENEER (LIFT_SAFE_ABI_TAG|3u)
enum { LIFT_SAFE_ENTRY=1, LIFT_SAFE_LOCAL=2, LIFT_SAFE_CALL_VENEER=3 };
enum { LIFT_SAFE_CALL=1, LIFT_SAFE_JUMP_LIVE=2 };
enum { LIFT_SAFE_RUNNING=0, LIFT_SAFE_STOPPING=1, LIFT_SAFE_PARTIAL=2, LIFT_SAFE_QUIESCENT=3, LIFT_SAFE_CLOSING=4, LIFT_SAFE_CLEAN=5 };
enum { LIFT_SAFE_MISSING=1, LIFT_SAFE_AMBIGUOUS=2, LIFT_SAFE_STOPPED=3, LIFT_SAFE_UNBOUND=4, LIFT_SAFE_ABORT_RETURNED=5 };
/* Rows are immutable for the entire session, sorted by exact RIP. They describe
 * ABI boundaries, never inferred function entries or rounded instruction PCs. */
typedef struct { uint64_t rip, owner; int64_t host_rel; uint32_t kind, abi; } LiftSafeRow;
extern const char __lift_bounded_code_begin[],__lift_bounded_code_end[];
static inline uintptr_t lift_safe_relative_host(const int64_t *field){
 uintptr_t base=(uintptr_t)field;int64_t delta=*field;
 uintptr_t host=base+(uint64_t)delta;
 if((delta>=0 && host<base)||(delta<0 && host>base))return 0;
 if((host&3)||host<(uintptr_t)__lift_bounded_code_begin||host>=(uintptr_t)__lift_bounded_code_end)return 0;
 return host;
}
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
 _Atomic uint64_t admission,registered,acknowledged,unwinding;
 _Atomic unsigned armed,phase,fault_state,close_claimed;
 _Atomic uint64_t entries,locals,veneers;
 LiftSafeFrame fault;
} LiftSafeState;
typedef struct { uintptr_t host; uint64_t mode; } LiftSafeResult;
typedef void (*LiftSafeAbort)(void *);
int lift_safe_orphan_snapshot(LiftSafeFrame *);
/* Configure exactly once before workers start. Rows and profile configuration
 * remain immutable for the session. required is the complete producer inventory,
 * not merely the currently observed dispatching threads. */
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
/* Run the closer on its own control worker. The supervisor must continue
 * polling the monotonic deadline; a blocking closer cannot publish CLEAN. */
int lift_safe_close_once(LiftSafeState *,int (*close_resources)(void *),void *);
/* One binding owns an admission lease for the whole guest/producer lifetime.
 * unbind/ack is permitted only after it cannot submit or resume guest work. */
int lift_safe_bind(LiftSafeState *,unsigned producer,LiftSafeAbort,void *);
void lift_safe_unbind(void);
/* Call only from the recovery root after longjmp/certified unwind, or after a
 * positive worker join. Early unbind inside abort does not prove quiescence. */
int lift_safe_abort_complete(LiftSafeState *);
LiftSafeResult lift_safe_resolve_frame(LiftSafeFrame *);
_Noreturn void lift_safe_unresolved(LiftSafeFrame *);
