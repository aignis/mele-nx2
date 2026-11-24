/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_TRACE_SINK_H
#define LIFT_TRACE_SINK_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define LIFT_TRACE_SESSION_BYTES (64u * 1024u * 1024u)
#define LIFT_TRACE_FINAL_RESERVE 4096u
#define LIFT_TRACE_MAX_PAYLOAD 4096u
#define LIFT_TRACE_QUEUE_RECORDS 256u
#define LIFT_TRACE_STATUS_KIND UINT32_C(0xffffff00)
#define LIFT_TRACE_OK 1
#define LIFT_TRACE_IO (-1)
#define LIFT_TRACE_BUSY (-2)
#define LIFT_TRACE_QUEUE_FULL (-3)
#define LIFT_TRACE_QUOTA (-4)
#define LIFT_TRACE_INVALID (-5)
#define LIFT_TRACE_UNAVAILABLE (-6)
/* Atomic observations, not a transactional snapshot while producers run.
 * attempted = accepted + dropped_*; accepted = written + write_failed + queued
 * when no flush is in flight. written means full write, not durability on fsync error.
 * Control records are excluded from these record counts but included in the byte quota.
 */
typedef struct {
 uint64_t attempted,accepted,written,dropped_busy,dropped_queue,dropped_budget;
 uint64_t dropped_invalid,dropped_unavailable,write_failed,bytes_accepted,bytes_written;
 uint64_t queued,last_errno,flushes,fsync_errors,final;
} LiftTraceStatus;
/* Preopen once before workers. Dedicated binary file; never use t8-telemetry.log. */
int lift_session_trace_attach(const char *path,uint64_t tick_ns);
/* Copies opaque E3 payload. Nonblocking try-lock, fixed storage, no I/O/allocation.
 * kinds 1..0xfffffeff belong to E3; kind >= STATUS_KIND is reserved by the sink.
 * OK means queued. Gaps in sequence reflect rejected attempts; inspect status too.
 * Encode payload explicitly little-endian; E3 owns its event IDs/schema/policy.
 */
int lift_session_trace_emit(uint32_t kind,uint64_t submit,uint64_t tick_ns,const void *payload,uint32_t size);
void lift_session_trace_snapshot(LiftTraceStatus *out);
/* Sampler every 5 s. Normal call never waits for another flusher. final=1 stops
 * admission, waits for the independent writer, drains a finite cut, fsyncs and closes.
 * Final may be used before fatal abort: no backend/profile callbacks are invoked.
 * Never invoke flush under a lock needed by another writer; storage has no watchdog.
 */
int lift_session_trace_flush(uint64_t tick_ns,int final);
#ifdef __cplusplus
}
#endif
#endif
