# Step3b wait/notify audit (code + existing samples only, 2d5f4f8a)

No new runs, no code changes. Evidence: /home/icasula/e1-step3b-diag/game-gate/core1-tsample/gate/0
(qemu.log, lift-host), 1 core, round>=80 samples. Paths below are relative to the repo.

## Wait/notify graph (native mode, lift_wait_concurrent()==1)

| domain cond | lock | waiters (predicate) | notifiers |
|---|---|---|---|
| sync_changed | sync_lock (50) | MutexLock owner!=FREE,me; CondWait sync_count[h]==seq, then mutex reacquire (libc_shims.c:3132-3212) | MutexUnlock, CondSignal/Broadcast, CondWait release, Destroy -> sync_notify broadcast (:427,3120,3158,3169,3187) |
| sema_changed | sema_lock | me1_sema_wait_ns count>0 or gen change (lift_threads.c:532-545) | me1_sema_signal, me1_sema_delete broadcast (:470-473,526-528) |
| evf_changed | evf_lock | WaitEventFlag pattern (libc_shims.c:2442-2460) | Set/Cancel/Delete (:2424-2427) |
| thread_changed | thread_lock | join, native_entry_body ready | complete/launch/detach broadcast |
| (none, polling) | bare_eq_lock | WaitEqueue pending, yield loop (:2345-2384) | equeue_signal_flip_locked (:259) |
| (none, polling) | sync_lock | __cxa_guard_acquire g[1] (:1376-1383) | release/abort, no notify needed |
| (none) | g_pm4_lock | parked flip WAIT_REG_MEM (lift_pm4_queue.c:98-101) | vo_flip -> lift_pm4_resume (lift_videoout.c:280), Submit, me1_yield |

Facts (code): every predicate is written and read under the same lock as its cond; every
notifier broadcasts under that lock; waiters recheck after every wake. I found no lost wakeup
in mutex/cond/evf/sema-signal/thread/equeue. PM4 pumping handoff checked: the flip park path
holds g_pm4_lock from wait_ready to pumping=0, so a concurrent label release blocks on that
lock and re-pumps; release during the unlocked windows is re-evaluated by the loop.

## Counterexamples found (semantic, not proven to be the observed hang)

C1 sceKernelCancelSema is a no-op (libc_shims.c:3269, "waiters are never parked here").
In native mode waiters ARE parked on sema_changed. A: WaitSema(S,1,NULL) -> ns=UINT64_MAX
(:2302-2306); B: CancelSema(S,setCount,&n). PS4: A returns ECANCELED, count=setCount.
Here: no notify, no count change; A sleeps forever. Cooperative mode masked it: me1_sema_wait
returns ETIMEDOUT after 64 yields (lift_threads.c:475-486).
C2 sceKernelSignalSema ignores signalCount (me1_sema_signal(a[5]) only, :2300) and
WaitSema ignores needCount. SignalSema(S,2) with two untimed waiters: one wakes, one
sleeps forever in native mode; cooperative timeouts masked it.

## Facts from the samples (x0/x28 mapped with nm of the run binary)

- Slots 0-3 (fn 0x2d4b0): 40/40 in futex with x28=0xa20af98=sema_changed; they also call
  WaitSema returning 0x8002003c and CancelSema repeatedly (HOST_SYNC_HLE, sampled 1/4096).
  So they use timed waits and cycle; they are not proven permanently blocked.
- Slot 10 (fn 0x11c960): futex on sema_changed+0x28, timed (x1=0x189).
- Slots 4-6,8,9,11-15: futex on sync_changed+0x28/0x2c, ~26/40 samples just woken (x0=0)
  plus __lll_lock_wait on sync_lock (0xa1f02d8): repeatedly woken by unrelated broadcasts.
- Slot 16 (fn 0x5eba90, audio port opener per #499), slot 7: clock_nanosleep (usleep loops).
- Main and slots 16/17 produce ~43%/31%/17% of sampled sync HLE (MutexLock/Unlock, usleep);
  each MutexUnlock broadcasts sync_changed.
- HOST_THREAD_STATE "hle=not-in-HLE" is invalid in native mode: g_hle_depth is _Thread_local
  (lift_threads.c:179) and is read from the sampler thread.

Hypotheses (not established): broadcast herd on the shared sync_changed costs CPU on 1 core;
C1/C2 would only matter if ME1 uses untimed waits with cancel/multi-count; unknown because
HOST_SYNC_HLE does not log arguments. Futex samples alone show neither starvation nor deadlock.

## Minimum discriminating test (proposed, not implemented)

Host contract in tests/native_guest (no QEMU, no game): two native workers,
(a) A WaitSema(S,1,NULL), B CancelSema(S,0,&n): expect A returns ECANCELED in <100 ms;
(b) two untimed waiters, SignalSema(S,2): expect both return 0. Current code is expected to
fail both (watchdog 1 s). Then, only if authorized, one game run that logs rdi/rsi/rdx and
sema count for Signal/Wait/CancelSema: if ME1 passes setCount/signalCount>1 or NULL
timeouts on semas that get cancelled, C1/C2 are the cause; if not, discard them.
