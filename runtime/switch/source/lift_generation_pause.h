/* SPDX-License-Identifier: MIT */
#ifndef LIFT_GENERATION_PAUSE_H
#define LIFT_GENERATION_PAUSE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define LIFT_PAUSE_WRITERS 128
#define LIFT_PAUSE_LABEL 96
typedef struct {
 uint64_t generation, request_ns, ack_ns, resume_ns, wait_ns, pause_ns;
 uint64_t first_handle, first_owner, entered, acknowledgements, blocked_entries;
 unsigned registered, active, all_acked, cancelled;
 char first_label[LIFT_PAUSE_LABEL];
} LiftPauseReport;
/* A writer owns an interval from enter through leave. All its writes, including
 * kernel writes into its guest buffer, must finish before leave/poll/idle.
 * Registration starts idle; enter blocks admission during a request. Labels must remain valid
 * through unregister. No API that waits may be called with a service lock. */
uint64_t lift_pause_writer_register(uint64_t owner,const char *label);
void lift_pause_writer_unregister(uint64_t handle);
void lift_pause_writer_enter(uint64_t handle);
/* CP coroutine admission: return zero instead of blocking its executor. */
int lift_pause_writer_try_enter(uint64_t handle);
void lift_pause_writer_leave(uint64_t handle);
void lift_pause_writer_poll(uint64_t handle);
void lift_pause_writer_label(uint64_t handle,const char *label);
uint64_t lift_pause_request(void);
int lift_pause_wait(uint64_t generation,uint64_t timeout_ns,LiftPauseReport *out);
int lift_pause_wait_retired(uint64_t generation,uint64_t timeout_ns,LiftPauseReport *out);
int lift_pause_resume(uint64_t generation,LiftPauseReport *out);
int lift_pause_cancel(uint64_t generation,LiftPauseReport *out);
void lift_pause_snapshot(LiftPauseReport *out);
int lift_pause_copy_hold(uint64_t generation);
void lift_pause_copy_drop(uint64_t generation);
int lift_pause_copy_begin(uint64_t generation);
void lift_pause_copy_end(uint64_t generation);
int lift_pause_copy_allowed(void);
typedef struct {const char *previous;} LiftPauseFrame;
#ifdef LIFT_GENERATION_PAUSE
void lift_pause_guest_begin(uint64_t owner);
void lift_pause_guest_end(void);
LiftPauseFrame lift_pause_hle_begin(const char *name);
void lift_pause_hle_end(LiftPauseFrame frame);
void lift_pause_runtime_poll(void);
/* Explicitly after the last guest write, before an external wait, outside all
 * service locks; end must precede the next guest read/write. Never infer idle
 * merely because a thread is inside HLE, in read(), or holds a condition. */
unsigned lift_pause_idle_begin(const char *reason);
void lift_pause_idle_end(unsigned was_active);
#else
static inline void lift_pause_guest_begin(uint64_t owner){(void)owner;}
static inline void lift_pause_guest_end(void){}
static inline LiftPauseFrame lift_pause_hle_begin(const char*n){(void)n;LiftPauseFrame f={0};return f;}
static inline void lift_pause_hle_end(LiftPauseFrame f){(void)f;}
static inline void lift_pause_runtime_poll(void){}
static inline unsigned lift_pause_idle_begin(const char*n){(void)n;return 0;}
static inline void lift_pause_idle_end(unsigned n){(void)n;}
#endif
#ifdef __cplusplus
}
#endif
#endif
