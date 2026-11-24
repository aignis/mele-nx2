# Native 1-core composition (opt-in) on integration/me1 — first cut, 2026-11-24

STATUS: PREPARED FOR TWO REVIEWS. Not published on integration/me1; no NRO built; no ME1 game run.

Branch `e1/t8-native-1core-compose`, base `origin/integration/me1` 1227c8e7 (06 candidate), merge of
`origin/e1/t8-step3b-audio-ab-prep` 5481c03d (Steps 1-2 ordered locks, Step 3a TLS scheduler state and
predicate waits, Step 3b native workers/PM4 pump, shadPS4 f952 semaphore semantics f8dce651 #523,
same-sink audio control, wait-graph diagnostics with configurable limits, paced progress gate #532).

## Default and opt-in

- Default stays cooperative fibers: native mode only with `ME1_NATIVE_THREADS=1` (host/QEMU) or a Switch
  build with `ME1_NATIVE_1CORE=1` (Makefile.runtime-lift -> `-DLIFT_NATIVE_1CORE`), since an NRO has no
  launch environment. `tests/e2_audio/native_1core_config.sh`: default/0 -> no flag, 1 -> flag (PASS).
- devkitA64 objects default vs opt-in (strip-debug identity): only `lift_threads.o` differs; the other
  12 audited objects are identical.

## Adaptations made in this composition (beyond the merge)

1. Merge conflicts: `lift_videoout.c` keeps the native unlocked flip sequence (frame address captured
   under the VO lock, now bounded by `VO_BUFFERS` as on integration) and the #491 VideoCore label clear
   `label_set(index,0)` right after the render flip, done under a short VO lock (vo.labels read) and
   released before equeue. `lift_hle_io.c` includes both ME1_AUDIO (Switch) and host owner-probe/sink.
   PROGRESS.md: union of both sides.
2. Real Switch audio outside IO4: with `ME1_AUDIO`, `audio_call` only validates and records device work
   (open/submit/drain, with a copy of len/channels/volume) while io_lock is held; `me1_io_hle` releases
   io_lock, asserts no runtime lock (`lift_sync_assert_unlocked`) and then runs the sink, which may wait
   for ring space/playback. Outputs is processed in 16-entry chunks (lock/record/unlock/run), preserving
   entry order, first-entry length, NULL=drain, and "earlier entries keep effect before an error".
   The locked dispatcher aborts if an AudioOut call ever reaches it in ME1_AUDIO builds.
   New contract `tests/e2_audio/test_hle_unlocked.c` (in run.sh): sink asserts depth 0 and re-enters
   `me1_io_set_strict` (takes io_lock) from inside the sink; 40-entry Outputs, error at entry 20, NULL
   drain, close. PASS. Negative control (sink moved inside io_lock): aborts (rc 134).
3. Indirect dispatch cache quota to TLS: `runtime/bare/dispatch_guest.S` CACHE_FAST read
   `lift_quota_left` with adrp/lo12 (non-TLS); in the native tree it is `_Thread_local`, so the link
   failed (TLS reference mismatch). Now the same local-exec sequence as `lift_spin_yield.S`
   (Switch: `tpidrro_el0` -> [x+0x1f8]; host: `tpidr_el0`) + `tprel_hi12/lo12_nc`. Contract
   `tests/arm64/indirect/cache_contract.c` now defines the quota TLS and checks that a hit on a second
   (joined) thread consumes only that thread's quota: INDIRECT_CACHE_TLS_QUOTA_PASS (stats 0/1).
4. One core via InfoType_CoreMask: Switch native init reads the process CoreMask, chooses the main
   thread's current processor if allowed (else lowest allowed core), and sets the native mask to that
   single bit. Existing launch/main code (priority 0x2C, `threadCreate(pref)` +
   `svcSetThreadCoreMask(pref,mask)`) therefore pins every guest OS thread and the native main thread
   to one core; multicore is not enabled. Log: `LIFT_NATIVE_POLICY enabled=1 cores=1 core=N ...`.

## Attribution

Semaphore semantics adapted from shadPS4 f952 (GPL-2.0-or-later), already credited in
`lift_threads.c` (~l.481) and `libc_shims.c` (~l.2302). Audio downmix from shadPS4 sdl_audio_out.cpp
(credited in lift_audio_sw2.c). Native scheduling policy per #477 (Horizon/FEX/Box64 guidance).

## Verification (all host/QEMU contract binaries or devkitA64 objects; no ME1 run)

| Suite | Result |
|---|---|
| tests/e2_audio/run.sh (core, HLE, unlocked sink, config, worker x3) | PASS |
| tests/e2_audio/native_1core_config.sh | PASS |
| tests/arm64/indirect/run_cache.sh (stats 0/1, TLS quota) | PASS |
| tests/lift_sync/run.py --wait-free ; compile_switch.py | PASS ; PASS |
| tests/native_guest/run.py ; run_sema.py (TSAN 0 races) ; audit_sema_switch.py | PASS ; PASS ; PASS |
| tests/native_waits/run.py | NATIVE_TLS_SEMA_MUTEX_COND_EVF_EQ_JOIN_PASS |
| tests/service_locks/run.py --wait-free ; compile_switch.py | PASS ; PASS |
| tests/spin_yield/run_contract.py | PASS (negative cases FAIL as designed) |
| tests/hle_reentry/run.py | PASS (positive failures=0; negatives fail as designed) |
| tests/e2_videocore_bridge run_requirements / test_link_flags / videoout | PASS |
| tests/e2_videocore_bridge fast, queue, pairs | FAIL, PRE-EXISTING: same abort on integration/me1 1227c8e7 and on 5481c03d |
| tests/arm64/indirect run.py, run_memory.py, run_shim.py (Windows, clang 'C:/Program Files/LLVM', qemu-system-aarch64, clean worktree at bcfac470) | PASS / PASS / PASS (see below) |
| devkitA64 audit, 13 objects x 2 configs (ME1_AUDIO, videocore, -mtp=soft) | PASS: 0 MRS TPIDR_EL0, 0 forbidden ISA, 0 non-TLS quota refs |
| Host lift-host link (composed tree, IO_HLE/HEAP/OODLE/VC_MOCK/paced sink, LIFT_SYNC_CHECKS) | links, `nm -u` empty, SHA256 b25a7bf4... |

Raw evidence: /home/icasula/e1-native-compose-evidence (logs, o-* outputs, o-devkita64-audit2/manifest.json).

## Review checklist (two independent reviews requested)

- Creation: `me1_thread_create` (lift_threads.c ~391), `me1_thread_launch` (~685: reserve -> publish
  handle -> OS thread, pref core, one-bit mask, start; cleanup on failure).
- Entry: `native_entry_body` (~666), `me1_threads_bind_current` (~203), TLS init of quota/preemptive
  mode/spin budget per OS thread; `me1_native_main_start` (~785) for the main thread.
- TLS: `lift_thread_state.h`; asm users `lift_spin_yield.S`, `dispatch_guest.S` (new); C users
  through `__aarch64_read_tp` with -mtp=soft (140 TLSLE relocs in lift_threads.o, 0 MRS TPIDR_EL0).
- Callbacks: C->guest callbacks and HLE reentry (tests/hle_reentry), audio sink outside IO4 (above).
- Join/detach: `native_join_result` (~232-257, generation check, threadWaitForExit+threadClose),
  `me1_thread_detach` (~443), `native_reap_detached` (~712) on create.
- Stacks: OS stack `NATIVE_STACK_SIZE` 4 MiB per guest thread; guest stack from the guest allocator.

## Open points / blockers

- Audio worker thread (`lift_audio_sw2.c`, core -2 = process default) and other host service threads
  are not pinned; on one guest core they may share it. Decide whether to pin them elsewhere.
- Indirect cache table is shared across threads; each entry is written with one 16-byte aligned `stp`
  and read with one `ldp`. Correction (review #1): #442/#478 only showed unaligned `ldapr/stlr`
  executing without an alignment fault; they did NOT measure single-copy atomicity of 16-byte pairs,
  and ID_AA64MMFR2_EL1.AT was not read. With FEAT_LSE2 and Normal cacheable memory Arm guarantees
  the pair is single-copy atomic inside an aligned 16-byte block, but that is unproven on this
  hardware. This composition does not depend on it: all guest executors are pinned to one core, so
  no two guest writers run simultaneously on different cores, and the audio worker never touches the
  cache. LSE2 pair atomicity must be established before enabling guest executors on more cores.
- No QEMU gate of the composed tree yet (first cut excludes it); a paced 1-core gate to IME is the next
  step before any NRO. Native mode was ~2x slower to IME than cooperative (#532).
- Pre-existing failing bridge tests (fast/queue/pairs) should be updated separately.

## Windows indirect fixtures (2026-11-24, clean detached worktree of bcfac470)

Commands (from the worktree, output outside the shared root):
`python tests/arm64/indirect/run.py --out <out>/run`, `python tests/arm64/indirect/run_memory.py --out <out>/run_memory`,
`python tests/arm64/indirect/run_shim.py --out <out>/run_shim`.

- run.py: PASS (observed bridge hangs after first return as designed; reference 7 bridge cases PASS).
- run_memory.py: PASS (mmu-off, normal, device-alias).
- run_shim.py: PASS (observed shim negatives fail as designed; reference PASS).

Scope: these bare-metal fixtures use their own observed/reference bridge copies and never assemble
`runtime/bare/dispatch_guest.S` with `LIFT_INDIRECT_CACHE`, so they do NOT exercise the TLS quota.
An extra `run.py --candidate runtime/bare/dispatch_guest.S` does not link in that harness (undefined
`_recomp_guest_context_v2`, `me1_diag_block`); it is not designed for the production file. The TLS
quota coverage remains `tests/arm64/indirect/run_cache.sh` (production dispatch_guest.S with
LIFT_INDIRECT_CACHE, stats 0/1, two-thread TLS quota contract: PASS) plus the devkitA64 audit
(dispatch_guest.o: 2 tpidrro_el0, 4 TLSLE relocs, 0 adrp to lift_quota_left).

## Review #1 fixes (Investigador, 2026-11-24)

1. Double join (`lift_threads.c` native_join_result): the join right is now reserved
   (`native_joining=1`) under `thread_lock` before any wait, so a second joiner fails at entry and only
   the reserving joiner waits for/closes the OS thread. Released on timeout, error, detach or FREE of
   the same generation; a reused slot (new generation) is reset by create. Contract
   `tests/native_guest/contract.c` double_join_round x24 (two host joiners on a gated guest thread,
   release while both wait or racing, exactly one success with the right value, slot FREE and
   reused for a new thread that joins normally): NATIVE_DOUBLE_JOIN_REUSE_PASS x3 runs. Negative
   control (previous lift_threads.c): FAIL `ok==1`.
2. Concurrent audio open (`lift_audio_sw2.c` lift_audio_open): an opener that finds `starting`
   now waits (outside every runtime lock, the HLE runs device actions after releasing io_lock)
   until the state is final and returns that outcome; `running` is published by CAS 2->1 only after
   the worker thread started (a worker that already failed keeps -1). Contract `test_worker.c`
   AUDIO_OPEN_RACE (first open stopped inside audoutInitialize, second open must not return before
   release, both succeed, Output from the second reaches the device) and AUDIO_OPEN_RACE+AUDIO_FAIL
   (both report unavailable): PASS. Negative control (previous lift_audio_sw2.c): both abort at the
   "second open returned early" assertion.

Re-run after the fixes: tests/e2_audio/run.sh (9 PASS markers incl. both new), native_guest
run.py/run_sema.py (TSAN 0 races)/audit, native_waits, service_locks, lift_sync, run_cache.sh,
devkitA64 audit (0 MRS TPIDR_EL0, only lift_threads.o differs default vs opt-in): all PASS.
Host lift-host relinked, `nm -u` empty, SHA256 4021648c946a4e700c32b30a25cfc30f13a14d5e102dfad90a519f1358a6fa29.

## Review #1 incremental: open failure at the HLE (2026-11-24)

The incremental review asked to turn a failed `lift_audio_open()` into an HLE error and unpublish the
port. Not applied: it contradicts the accepted integration 03 design (#513,
docs/integration-03-audio-test-20261124.md "Fallback expected"): when audout init/format/worker fails
the backend becomes unavailable and the game keeps a silent HLE port instead of failing audio open.
`ME1_AUDIO=0` behaves the same way. The port is not leaked: it is a live silent port closed normally.
New end-to-end contract through `me1_io_hle` (test_hle_unlocked.c): two opens with the backend
failing get distinct valid handles, Output returns the port length, Close frees both slots, Output on a
closed handle is rejected, and a later open reuses a freed slot: AUDIO_HLE_SILENT_FALLBACK_PASS.
Changing this to an HLE error needs an explicit team decision (risk: ME1 behavior on failed audio open
is unknown).

## Formal QEMU gate, native 1 core paced (2026-11-24 06:28-06:49 UTC) — IME NOT REACHED (harness defect, superseded by gate2)

Tree 591a7b98 (+ runner-only 04bf9bc: `--no-owner-probe`). Clean ELF: same build command as #532
except EXTRA_CFLAGS `-DLIFT_YIELD_QUOTA=4096 -DLIFT_WAIT_GRAPH -DLIFT_SYNC_CHECKS` (no LIFT_OWNER_PROBE;
wait graph kept, it is the budget/stall monitor and flip timeline). gate/build-command.json.
- lift-host SHA256 964cfe746b4d147753a9fc15a13534a5593112b2c3c578de4bc0cf3f98e0a178, `nm -u` empty,
  owner_cfg absent, me1_host_audio_call + lift_sync_depth + lift_wg_start present.
- Corpus: same 466 objects as #532 (concatenated SHA256 21e4d68e...fcb6); guest image
  f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a (same as #532).
- Command: `python3 scripts/e1_native_owner_run.py --binary <G>/build/lift-host --image
  /home/icasula/e1-step3b-sema-diag/game-gate/guest_image.bin --output <G>/run-gate --seconds 1200
  --stall-seconds 120 --watchdog-seconds 1210 --no-owner-probe --audio-backpressure 1`
  (env ME1_NATIVE_THREADS=1, quota 4096, ME1_HOST_AUDIO_BACKPRESSURE=1; full argv in gate/command.json).
- Result: BUDGET at 1200.09 s, 6114 flips (first 13.6 s, last 1199.87 s), max inter-flip gap 7.29 s
  (at 932 s); no forced kill, no concurrent QEMU; all error counters 0 (UNMAPPED, BAD_FREE, STACK_CHK,
  HOST_BLOCK_FAULT, HOST_CRASH, WAIT_REG_MEM timeout, VC_MOCK_VIOLATION, LIFT_NATIVE_NO_ENTRY);
  no abort/assert/lock-check failure. Raw log SHA256 12c2b74236f9f5f867982bda7f5b7fc486405b7468cbebfa2e7c1d304d231f7a.
- IME: no `IME_NAME opened` line (diag prints are enabled: LIFT_NATIVE_START x31 present). Criterion
  NOT met.
- Flips per 100 s: 569 741 675 710 724 628 490 468 480 213 208 208. #532 (same corpus/image, native
  paced, pre-composition) had 586 751 698 746 708 542 494 500 139 92 154 455 and IME at ~1065 s
  (flip ~5362). Here the slow phase starts ~900 s instead of ~800 s and IME is not seen by 1200 s.
- Final wait graph: same thread layout and wait points as #532 (no thread stuck; slot 10 sema 0xb
  shows ~8x more WaitSema calls, 113676 vs 13653). Not established whether this is run-to-run timing
  variance of native threads (IME in #532 was only 135 s before the budget) or a composition regression.

Cause of the first gate's missing IME (found offline): the ELF was built from the worktree without the
standard bench substitution of `scripts/e2_ext4_bench.py:48`, so `ME1_CROSS_PERIODIC=1` had no effect and
the game never received Cross (0 PAD_PERIODIC lines). #532 was built from a bench-patched source copy.
Up to the first pad read the two runs follow the same load sequence (about 25-35 s later here).

## Formal QEMU gate 2, native 1 core paced with bench input (2026-11-24 06:55-07:15 UTC) — PASS

- Source: `git archive 591a7b98` into an isolated copy + ONLY the bench substitution on
  `runtime/switch/source/lift_hle_io.c` (gate2/harness.diff, SHA256
  9c6ff4d8bb11aff7b2fb7b20b6a31d1702e8e72c74f4486bff85c75823f1047b; `scripted_buttons()` identical to
  the #532 build tree). Same build command as gate 1 (gate2/build-command.json).
- lift-host SHA256 022a9e7b324630c4b5a7f58fd37a0a82aadbc3a5a26ac48e7fea2b128a0a7b41, `nm -u` empty.
  Corpus 466 (21e4d68e...fcb6) and image f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a, as #532.
- Command: `python3 scripts/e1_native_owner_run.py --binary <G>/build/lift-host --image
  /home/icasula/e1-step3b-sema-diag/game-gate/guest_image.bin --output <G>/run-gate --seconds 1200
  --stall-seconds 120 --watchdog-seconds 1210 --no-owner-probe --audio-backpressure 1`
  (ME1_NATIVE_THREADS=1, ME1_CROSS_PERIODIC=1, quota 4096, backpressure 1; argv in gate2/command.json).
- Input: first pad read at 887.7 s (flip 5223); 25 Cross presses (`PAD_PERIODIC mask=0x4000`).
- IME: `IME_NAME opened backend=internal` at ~1184.0 s (flip 5653); `IME_NAME finished endstatus=0` at
  ~1192.6 s (flip 5671); `IME_NAME first_flip=5672 endstatus=0`.
- After IME: 15 more flips up to 1198.9 s, max gap 0.91 s; stop BUDGET at 1200.10 s, 5686 flips total.
  Post-IME window is only ~6 s because IME came 16 s before the budget.
- Errors/violations: all counters 0 (UNMAPPED, BAD_FREE, STACK_CHK, HOST_BLOCK_FAULT, HOST_CRASH,
  WAIT_REG_MEM timeout, VC_MOCK_VIOLATION, LIFT_NATIVE_NO_ENTRY); no abort/assert/lock-check failure;
  no forced kill; no concurrent QEMU. Longest flip pause 39.9 s (below the 120 s cut).
- Raw log SHA256 409981bab772121016856fa4fcc0f3460b3055240e0e9fee27a773b9ff356792 (gate2/qemu.log.gz).
- Timing: IME at 1184 s vs 1065 s in #532 and 561-623 s in cooperative gates; flips per 100 s
  315 706 679 720 723 677 497 471 495 154 56 193. The margin to the 1200 s budget is small.
