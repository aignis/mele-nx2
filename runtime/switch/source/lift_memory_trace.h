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
 * Events share the preopened per-run emergency descriptor used by NRO27. */
typedef struct { uint64_t id,parent; } LiftMemoryAttempt;
LiftMemoryAttempt lift_memory_begin(const char *origin,uint64_t requested,uint64_t effective,
 unsigned effective_valid,int32_t memory_type,uint64_t budget,unsigned budget_valid,
 const char *budget_source,uint64_t tick);
int lift_memory_end(LiftMemoryAttempt attempt,const char *origin,int64_t result,
 uint64_t effective,unsigned effective_valid,int32_t memory_type,
 uint64_t budget,unsigned budget_valid,const char *budget_source,uint64_t tick);
uint64_t lift_memory_current(void);
int lift_memory_trace_error(void);
#ifdef __cplusplus
}
#endif
#endif
