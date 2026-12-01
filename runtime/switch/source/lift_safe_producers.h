/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
#include <stdint.h>
enum { LSP_MAIN, LSP_NATIVE, LSP_FIBER, LSP_HLE, LSP_AUDIO, LSP_GRAPHICS,
 LSP_HEARTBEAT, LSP_WATCHDOG, LSP_FRONTEND, LSP_IO, LSP_SAMPLER, LSP_ROLES };
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#ifdef __cplusplus
typedef struct LiftSafeState LiftSafeState;
extern "C" {
#else
#include "lift_safe_dispatch.h"
#endif
/* Hooks are immutable after install. wake must not block or free resources;
 * joined is a nonblocking positive observation of ALL role instances joined.
 * Zero means pending; negative means failure. Never infer join from a guest flag. */
typedef struct { void (*wake)(void *); int (*joined)(void *); void *cookie; } LiftProducerHooks;
int lift_producers_install(LiftSafeState *,uint64_t certified,const LiftProducerHooks[LSP_ROLES]);
int lift_producer_begin(unsigned);
void lift_producer_end(unsigned);
int lift_producer_root_begin(unsigned);
void lift_producer_root_end(unsigned);
int lift_producers_stopping(void);
unsigned lift_producers_poll(int deadline_expired);
unsigned lift_producers_wait(uint64_t monotonic_deadline_ns);
int lift_producers_close(int (*)(void *),void *);
#ifdef __cplusplus
[[noreturn]] void lift_producers_park(void);
}
#else
_Noreturn void lift_producers_park(void);
#endif
#else
static inline int lift_producer_begin(unsigned p){(void)p;return 1;}
static inline void lift_producer_end(unsigned p){(void)p;}
static inline int lift_producer_root_begin(unsigned p){(void)p;return 1;}
static inline void lift_producer_root_end(unsigned p){(void)p;}
static inline int lift_producers_stopping(void){return 0;}
#endif
