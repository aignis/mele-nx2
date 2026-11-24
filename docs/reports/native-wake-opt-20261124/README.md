# Native wake optimization (branch e1/t8-native-wake-opt from 591a7b98), 2026-11-24

STATUS: contracts and audits PASS; no long QEMU gate, no NRO, integration/me1 untouched.

## Bottleneck #2 check (indirect cache in gate2) — static evidence

- The gate2 ELF 022a9e7b contains the cache: `recomp_indirect_cache` @0xa1f1df0. The host Makefile
  builds `dispatch_guest.o` with `-DLIFT_INDIRECT_CACHE` (runtime/host/Makefile:140), and
  `T1_PROGRESS`/`LIFT_INDIRECT_DIAGNOSTIC` are off (0 occurrences in the build log). The cooperative
  ELF (e2-indirect-formal-7caaa2fe) has the same fast path.
- Disassembly of `_recomp_indirect_call/_jump` in both ELFs shows the CACHE_FAST sequence (`ldar`
  gates, `ldp x2,x16` from the table). gate2 also has the TLS quota access (`mrs tpidr_el0` on host).
  The fast-path gates are inactive on host: `lift_fast_diag_block=0`, and `recomp_sample_enabled` is
  never set.
- So the cache was compiled and active. The native-only lookup samples (13-15% vs 1%) are a runtime
  effect: misses in the shared 4096-entry table with about 30 threads, or `recomp_lookup_guest` calls
  outside the cache (`threads.c`/`lift_threads.c` thread entry, `libc_shims.c:1586/1630` guest
  callbacks). Next step to tell them apart: a short `LIFT_INDIRECT_STATS` run, before any change to
  `dispatch_guest.S` (not done here).

## Bottleneck #1: targeted wakeups

Finding: the main storm was not `thread_changed`, which only carries lifecycle events. It came from
single global condition variables shared by whole subsystems: `sema_changed` (every SignalSema /
Cancel / Delete woke every semaphore waiter), `sync_changed` (every guest mutex unlock and cond signal
woke every guest mutex/cond waiter) and `evf_changed`.

Change:
- `lift_sync.h`: `LiftWakeDomain`, 64 condition shards keyed by object
  (`lift_wake_cond`/`lift_wake_key`/`lift_wake_all`). Same lazy init and ready flags under the domain
  lock as `lift_cond_ensure`. Waiters keep re-checking their predicates and generations; a shared shard
  only costs a spurious wakeup.
- `lift_threads.c`: `thread_wake` keyed by slot (join, native entry readiness, launch, complete,
  detach, cooperative done/exit) and `sema_wake` keyed by semaphore id (signal grants, cancel/delete
  release). f952 grant order, counts, cancel/delete and the 5cbb6275 double-join reservation are
  unchanged (same code under the same locks; only the woken cond changes).
- `libc_shims.c`: guest mutex/cond keyed by handle (lock and cond waits on their own handle; the
  reacquire wait after a cond wait uses the mutex handle). Destroy wakes all shards, because a cond
  waiter also watches its mutex generation. Event flags are keyed by index.
- Backoff: `lift_cond_wait_ns` counts native guest threads blocked in a condition wait, and bound
  threads count as live (`lift_guest_live`/`lift_guest_blocked` in lift_sync.c). From round 4,
  `native_pause` yields instead of sleeping while another guest thread is live and not blocked; every
  32nd round still sleeps, to bound pure yield spinning.

## Measurements (tests/native_guest/sema_contract.c, real runtime, AArch64/QEMU, 3 runs each)

| Case | 591a7b98 (old, `--source-ref`) | wake-opt |
|---|---|---|
| storm: 8 waiters x 1500 infinite waits, round-robin signals; grants delivered | 12000/12000 | 12000/12000 |
| storm: cond-wait entries per grant | 2.50 / 2.82 / 2.58 | 0.980 / 0.983 / 0.982 |
| storm: wall time | 1310 / 1434 / 1340 ms | 810 / 846 / 828 ms |
| backoff: sleeps in 2048 rounds while another bound thread is runnable | 2045 | 64 (1984 yields) |
| backoff: sleeps in 256 rounds once no other thread is runnable | 253 | 253 |
| TSAN (clang-19): race x3 + storm x3 | — | 0 races |

That is about 2.7x fewer wakeups per grant, 38% less time in the storm, and 32x fewer backoff sleeps
when another thread can run. Sleeping when idle is unchanged. No lost wakeup (all grants arrive) and
no deadlock (all waiters finish within the safety bound).

## Suites and audits (wake-opt)

native_guest run.py (incl. NATIVE_DOUBLE_JOIN_REUSE_PASS x3), run_sema.py (9 cases x3, incl. storm
and backoff), run_sema.py --tsan (race + storm, 0 races), native_waits
(NATIVE_TLS_SEMA_MUTEX_COND_EVF_EQ_JOIN_PASS x3), service_locks (+compile_switch), lift_sync
(+compile_switch), spin_yield, hle_reentry (positive failures=0; negatives fail as designed, same as
the base), e2_audio run.sh (10 PASS) + audit_switch, arm64/indirect run_cache.sh: all PASS.
devkitA64: scripts/e1_native_compose_audit.py (13 objects, cooperative and ME1_NATIVE_1CORE: 0 MRS
TPIDR_EL0, 0 forbidden ISA, only lift_threads.o differs) and audit_sema_switch.py (lift_threads,
sw_libc_shims clean): PASS. Host lift-host links, `nm -u` empty, SHA256
d1e878b9ec42e5e65fa8b9f6683c043f678536d12b7c344fe958e4700e41a88d. The 8 build warnings are the same
as in the base.

Raw evidence: /home/icasula/e1-native-wake-evidence. Next: a paced 1-core QEMU gate (same harness as
gate2) to measure the IME time against 1184 s, plus the LIFT_INDIRECT_STATS run for bottleneck #2.
