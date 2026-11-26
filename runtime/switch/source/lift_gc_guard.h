/* SPDX-License-Identifier: MIT */
#ifndef LIFT_GC_GUARD_H
#define LIFT_GC_GUARD_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Roots cover ALL guest stores (including fast shims and nested callbacks).
 * No checkpoint within a writer or while holding another domain lock.
 * Collector entry must be on a nonproducer and outside renderer/runtime locks.
 */
void lift_gc_producer_enter(void);
void lift_gc_producer_leave(void);
void lift_gc_checkpoint(void);
int lift_gc_collect_begin(uint64_t timeout_ns);
void lift_gc_collect_end(void);
int lift_gc_exclusive(void);
/* Queued priority callbacks may be created by the CP while CPU roots park.
 * Pins never wait: collection must drain CP and revalidate exclusive afterwards. */
void lift_gc_async_begin(void);
void lift_gc_async_end(void);
/* Mapping generations are conservative: touching part invalidates the whole
 * old identity. Unknown mappings, overflow and unsupported operations fail shut.
 */
void lift_gc_mapping_change(uint64_t address,uint64_t size,int mapped);
uint64_t lift_gc_mapping_generation(uint64_t address,uint64_t size);
void lift_gc_mapping_unknown(void);
void lift_gc_note_hle(const char *name,const uint64_t *args,uint64_t result,const uint8_t *guest);
#ifdef __cplusplus
}
#endif
#endif
