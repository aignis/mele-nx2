# T22 native guest execution on validated 09

Base 4d323e05; donor native framework ac24d72a, merged from common 1227c8e7.
This is a runtime-only capability delta. Renderer sources, CPU corpus objects,
09 audio conversion/headroom, session telemetry and profile/bridge counters are
preserved. No changes from the 10/10b renderer/GC series are imported. No NRO is
built, deployed or promoted by this delivery.

## Runtime comparison and selected split

09 executes guest fibers on one OS executor: a synchronous HLE suspends all guest
execution. The donor native framework gives each created guest its own OS thread,
CPU context, FS/TCB, TLS quota and HLE activation stack. It adds ordered domain
locks and predicate condition waits, rather than retaining locks while yielding
or reentering guest code. The reviewed semaphore count/cancel/generation/priority
semantics from shadPS4 f952 are reused. The later wake-optimization experiment was
not selected; the chosen donor has a completed formal IME gate.

T21's verified summary in the team board recommends decoupled submit first and
conditions the two-guest-core split on effective masks, B1-B4/litmus/HLE tests and
resource/readback ownership. T22 implements the explicitly requested native guest
foundation; it does not replace the synchronous renderer with an async producer.

There is one OS owner per created guest, up to the existing 48 slots, not a new
fixed worker pool. Each native OS stack is configured at 4 MiB; guest stacks stay
at the existing 1 MiB. This reservation must be included in console memory tests.
QEMU's actual guest-entry bank runs two owners on distinct CPUs selected from the
Linux process allowed set. Its full-game diagnostic can inherit one or two host
CPUs. Neither Linux CPU IDs nor eight physical Switch 2 cores establish NRO rights.

The Switch opt-in remains **ME1_NATIVE_1CORE=1**. Default/0 stays cooperative. It
queries InfoType_CoreMask and selects the 09 lowest allowed guest bit; CP/pending
ops/audio keep the 09 service-role policy. The main native owner updates the
existing affinity snapshot and fatal guard. Empty, failed or unsupported >32-bit
process masks do not silently grant more cores. No two-guest-core Horizon option
is exposed by this cut. Actual effective masks still need console evidence.

## Integration adaptations

The donor is based on 06: merging it wholesale would remove 09 improvements. Only
its runtime/test delta was applied, with these adaptations:

- Keep lift_2c0/lift_session and audio diagnostic objects in all Switch object lists.
- Keep bridge try/wait/error counters while replacing its mutex with the ordered
  wrapper. Preserve the 09 invalidation filter/queue and videoout label clear.
- Keep all 09 S16/FLOAT formats and diagnostics. Audio device actions copy port
  metadata under IO4, then open/submit/drain after unlocking. Multi-entry Outputs
  retains ordering, first length and earlier effects before an error across chunks.
- Keep the accepted unavailable-device silent fallback. Concurrent device opens
  wait for initialization to finish; no premature running state is published.
- Keep the guest role snapshot in native mode and use the same core as 09 instead
  of whichever core happened to perform initialization.
- Link the actual affinity provider in reused banks. Add a two-CPU progress
  witness and run the existing primitive-wait bank under AArch64/QEMU as well.

## Verification and reproduction

Run from the task worktree, with fresh output directories:

```sh
python3 -B tests/native_guest/run.py out/t22/native-contract
python3 -B tests/native_waits/run.py out/t22/waits --aarch64
python3 -B tests/native_guest/run_sema.py out/t22/sema
python3 -B tests/native_guest/run_sema.py out/t22/tsan --tsan
python3 -B tests/lift_sync/run.py out/t22/sync --wait-free
python3 -B tests/service_locks/run.py out/t22/services --wait-free
python3 -B tests/hle_reentry/run.py out/t22/reentry <import-tables>
bash tests/arm64/indirect/run_cache.sh
bash tests/e2_audio/run.sh
bash tests/e1_audio_diag/run.sh
python3 -B tests/native_guest/run_09_policy.py out/t22/policy
python3 -B scripts/t22_native_audit.py "$PWD" out/t22/sdk
python3 -B tests/native_guest/audit_sema_switch.py "$PWD" out/t22/sema-sdk
```

