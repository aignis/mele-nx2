# 5b binary sink interface for E3, version 1

Public C/C++ header: `runtime/switch/source/lift_trace_sink.h`. Backend overlay generation copies it into the include root. Definitions live exactly once in lift_session.o (the existing session sink owner). E3 owns all event hooks, event kind IDs, payload schemas and victim selection; no selector is added here.

```
int lift_session_trace_emit(uint32_t kind, uint64_t submit, uint64_t tick_ns,
                           const void *payload, uint32_t size);
void lift_session_trace_snapshot(LiftTraceStatus *out);
int lift_session_trace_flush(uint64_t tick_ns, int final);
```

The runtime preopens `sdmc:/me1/t8-gc-trace.bin` once before workers. It is distinct from spdlog's t8-upstream.log, text t8-telemetry.log, fatal and partial descriptors. Every session starts with a durable binary identity header. Files append complete sessions; the parser supports multiple sessions. A prior corrupt/truncated session is not silently skipped.

emit copies opaque bytes into a fixed 256-slot queue, max payload 4096 bytes. No I/O, allocation, backend callback, blocking lock or retry is performed by the producer. One try-lock protects the bounded copy. The 1,061,888-byte queue resides in BSS. It does not hold a renderer resource alive. The caller must provide stable payload bytes for the duration of the call and encode its schema explicitly little-endian. Kind IDs 1..0xfffffeff belong to E3; higher IDs are sink control. No automatic event retry is performed.

Returns: 1 accepted into RAM, -2 queue-lock busy, -3 queue full (LIFT_TRACE_QUEUE_FULL), -4 byte quota, -5 invalid kind/size/pointer, -6 not open/closing/failed. -1 is a flush I/O error. Accepted does not certify durability. Event sequence is an attempt ticket, unique but potentially reordered across competing producers; file order is queue acceptance order. E3 must define its ordering/submit semantics for the replay.

Budget is **64 MiB per process session**, including identity, frame headers and control records. 4096 bytes are reserved for the terminal status. Audio's 1 MiB and profile's 256 KiB/16 KiB final reserve are independent. Payload bytes and frame headers are reserved at enqueue time, so queued/in-flight records cannot overshoot the limit. Normal status records consume the ordinary quota; if no space remains their emission is skipped and terminal status still fits.

Every 5 seconds, before the diagnostic filter, the sampler drains at most 256 records through full write and fsync, with queue locks released during CRC/I/O. The explicit final path after bridge_stop invokes final flush before profile final/RUN_END; session_end is also an idempotent fallback. final=1 closes admission, waits for the independent writer, drains the finite queue, writes terminal status, fsyncs and closes exactly once. A normal concurrent flush returns BUSY. No reopening occurs.

For the OOM hook: enqueue the OOM record, then call `lift_session_trace_flush(tick_ns,1)` before abort if an authoritative tail is required. This consumer invokes no backend/profile callbacks and never needs the event producer's renderer locks. Do not call it while retaining the internal queue lock (emit has already released it on return) or any lock needed by a competing writer. Storage I/O has no watchdog. Ordinary hooks only enqueue; they must not flush each event.

## Loss accounting

Atomic status fields: attempted, accepted, written, dropped_busy, dropped_queue, dropped_budget, dropped_invalid, dropped_unavailable, write_failed, bytes_accepted, bytes_written, queued, last_errno, flushes, fsync_errors, final. Records rejected by emit count once by reason. Accepted records discarded after a write failure count separately as write_failed, without counting as a second rejected attempt. Complete writes increment written; fsync failure means durability is uncertain even if bytes are readable. Control frames are excluded from event record counts but included in the byte budget.

At quiescence with no flush in flight:

- attempted = accepted + all dropped_*;
- accepted = written + write_failed + queued.

Concurrent snapshots are individual atomic observations, not a transactional cut. Intermediate status frames can race producers; the terminal frame is the complete closed-admission cut for all admitted events. Late attempts after terminal close are unavailable and cannot be retroactively included in an already persisted footer; hooks must finish before normal close.

Failures open/write/fsync/close become sticky last_errno and TRACE_ERROR in the existing sole serialized partial descriptor. Text SAMPLER lines expose trace totals, drops, queued record count (trace_queued), errno and fsync errors. Neither binary bytes nor opaque payloads enter the text log. Hard process failure between flushes can lose the outstanding tail and its newest RAM loss counts. Missing terminal status is explicitly incomplete; do not claim a lossless calibrated trace. Exact OOM calibration requires the fatal checkpoint above, status without losses/errors, and the E3 schema/policy.

## Binary envelope, all little-endian

File header is 128 bytes, Python `struct.Struct('<8sII32s32sQQII20sI')`: magic LIFT5B01, version 1, header size 128, ASCII build[32], ASCII run[32], monotonic tick_ns, budget bytes, max payload, queue slots, 20 zero reserved bytes, CRC32 of the first 124 bytes.

Each frame is a 48-byte header `struct.Struct('<IHHIIQQQII')`, then payload bytes: magic 0x35425254, version 1, header size 48, kind, payload length, attempt sequence, caller submit, monotonic tick_ns, CRC32, zero flags. CRC32 covers header bytes 0..39 followed by payload. E3 can use fixed-size payload structs per event kind; the envelope accepts any payload <=4096.

Status kind 0xffffff00 has sequence=submit=0, payload `<16Q` containing the status fields in the order above. final=1 is terminal. It uses the same CRC and identity context as events.

Reader: `python3 tools/read_gc_trace.py trace.bin`. Import `iter_trace` for decoded envelope dictionaries and raw payload bytes. It rejects bad header, CRC, duplicate event tickets, truncation and missing terminal status. --allow-incomplete permits a missing footer for diagnosis; it does not suppress corruption or certify calibration. This is a transport reader, not the policy simulator assigned to E1.
