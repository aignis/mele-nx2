// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#include <stddef.h>
/* Proposed C ABI, owned by E1 until E3 publishes the shared declaration.
 * Adapter installation/removal requires API+CP quiescence. enabled must stay
 * constant during a run. Callbacks are noexcept, non-reentrant and must copy
 * bytes synchronously; pointers expire on return. No backend calls permitted.
 * Calls may arrive concurrently on admission/API-worker/CP threads. Adapter
 * serializes its writer; it must not wait for another backend thread.
 * source identifies Liverpool (or NULL for admission); key identifies owned
 * root (ADMIT) or coroutine (BIND/ENTER/LEAVE). BIND associates task->ticket
 * before queue unlock; ENTER selects that task on the calling CP thread.
 * READ is immediately before packet decoding, including nested GFX/CE/ASC.
 * Only ADMIT has guest VA. READ pointers are host addresses, NOT guest VAs.
 * Adapter maps roots and decodes IB edges; unresolved reads fail coverage.
 * DONE follows task destruction and rasterizer tail, before completion publish.
 * It is CP completion, never GPU completion. ticket is local to source.
 * Failed partial publication has no BIND: adapter must reject unbound reads.
 * Empty streams produce no READ. External SubmitGfx/ASC are unbound: partial.
 * Sink errors must be sticky in adapter; cannot alter renderer behavior.
 * OFF: no copies, allocations, registry locks or synchronization changes.
 */
#ifdef __cplusplus
extern "C" {
#endif
enum { R0_ADMIT=1,R0_BIND=2,R0_ENTER=3,R0_READ_VERSION=4,R0_CP_DONE=5,R0_LEAVE=6 };
int lift_r0_enabled(void) __attribute__((weak));
void lift_r0_event(uint32_t kind,const void *source,uint64_t ticket,
                   const void *key,const uint32_t *words,size_t count,
                   uint64_t guest_va,uint32_t route) __attribute__((weak));
#ifdef __cplusplus
}
namespace T2552 {
inline void Event(uint32_t kind,const void *source,uint64_t ticket=0,
                  const void *key=nullptr,const uint32_t *words=nullptr,
                  size_t count=0,uint64_t va=0,uint32_t route=0) noexcept {
 if(lift_r0_enabled && lift_r0_event && lift_r0_enabled())
  lift_r0_event(kind,source,ticket,key,words,count,va,route);
}
inline void Read(const void *source,const uint32_t *p,size_t n,uint32_t route) noexcept {
 if(!lift_r0_enabled || !lift_r0_event || !lift_r0_enabled() || !n)return;
 const size_t count=(*p>>30)==2?1:((*p>>16)&0x3fff)+2;
 Event(R0_READ_VERSION,source,0,nullptr,p,count<n?count:n,0,route);
}
}

#endif // __cplusplus
