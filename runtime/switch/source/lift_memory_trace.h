/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_MEMORY_TRACE_H
#define LIFT_MEMORY_TRACE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Tokens live on the caller stack. Nested attempts name their parent; no table,
 * allocator query, formatting library or heap allocation is used by the writer.
 * effective_valid/budget_valid=0 means unknown, never estimated from a request.
 * Origin/source tags are limited to48 bytes and whitespace becomes underscore.
 * source must identify estimates explicitly (e.g. vma_estimate or guest_limit).
 * Records reuse the27 session identity and bounded raw writer. Switch uses
 * a dedicated preopened FsFile; native banks use the emergency descriptor. */
typedef struct { uint64_t id,parent; } LiftMemoryAttempt;
LiftMemoryAttempt lift_memory_begin(const char *origin,uint64_t requested,uint64_t effective,
 unsigned effective_valid,int32_t memory_type,uint64_t budget,unsigned budget_valid,
 const char *budget_source,uint64_t tick);
int lift_memory_end(LiftMemoryAttempt attempt,const char *origin,int64_t result,
 uint64_t effective,unsigned effective_valid,int32_t memory_type,
 uint64_t budget,unsigned budget_valid,const char *budget_source,uint64_t tick);
LiftMemoryAttempt lift_memory_begin_ex(const char*,uint64_t,unsigned,uint64_t,unsigned,int32_t,uint64_t,unsigned,const char*,uint64_t);
int lift_memory_ready(void);
int lift_memory_recording(void);
void lift_memory_unobserved(uint64_t);
void lift_memory_note(const char*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t lift_memory_current(void);
int lift_memory_trace_error(void);
#ifdef __cplusplus
}
#endif
#endif
