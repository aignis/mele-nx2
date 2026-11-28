#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef enum {
 TC_PASS, TC_BUSY, TC_CREATE_FAILED, TC_START_FAILED, TC_NO_HEARTBEAT,
 TC_PAUSE_FAILED, TC_READ_FAILED, TC_RESUME_FAILED, TC_HEARTBEAT_STOPPED,
 TC_CLEANUP_FAILED
} TcStatus;
typedef struct {
 TcStatus status;
 bool hint_pause, hint_context; /* loader hints, NOT proof of permission */
 bool pause_attempted, read_attempted, resume_attempted, cleanup_attempted;
 uint32_t create_rc, start_rc, pause_rc, read_rc, resume_rc, cleanup_rc;
 uint64_t before, after;
 bool profiler_eligible; /* default false; only true on complete PASS */
} TcReport;
/* Internal injectable protocol. Callbacks operate ONLY on an owned helper. */
typedef struct {
 void *user;
 uint64_t (*heartbeat)(void *);
 void (*wait_tick)(void *);
 uint32_t (*pause)(void *);
 uint32_t (*read_context)(void *);
 uint32_t (*resume)(void *);
} TcOps;
void tc_protocol(const TcOps *, TcReport *, unsigned ticks);
#ifdef __SWITCH__
/* Single caller, pre-guest only. Never accepts a target thread handle.
   Does not enable any profiler. See CONTRACT.md for lifetime/failure rules. */
TcReport tc_switch_probe(void);
#endif
