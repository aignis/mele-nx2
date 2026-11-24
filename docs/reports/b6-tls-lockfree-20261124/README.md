# B6: guest TLS without thread_lock

Separate branch e1/b6-tls-lockfree, exact base
[591a7b98](https://github.com/aignis/mele-nx2/commit/591a7b98557239edf5750434064839a91651f36d).
The remote t8-native-1core-compose had advanced to ac24d72a at task start;
the explicit requested commit 591a7b98 was used, without moving either reference.
Only runtime/switch/source/lift_threads.c changes production code. B4,
wake-opt/A-B, cooperative integration/me1, scheduler/dispatch, GPU and sync_lock
are untouched. No QEMU, guest execution, NRO build or deployment.

## Memory contract

* Keys 1..63 are monotonically allocated; 0 is invalid. g_key_next uses only
  relaxed atomic loads/CAS and saturates at 64, including repeated exhaustion.
  Successful CAS uniquely reserves a key. No clearing of live rows occurs in
  key_create: static storage starts zero and set/get reject unissued keys.
  Rejecting previously accepted unissued keys is an intentional contract tightening.
* Repository inspection (`git grep -n me1_key_ -- runtime`, plus KeyDelete search)
  found NO me1_key_delete implementation. scePthreadKeyDelete in libc_shims.c's
  no-op group returns success, does not free a key, clear values, invoke destructors
  or recycle keys. That behavior is preserved and tested through the actual HLE.
  Consequently no generation table or deletion race exists in the current contract.
  Real deletion/reuse would require a new lifetime design; decrementing the frontier
  or clearing a column while owners use it would violate this invariant.
* Thread slots ARE reused. Each valid slot owns one row, main uses row 48.
  Cooperative owners change g_current_idx serially on one OS thread; native owners
  obtain their own OS TLS index through bind/launcher. Indices other than -1 or
  0..47 are rejected before indexing, as are invalid/unissued keys.
* Thread creation holds thread_lock, selects TH_FREE, clears EVERY value in its row
  with relaxed atomic stores, then publishes TH_RUNNABLE via state_set release.
  Binding, launcher and cooperative selection take the same mutex before activation.
  Previous owner retirement precedes making the slot free; native created threads
  retain the existing join/reap lifecycle. No TLS operation follows retirement on
  that row. Initialization is the existing startup-only operation, not a concurrent
  reset API; main's row is zero from static initialization before guest activation.
* Value accesses are relaxed lock-free 64-bit atomics. Unique guest ownership plus
  mutex/release publication orders initialization; TLS values do not publish data
  to other guest threads. Caller synchronization publishes shared key handles.
  No acquire/release on every value is required. Atomics also avoid C data races
  for accidental multiple main attachments but do not make those attachments a
  supported isolated guest-thread model. Compile-time lock-free assertions cover
  both int frontier and 64-bit values; no lock or allocation fallback.

## Verification

Reproduce from this worktree using fresh output directory names:

```
python3 tests/e1_b6/run.py /home/icasula/e1-b6-host-NEW
python3 tests/e1_b6/compile_switch.py /home/icasula/e1-b6-switch-NEW
python3 tests/native_waits/run.py /home/icasula/e1-b6-waits-NEW
```

Host contract includes actual lift_threads.c and generated real libc HLE (only
existing host platform patches/semihosting substitution, no TLS implementation mock).
PASS native + ASan/UBSan with lock checks: invalid extreme keys/slots; unissued-key
write rejection; main-row isolation; real KeyDelete no-op; TLS operations completing
while another OS thread retains thread_lock; eight creators / 80,000 allocations
with exactly one ticket per available key and saturated exhaustion, concurrent with
100,000 main set/get pairs. Eight owners execute 6.4 million set/get pairs across
64 slot generations, checking every allocated column is zero on entry and filling
all columns before retirement, then checking main state survived. No guest callbacks
are executed by these tests. ASan/UBSan is not a race detector; concurrency ordering
also relies on the stated atomics/ownership proof. Existing native-waits suite passes
all three repetitions (TLS/semaphore/mutex/condvar/event flag/equeue/join contracts).

## Host contention measurement

Same gcc O2, checks OFF, harness, iteration count and pthread barrier for baseline
and B6. Parent runtime is obtained with git show 591a7b98, not reconstructed.
Both executables wrap pthread_mutex_lock with trylock; EBUSY records one observed
collision and real lock wait time. Counters are OS TLS and collected after join.
The wrapper changes mutex timing; these are instrumented host microbenchmarks,
not console performance predictions. Wall time includes barrier release and joins,
excludes thread creation. wait_ns sums per-worker waits and is not wall time.
Three repetitions per case; raw counts/times are in benchmark.json and host logs.

| Threads / set-get pairs | Baseline median wall | B6 median wall | Baseline locks | B6 locks |
| --- | --- | --- | --- | --- |
| 1 / 200,000 | 6.034 ms | 0.859 ms | 400,000 | 0 |
| 8 / 1,600,000 | 172.677 ms | 1.152 ms | 3,200,000 | 0 |

Eight-thread baseline collisions were 269019, 269271 and 268776; B6 had zero
mutex acquisitions/collisions/waits in every measured set/get loop. One-thread
baseline had 400,000 acquisitions and no collisions. These data establish removal
of TLS lock contention, not contention of sync_lock or effects on guest FPS.

## Switch object verification and evidence

DevkitA64 O2, cortex-a78c+crypto, soft TLS, no outline atomics, native-1core:
lift_threads.c + lift_sync.c with checks OFF and ON, plus installed libounce readtp.o.
Five archive members audited by scripts/t8b_audit_switch_tls.py: PASS,
0 MRS TPIDR_EL0, 0 forbidden instructions. Key-create disassembly is an inline CAS;
set/get use bounded row addressing and ordinary aligned LDR/STR (relaxed atomics).
Their only helper is the existing __aarch64_read_tp soft TLS helper; no mutex call.
No new TLS variables, layouts, ISA extensions or scheduler changes.

Copied logs, commands, object hashes, audit JSON and complete disassembly are beside
this report. Full local builds: /home/icasula/e1-b6-host-20261124-delivery,
/home/icasula/e1-b6-switch-20261124, /home/icasula/e1-b6-native-waits-20261124.
Earlier -host and -host-final runs were preliminary; delivery is authoritative.
Independent review and any later guest/console validation remain outside this task.
