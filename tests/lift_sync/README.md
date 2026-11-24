# Multicore step2a: subsystem state locks

lift_sync.h uses libnx Mutex/CondVar on Switch and pthread mutex/cond on host.
Conditions are explicitly initialized with CLOCK_MONOTONIC before publication;
relative nanosecond timeout, UINT64_MAX for infinite, ETIMEDOUT on expiry.
No recursive locks. Optional LIFT_SYNC_CHECKS uses a per-host-thread ledger
shared across translation units; strict increasing ranks, LIFO release and
empty-ledger assertions at yield/callback boundaries. It is compiled out in
production. Both Makefiles rebuild dependents after header changes.

Order: render10 -> pm420 -> equeue30 -> vo40 -> services50 -> thread60 ->
heap70 -> logging80. FIOS/scePthread and other service locks are step2b.
Scheduler ownership, HLE depth/quota TLS and native guest threads remain pending.
No integration branch, lift_vc_* code, NRO or FTP changes.

- Heap adapter serializes initialization, fast malloc/free, full dispatch,
  usable-size and shadow accounting; heap core remains caller-serialized.
  The top getter reads a published atomic snapshot: the existing platform
  me1_heap_top adapter calls back into it during heap initialization. Taking
  the heap mutex there self-deadlocks; a dedicated negative covers that cycle.
  Exported enable/stats configuration is set during startup before workers.
- Equeue serializes queue/event state. Wait drops the lock before yielding,
  reacquires and checks generation to reject deletion/reuse of the handle.
  Equeue -> VideoOut queries follow the declared order.
- VideoOut serializes port/buffer/label/status state. Flip snapshots the frame
  address, then drops the VO lock for PM4, renderer, equeue and GNM observer calls.
  Vblank waits also run unlocked. Guest label publication uses release/acquire.
- Renderer snapshots spans, guest binding and sink under its lock and clears
  the producer ring before calling the sink. Callback spans are stack-private;
  the combined flip_at API captures the address without a shared set/flip pair.
  The legacy pair remains for quiescent callers. Counters are atomic, so the
  existing asynchronous host signal sampler never takes the render mutex.
  Guest/sink binding lifetime must outlive in-flight calls; rebind needs quiescence.
- PM4 serializes head/tail/frame PCs. One pumping owner pins the active head
  while dropping the mutex at packet execution/yield; nested resume observes
  the owner and returns, while another producer may safely append.
  Prepared batches remain private to their submitting caller.

Reproduce: python3 tests/lift_sync/run.py NEW_OUTPUT --wait-free
This runs native and static AArch64/QEMU contracts, existing VideoOut/equeue/
PM4/render regression tests and explicit abort negatives. Native-thread stress
uses three workers with concurrent heap allocation, PM4 submissions, flips and
queue events. Callback tests cover PM4 resume reentry, enqueue while its owner
is suspended, nested renderer span snapshots and queue delete/reuse on yield.
The condition test checks contention, dynamic/static mutexes, monotonic timeout,
signal and broadcast. Negative cases retain the PM4 lock at a yield, invert
ranks, yield with a lock, or wait on a cond while retaining an outer lock.

This is state protection and cooperative compatibility, not end-to-end SMP
validation. Guest FIOS/sync state, cross-subsystem submission transaction order,
config/binding lifetime and scheduler/TLS must be completed before step3.

Run `python3 tests/lift_sync/run.py NEW_OUTPUT --wait-free` for host+AArch64
contracts (five expected-abort negatives per architecture, no core files).
Run `python3 tests/lift_sync/compile_switch.py NEW_OUTPUT` for six subsystem
objects plus emitted Mutex/CondVar C/C++ SDK probes and C++ render compilation.
No SDK execution or NRO link is performed. Native C linkage of libnx imports
is checked: the central switch.h supplies the required extern C declarations.
The linkage-only include correction leaves all six Linux preprocessed sources
byte-identical; proof in cpp-linkage-control/host-preprocessor-proof.json.
