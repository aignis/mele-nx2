# Single native owner probe: slot17 retains the Bink mutex while servicing audio

One diagnostic game run on 5dba0ea (production remains28bff63e). The previously missing guest ownership edge is now identified: slot15 waits for the Bink recursive mutex while slot17 is its repeatedly sampled owner. Slot17 is executing the audio-service callback0x5ead10 from worker0x5f0b20. Its next logical dependency is that callback returning after the audio availability loop falls below its threshold, before the release site0x5f0ce8. This does not establish why that audio predicate remains true, an uninterrupted30-second hold, or a permanent deadlock.

## Bound and observed result

| Result | Measurement |
| --- | --- |
| Attempts | Exactly1; no retry or second game run. |
| Driver bound | Internal175s, independent watchdog179s; stop after30s without completed flips. |
| Observed wall duration | 43.380471489s, normal diagnostic exit124, no forced kill. |
| Flips | 3 completed by slot15; last13.151469s at mono275480189952ns. |
| Stop graph | 43.184785s; FLIP_STALL_30S, gap30.033316s. |
| Native starts | 20; slots reused during initialization, not20 simultaneous workers. |
| Conflicts/errors | No competing QEMU detected; all recorded fault/PM4/mock violation counters0. |

Windows preflight also found no QEMU. The Linux driver checks all QEMU process names at launch and during execution. This is a diagnostic stop, not a formal game gate PASS or an IME result. Different instrumentation and scheduling mean its3 flips must not be treated as a performance/regression comparison with the previous15-flip run.

## Repeated ownership and guest chain

43 owner-memory samples were recorded. The30 after the final flip span elapsed13.984414439s through42.984328413s. Every one reads word0=word1=0x8000000000000012 at guest0x2675e20 and depth0=depth1=1 at0x2675e28. Masking bit63 gives self handle0x12; the actual HLE mapping (slot+1) identifies slot17. The high bit is a waiter marker, not part of the owner identity. Recorded slot17 TID520 agrees with the owner-directed captures. Each owner-memory row brackets a separate per-slot state traversal with begin/end monotonic timestamps; equality is only an endpoint check.

All30 owner-directed captures after the final flip also have equal ownership/depth endpoints. Fourteen use a validated per-thread HLE entry record with the added guest RBP;16 are explicitly labeled guest_register_candidate and are not needed for the ownership/callback conclusion. The14 HLE-based chains all contain return0x5f0cd8 and0x60b73d; their paired frame reads agree. Eleven also contain0x5eb41c, and three0x5eb425. Normal terminal zero frames are recorded as non-code and stop the bounded walk.

| Captured return | Count among14 HLE-based captures | Resolved operation |
| --- | --- | --- |
| 0x5eb9a9 | 5 | MutexLock inside audio write-pointer update0x5eb990. |
| 0x5eb9e2 | 6 | MutexUnlock inside the same update. |
| 0x5eb872 | 3 | MutexUnlock inside audio availability query0x5eb810. |
| Caller0x5eb41c /0x5eb425 | 11 /3 | Audio callback0x5ead10 has called update / queried availability. |
| Caller0x5f0cd8 | 14 | Return from worker0x5f0cd5's indirect audio callback, inside the global Bink critical section. |
| Caller0x60b73d | 14 | Generic thread trampoline0x60b6d0 called worker0x5f0b20. |

Thus the owner chain is0x60b6d0 ->0x5f0b20 ->0x5ead10 ->audio update/availability helpers, not merely the generic entry function shared by other Bink workers. See owner-captures.json for timestamps, source labels, exact host PCs/LRs and symbolization; source disassembly is retained in audio-worker-callchain.asm and callback-tail.asm. The header alone does not treat a C/assembly helper PC as proof that live registers hold a complete guest context.

## Following dependency, resolved in code

Worker0x5f0b20 tries to acquire outer mutex wrapper0x2675e08 at0x5f0cc8. On success it calls its callback through[rbp-0x30] at0x5f0cd5. The observed return0x5f0cd8 locates slot17 within that callback invocation. The following normal initialized-path release is0x5f0ce8 ->0x60b830, which eventually zeroes0x2675e20 and broadcasts0x2675e18 if the final recursion depth carries the waiter marker. The prior offline note identifies that release mechanism.

Inside callback0x5ead10,0x5ead6b computes and saves threshold0xd500 * *(uint32_t*)0x2675a98 (channel count). It queries availability via function pointer0x2675ab8 at0x5ead7c; if signed availability is less than threshold it returns. Otherwise it mixes/converts audio. At0x5eb416 it calls the write update through0x2675ae0, re-queries availability at0x5eb41f, and at0x5eb428 branches back to0x5eada0 while the signed result remains at least the saved threshold. Release by the worker cannot follow until this callback returns. These are static control-flow dependencies crossed with the repeated dynamic return chain, not timing-based guesses.

