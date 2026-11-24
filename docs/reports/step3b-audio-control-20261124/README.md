# Corrected native audio control: same sink ELF, instant versus paced

PREPARED_NOT_EXECUTED_PENDING_CLOSING_REVIEW. This supersedes13ec2d0's legacy-versus-sink plan. No ME1 process was launched. The causal comparison now uses one identical ELF for both modes; the only launch-setting difference is ME1_HOST_AUDIO_BACKPRESSURE=0/1 (plus the output-log directory). Legacy OFF is a separate reference and is not the causal control.

## Audio lock boundary

In native sink builds, me1_io_hle recognizes AudioOut before the legacy locked dispatcher, copies g_strict while holding io_lock, releases it, and only then calls the sink. Pad/user/IME and the legacy OFF path retain the existing IO locking. Sink reset likewise runs after the IO state reset releases io_lock. Strictness setters and the brief snapshot share the same IO lock; the sink uses only its captured value.

The sink asserts lift_sync_assert_unlocked both at entry/reset and immediately before wait_deadline. LIFT_SYNC_CHECKS is enabled for BOTH prepared builds and propagated into generated HLE as well as runtime objects. The linked sink object references lift_sync_depth and abort; the final ELF defines the TLS depth. Thus this preparation's assertion is effective, not a disabled macro. Its own pthread table mutex is deliberately outside Lift runtime-lock tracking and is released by condition waiting.

The old observation that a09e720f's caller would retain IO4 across the wait is resolved in this native adaptation. No additional scheduling or guest synchronization algorithm changes were made.

## One contract and one executable

The same sink implementation handles both modes. First initialization reads ME1_HOST_AUDIO_BACKPRESSURE even when the game does not call reset; reset also re-reads the immutable run configuration. Only valid0/1 values are accepted. Mode1 assigns the original rounded grain duration; mode0 assigns zero consumption delay. Both modes retain the same pending-block state machine, validation order, port generations, pointer bounds, batch behavior and return code paths. No alternate legacy-return function is selected by this variable.

For example a256-frame8-channel scalar output returns2048 in BOTH modes; mono returns256 and stereo512. Batch returns frames, NULL drain returns0 and errors use the same constants. Consumption timestamps and race outcomes may naturally differ because consumption happens at different times; the API contract and validation code do not change. The common contract transcript is byte-identical. This tests backpressure alone rather than confounding it with legacy return units/validation differences.

| Role | Path | Bytes | SHA256 |
| --- | --- | --- | --- |
| BOTH causal modes | /home/icasula/e1-step3b-audio-control-20261124/build-sink/lift-host | 300340928 | 0554ee32646096415ae19814e91d10497327f5db0bf67c75d2fede71e61b65e3 |
| Separate rebuilt legacy reference | /home/icasula/e1-step3b-audio-control-20261124/build-legacy/lift-host | 300324624 | d5128249aa95a7cc918469335562522ad2ca79bc1a9125ef307ff5157e9b41d6 |

The previous13ec2d0 OFF ELF remains untouched at/home/icasula/e1-step3b-audio-ab-20261124/build-off/lift-host, SHA2569e86baed9634b1d48284171d62c7a18887f0748e8fe792d94d18f5a4b2ac6704. Its report is marked superseded/reference-only. Neither legacy ELF appears among the new causal run commands. The current runner requires an explicit backpressure mode for sink binaries and checks the runtime-lock diagnostic is linked, preventing accidental use of the old sink command as the new control.

## Contract results

| Check | Result |
| --- | --- |
| Full sink fixture in instant and paced | PASS; exact same common API transcript. |
| Bootstrap without calling reset | PASS in both modes; environment mode is honored on first API initialization. |
| Formats0..7, units, invalid size/rate/format/pointer, NULL drains, capacity and duplicate batches | PASS. |
| Simulated monotonic pending-grain timing / actual CLOCK_MONOTONIC wait | PASS; paced second output waits, instant does not. |
| Strict setter reentered from the wait hook | PASS; IO lock is not retained. |
| Close/reopen and reset/reopen during a released wait | PASS; old generation returns NOT_OPENED. |
| Direct sink entry with runtime IO lock held | Expected SIGABRT in BOTH modes; children reaped, core dumps disabled. |
| Existing legacy IO | 402 checks,0 failures. |
| Native TLS/semaphore/mutex/cond/eventflag/equeue/join | 3/3 PASS with graph and lock checks. |
| Owner/ring/spill/cadence and offline arithmetic fixtures | PASS. |
| Legacy default source without optional sink/observer | Allocated sections, including NOBITS sizes, identical to13ec2d0. |

These are native host contract executables, not ME1 runs. Sink fixture scripts compile once and execute that same test binary with the two environment values. The timing-dependent close/reset tests deliberately exercise the paced wait; they are not asserted as identical scheduling outcomes in an instantaneous mode.

## Objects and frozen inputs

Both causal commands point to the exact same ELF, so all runtime and guest code is identical. The separate legacy-reference versus sink comparison also stays bounded:43/44 common runtime objects have identical allocated sections and NOBITS sizes; only lift_hle_io.o differs and the sink adds lift_audio_silent.o. Both links pass ABI checking and nm-u is empty. The466 guest corpus objects are pinned by hashes, and the shared source tree and guest image are bound in manifests. Runtime and generated HLE use the same lock-check setting in both builds. Commands are compared after normalizing only the two build output paths and implementation-selection flag; this legacy comparison is not used for causal inference.

Owner, ring, saved-threshold and cadence observation is common. Because sink calls can now proceed outside IO4, metric writers use a nonwaiting per-record try gate; collisions drop telemetry and increment an explicit dropped counter. They never hold the gate across the sink call or condition wait. Readers retain seqlock busy/changed markings. Any telemetry drops invalidate grain-cadence comparison. No observer lock is added to the program's wait dependency.

## Future plan, not executed

plan.json contains only two causal commands: instant and paced, each using build-sink/lift-host. Apart from log output paths they differ solely in --audio-backpressure0/1, which sets the environment variable. The read-only verifier checks command equality and ELF hash. The future offline comparator refuses different ELF/image hashes or other command-setting differences.

Run limits remain90s internal,94s watchdog, or30s without a completed flip after the first. Future execution must be sequential with no other QEMU and remains pending review of this closure. Primary comparison is the first30s after the first completed flip, marked censored if unavailable. Collect exact flip times/gaps, paired ownership/depth and slot/chain observations, paired ring fields and callback threshold, and per-open normalized cadence/service/gap counters. Sample equality is not a globally atomic snapshot or proof of continuous ownership. Cadence measures submission/call timing, not audible playback.

No run-instant, run-paced or run-legacy directory exists. The preparation/verifier scripts never launch a guest. integration/me1 and06 were not modified;06 still hashes4ec94f9ccc3a1a210d64ddec35a98941a37a6589cfc98945fc02118f413354ef. No NRO or FTP. Raw evidence is/home/icasula/e1-step3b-audio-control-20261124; test products are/home/icasula/e1-step3b-audio-control-tests. PROGRESS.md records the corrected pending-review state.