Three actual AArch64 guest-entry runs pass with CPUs 0/1 and at least 10,000
mutually observed progress steps each, distinct CPU/FS/TLS contexts, depth-3
callbacks, full-width joins, detached lifecycles and double-join/reuse controls.
The real semaphore/mutex/cond/eventflag/equeue/join bank passes three times under
QEMU; 21 semaphore cases include the cooperative path. Three TSAN semaphore/
priority runs report zero races (not whole-game race freedom). Domain-lock and
callback banks pass, including retained-lock/mailbox/context negative controls.
Production indirect dispatch passes stats off/on with independent TLS quota.
Audio conversion, worker, unlocked sink, diagnostic reader and failure/rebuffer/
concurrent-open controls pass. All 26 SDK composition objects and the separate
Switch libc-shim audit have zero forbidden ISA/MRS TPIDR_EL0 observations.

The actual native Switch policy block matches the real 09 role provider under
mock masks 7/5/64/1, including an initially different current core. The donor policy
fails that comparison as expected. Compile-only changes made during the game
control (an unused audio helper guard and Switch-only affinity code) leave the
host objects byte-identical after stripping debug; both equivalence proofs are
included. No changed host execution code is inferred from an older ELF.

## Full guest boot and handoff to E2

The existing ext4 bank prepares the same 466 corpus objects and image as 09:

```sh
python3 -B scripts/e2_t8b_gate_prepare.py <09-ext4-bank> <native-ext4-bank>
```

For the native host binary, rebuild in a fresh directory with VC_MOCK=1,
HOST_AUDIO_PACED=1 and LIFT_SYNC_CHECKS in EXTRA_CFLAGS; retain OODLE=1, HEAP=1,
IO_HLE=1, quota=4096 and the standard bench-only periodic Cross substitution.
The paced sink represents blocking audio calls; it produces no audible output.
The full commands and source hashes accompany the game results. Run serially:

```sh
python3 -B scripts/t22_native_game_gate.py --binary <ELF> --image <image> \
  --output <one-core-run> --cores 1
python3 -B scripts/t22_native_game_gate.py --binary <same-ELF> --image <same-image> \
  --output <two-core-run> --cores 2
```

The gate requires IME opening, first flip after endstatus=0, multiple native guest
launches, periodic input, controller exit 124, no error markers and no other QEMU.
Both full-game runs PASS: one CPU opens IME at 1219.1 s and completes at
1223.7 s; two CPUs open at 508.5 s and complete at 513.5 s. Each launches 31
guest owners and reaches the first flip after IME endstatus=0, with 17 periodic
Cross presses, controller exit 124, zero error markers and no concurrent QEMU.
The binary/image hashes match and all 466 corpus objects match 09 byte for byte.
Results, IME excerpts and compressed full logs are included as game-one-core /
game-two-core artifacts. The native two-CPU run began only after T24 released
QEMU. The raw ext4 bank is /home/icasula/e1-t22-native-gate. Both use a synchronous VC mock and no NVK or
Horizon. Boot times and simulated flips are not a menu FPS comparison against 09.

E2 can integrate this isolated delta onto 4d323e05 and use fresh object directories
for default/opt-in builds. Preserve 09 graphics, audio, heap and input options and
perform the exact ELF/NRO TLS/ABI/ISA gates on the composed artifact. Before any
multicore Horizon activation, close T21's effective-mask and B1-B4/ARM-litmus
prerequisites plus guest-write/readback, label, saturation and teardown ownership
checks: native guest owners may execute while another owner is inside HLE, even
when sharing one physical core. The PC mock cannot certify those GPU races.

Console validation remains pending: collect effective role masks and stack/heap
cost, compare the same shortest menu workload against 09, and use frame times and
sustained 30-60 FPS as #628 requires. The narrative card is for consolidation or
changes affecting that path; this delivery claims no console FPS improvement.
