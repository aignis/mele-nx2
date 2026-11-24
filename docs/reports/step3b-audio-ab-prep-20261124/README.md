SUPERSEDED: use ../step3b-audio-control-20261124. This13ec2d0 preparation is historical; its legacy OFF is not a one-variable control. Do not execute its old OFF/ON plan. Original source bindings refer to13ec2d0.

# Native audio A/B: built and prepared, not executed

Status PREPARED_NOT_EXECUTED_PENDING_SINK_REVIEW. Base db39412a, importing the opt-in host sink from a09e720f06f0e9ca8011ebcb34114483ba9d557e in isolated branch e1/t8-step3b-audio-ab-prep. No OFF or ON game process was launched, and run-off/run-on directories do not exist. integration/me1 remains1227c8e7;06 retains its verified SHA256. These are build/preparation results, not an audio or gameplay result.

## Fixed pair

Both variants were compiled from one shared source tree with the same466 ABI2 corpus objects, guest image, native runtime, owner/RBP observer, mock renderer, heap/Oodle, CPU0, quota4096, Tier2 OFF and1s sampling. Normalizing only the separate BUILD paths and HOST_AUDIO_PACED=0/1 makes both build commands identical. All corpus hashes are recorded; their mtimes predate the builds.

| Build | Local ELF | Bytes | SHA256 |
| --- | --- | --- | --- |
| OFF | /home/icasula/e1-step3b-audio-ab-20261124/build-off/lift-host | 300281808 | 9e86baed9634b1d48284171d62c7a18887f0748e8fe792d94d18f5a4b2ac6704 |
| ON | /home/icasula/e1-step3b-audio-ab-20261124/build-on/lift-host | 300286104 | 88849dbf1eea3067de498255b8d712af3a7df5081d9421eb968d892b89fbd02c |

Both static links and ABI checks pass with no undefined symbols. Included build logs show the final incremental observer recompilation and links; the complete final objects, commands and section comparison bind the earlier successful clean builds. Of44 common runtime objects,43 have identical allocated sections; only lift_hle_io.o differs, and ON adds lift_audio_silent.o. In particular the owner/ring/cadence observer code is identical. The sink .c/.h files are byte-identical to a09e720f and were not modified while under review. object-comparison.json, corpus-manifest.json, shared-sources.json, commands.json and manifest.json bind these checks. Allocated sections of default-disabled IO also match db39412a exactly.

## Review boundary before any run

The sink's source branch used the cooperative base with an unwrapped audio dispatcher. Paso3b has an existing io_lock around io_hle_locked. That wrapper is retained unchanged in BOTH candidates; ON therefore waits with io_lock retained, while the sink's own condition releases its own table mutex. This caller environment must be included in the pending review. No IO lock movement, synchronization fix, guest patch or production promotion was made in this preparation.

HOST_AUDIO_PACED also selects a09's validation, handle/state/time behavior and scalar return units, not just a delay. In particular legacy scalar Output returns frames and the paced sink returns frames*channels. The comparison therefore tests the full opt-in sink; any future improvement cannot by itself isolate timing as the sole cause. Observer frame accounting uses the Open configuration, never the scalar return as a frame count.

## Extra observations, common to OFF and ON

The owner word/depth, periodic per-slot seqlock state, bounded guest chain and explicit changed/busy markings from db39412a are reused. Addresses are configurable through the future run driver and environment. Ring reads are enabled only after parsing, alignment, overflow and arena bounds validation; invalid configuration is reported and never read.

| Configured location | Width | Captured raw value |
| --- | --- | --- |
| ring base0x2675aa8 +0x74 | 32 | Block count used in capacity calculation. |
| base+0x78 | 32 | Grain/block byte stride. |
| base+0x7c | 32 | Minimum/request limit used by availability. |
| base+0x84 | 32 | Write-byte cursor. |
| base+0x88 | 32 | Read-block cursor. |
| base+0x67 /+0x66 | 8 /8 | Availability enable / consumer pause gate. |
| 0x2675a98 | 32 | Current channel count. |
| Identified callback frame RBP-0x40 | 32 | Saved availability threshold, only when frame return matches configured0x5f0cd8. |

Ring values are read at both endpoints of the owner/state observation interval. Unequal endpoints mark the ring row incoherent; equal endpoints do not establish a globally atomic snapshot or exclude ABA. The callback spill is read only inside configured stack bounds and the1MiB stack containing sampled RSP; paired value and frame checks accompany it. No game memory is written.

The offline analyzer emulates the original32-bit availability arithmetic and signed comparison using only unchanged endpoints, labels the result a candidate, and retains numeric-invariant flags. The threshold derived from current channels is explicitly distinct from the captured threshold saved when the callback started. Neither is silently substituted for missing data.

## Cadence and comparison metrics

A common opt-in hook around the scalar AudioOut call records per-port counters and monotonic times. The existing IO wrapper serializes metric writers; readers use bounded seqlock snapshots and mark busy/changed records. No per-grain logging, sink instrumentation or extra synchronization lock is added. Port reopen begins a new metric epoch. Snapshots include Open frames/rate/channels/sample width, started/completed/inflight/error/drain/batch counts, normalized submitted frames, accumulated/max service time and completion-gap min/max/histogram. Buckets are <1,<4,<8,<16,<32,<100,>=100ms. Unexpected batch output is counted without inventing scalar cadence. Service time excludes waiting to enter the existing io_lock. These measure call/submission cadence, not playback or completed physical consumption.

Future primary comparison is completed flips during the first30 seconds after EACH first completed flip, marked censored if the run ends before that window. Also retain startup-to-first-flip, exact flip timestamps/gaps and full bounded-run counts; do not compare unequal raw totals as rates. Report owner/depth sample distributions and state/chain evidence, never uninterrupted hold duration from spaced samples. Cadence is normalized by the explicit configured grain (256/48000 gives5333334ns expected interval); errors, drains, unexpected batches and epoch changes invalidate a simple grain comparison.

The prepared offline comparator reports both variants, ring candidates, saved-threshold observations and cadence. It has no process-launch code and exits NOT_EXECUTED if saved run results are absent.

## Future execution definition, pending review

plan.json contains commands only. After the sink and this Paso3b adaptation are reviewed, execution order is OFF then ON in fresh separate output directories, without another QEMU in parallel. Each has90s internal budget,94s external watchdog, and stop after30s without completed flips once a first flip exists. The runner checks competing Linux QEMU processes continuously; Windows preflight must also be empty before launch. The same frozen image/corpus/source hashes and input configuration must be verified before each. No execution is authorized or performed by the build-only preparation script itself.

scripts/e1_native_audio_ab_prepare.py builds the pair only; scripts/e1_native_audio_ab_analyze.py reads future saved logs only. The existing owner analyzer remains available for detailed chain symbolization. No run command was invoked in this task.

## Preparation checks

Bounds/ring/spill/cadence host fixture PASS, including malformed/misaligned/out-of-arena addresses, threshold range, normalized256-frame accounting for both256 and2048 scalar returns, error/drain accounting and reopened-port epochs. Synthetic offline arithmetic and changed-endpoint rejection PASS. These tests are not executions of either game binary or a validation of the sink in this caller environment. Imported sink test evidence is E2's original evidence; its independent review remains separate.

PROGRESS.md records this prepared state. Raw build products and logs remain at/home/icasula/e1-step3b-audio-ab-20261124. No integration change, NRO build/replacement or FTP.
