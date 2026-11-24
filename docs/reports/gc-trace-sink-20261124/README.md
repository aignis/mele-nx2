# Binary trace sink verification, 2026-11-24

Sink delivery over the focused init correction; no E3 tree/hook/selector or candidate artifact is changed. Interface and complete framing/loss semantics are in CONTRACT.md.

Reproduce in fresh output directories:

```
python3 scripts/test_gc_trace_sink.py out/gc-trace-sink-20261124-final
python3 scripts/test_gc_trace_switch.py out/gc-trace-sink-switch-20261124
python3 tools/read_gc_trace.py docs/reports/gc-trace-sink-20261124/transport-fixture.bin
```

Host O2 and ASan/UBSan PASS: consecutive data/control flushes and text profile samples after startup, binary roundtrip through Python struct/CRC, queue exhaustion and held queue-lock loss, real 8-producer contention (40,000 attempts), open/write/fsync errors persisted to partial, EINTR/short writes completed, write-stalled consumer while producer advances, final waiting for active writer, duplicate final/no reopen, CRC/truncation negative controls. Production diagnostic flag LIFT_TRACE_FULL=0 is explicitly preserved; the queue-full result has a distinct name.

The full 64 MiB budget is tested with production constants in O2: 16,190 accepted/written records, 67,102,752 bytes on disk, one close, final status decodable. Queue-full retries used solely by the quota test are explicitly counted as rejected attempts; no hidden sink retry exists. Normal sample payload is only a transport fixture, four Q words per record, not an E3 event/schema or GC-calibration result.

Existing profile/audio quota, absent destination, write fault, truncation, integration and source ordering regressions PASS. Text telemetry stays ASCII-readable with RUN_BEGIN, later valid profile frames, trace loss summaries and RUN_END. No t8-upstream.log is opened by the fixture or sink. Error fixtures preserve the independently serialized partial records. Binary and text outputs remain distinct.

Five affected/include-consuming runtime objects compile devkitA64 O2 with soft TLS and no outline atomics. C sink exports occur exactly once in lift_session.o. ISA audit has zero MRS TPIDR_EL0 and zero other listed forbidden instruction occurrences. Commands, sizes, source/object/evidence hashes and representative logs are archived. No NRO or renderer library is linked; no GPU/console run is claimed.

E3's per-submit schema/units/age/DMA contract is still pending; point 5 selection series remain unavailable until that interface is supplied. This sink exposes transport only, and does not duplicate victim selection. Independent review and final composition remain required.