Constructor0x5eb4f0 assigns method+0x10 to0x5eb810 (availability),+0x30 to0x5eb960 (obtain write pointer), and+0x38 to0x5eb990 (commit/update); the instance base is0x2675aa8. The availability method uses shared ring fields+0x74,+0x78,+0x84,+0x88 and+0x7c under HLE mutex instance+0xa0=0x2675b48. The write update modifies+0x84 with wrap/memmove. Consumer slot16 enters0x5eba90, reads these ring indices, calls sceAudioOutOutput at0x5ebb1e when data is available, advances+0x88 at0x5ebb4b, or sleeps500us at0x5ebb00. audio-method-constructor.asm, audio-availability.asm and audio-consumer.asm retain these references.

We did not sample the ring indices, runtime channel count, callback's saved threshold or availability return values. Therefore the exact numeric reason for continued looping (buffer arithmetic, producer/consumer pacing, or another condition) remains unproved. No audio/synchronization fix is proposed or applied by this probe. Short-lived contention can occur, but the observed changes among lock/update/unlock/availability code do not support a single permanently parked inner mutex as the explanation.

## Slot states and coherence limits

At the final graph, slot15 is again in CondWait return0x60ba6d, condition0x2675e18 sequence0/0, with associated HLE mutex0x2675e10 free. This agrees with a separate guest recursive owner at0x2675e20: HLE mutex availability does not mean guest ownership is free. Slot17 is in an audio availability MutexUnlock return0x5eb872; its associated HLE mutex0x2675b48 is sampled free. Slot16 is in Usleep(500), return0x5ebb05. Periodic OWNER_SLOT records include all published slots' phases, HLE arguments, RSP/RBP, sequence and entry timestamps; final WG_STATE records retain runtime state/generation. Runtime state2 alone is not proof of OS execution.

Two per-slot seqlock reads (both main, one during the final pause) were busy and explicitly marked coherent=0/reason=record_busy; analysis excludes them. No additional slot timestamp/sequence inconsistencies were detected. All30 post-flip memory endpoint checks agree, but ABA, owner release/reacquisition between samples and other unobserved transitions remain possible. Neither per-slot records, individual paired frame reads nor owner endpoints constitute a globally atomic snapshot. Sampling and logging can change scheduling. This identifies the recurring owner/dependency in this run; it does not retrospectively prove identical events throughout the previous run.

## Implementation, checks and reproduction

LIFT_OWNER_PROBE plus LIFT_WAIT_GRAPH are host-only opt-ins. ME1_OWNER_WORD, ME1_OWNER_DEPTH, ME1_OWNER_STACK_LO/HI and ME1_OWNER_CODE_LO/HI configure addresses; the run driver exposes them as CLI options. Invalid parsing, alignment, overflow and arena bounds reject configuration before any read. The ordinary host arena is a contiguous readable/writable mapping. Stack walks additionally stay within the1MiB guest stack containing the sampled RSP, require aligned monotonic frame pointers and valid configured return range, check each frame pair twice, and stop at16 frames. No guest word is written by the observer.

Only the diagnostic record adds/restores RBP and diagnostic budget reporting is corrected; synchronization algorithms are unchanged. The observed HLE RBP comes from original argument block[6]. The host main include/hooks are generated in an isolated overlay, not applied to default host/main.c. owner_probe.h becomes no-op macros without its flag; Switch builds exclude it. The preparation script forces rebuilding all five objects embedding changed diagnostic records;39 other runtime objects are byte-identical and all466 guest corpus objects are the baseline inputs. Source/binary/object bindings are in source-manifest.json.

Validation: bounds/chain contract PASS (including malformed, unaligned and overflow addresses), nested RBP record/restore PASS, existing native TLS/semaphore/mutex/cond/eventflag/equeue/join contract3/3 PASS. Allocated sections of default-disabled main and lift_sync are independently identical to the baseline. Build succeeded before the one game run. Integration/me1 remains1227c8e7;06 remains179589176 bytes with SHA2564ec94f9ccc3a1a210d64ddec35a98941a37a6589cfc98945fc02118f413354ef. No NRO build or FTP.

Preparation: scripts/e1_owner_probe_prepare.py --baseline /home/icasula/e1-step3b-waitgraph --output /home/icasula/e1-step3b-owner-20261124. Exact build/run commands are retained. scripts/e1_owner_probe_analyze.py RUN is offline-only and reproduces the summaries. Raw artifacts remain at/home/icasula/e1-step3b-owner-20261124; compressed complete log is included. Do not rerun the game to reproduce analysis: use the saved log.
