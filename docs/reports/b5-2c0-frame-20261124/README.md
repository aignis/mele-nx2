> Historical c88b77cc delivery: overflow/affinity/sink claims superseded by [review fixes](../b5-review1-fixes-20261124/README.md).

# B5 + 2C-0 + frame budget, cooperative official 08

Base: b7c80611 (fixed commit; origin/integration/me1 had advanced when work started).
Branch: e1/b5-2c0-frame-profile. No NRO, integration or deployment is part of this change.

## Contract

The bridge checks the atomic active flag and call name before acquiring bridge_lock,
and rechecks active under the lock. Submit/present remain synchronous and serialized.
Invalidation producers acquire only the fixed queue mutex, never api_mutex. The queue
has 64 half-open ranges, no dynamic allocation, and tail-only adjacent/overlap coalescing.
Disjoint entries retain FIFO order. At capacity it replaces all entries and the incoming
range by their union: a conservative superset, never a dropped invalidation. Ordering
within the collapsed union has no meaning because invalidation is idempotent. Overflow
can increase work (including the gaps); it cannot skip dirty content. All arithmetic
is checked against immutable arena bounds under the queue lock.

Submit and present take a queue snapshot under api_mutex and execute the batch on CP
before preparing new work. Writes concurrent with that snapshot belong to the following
submit/present. The queue mutex is released before any CP command or API call, preventing
lock inversion. Shutdown closes and takes the final batch before draining and teardown.
Pre-init/post-close notifications are ignored because no cache survives these lifetimes.
Bad nonempty ranges set a deferred fault and stop backend use; no producer does logging.
Any exception during batch application faults the backend, preventing continued use after
a partially applied batch has been retired from the queue.

The process allowed mask determines a deterministic lowest guest core and a second
lowest render/audio core. With one allowed core all use the same single bit. Guest fibers
remain strictly cooperative on their one OS executor; activation pins each actual OS
thread once using software TLS (initialization may occur on a different OS thread).
CP and PendingOps bind in the existing SetCurrentThreadName hook; audio binds at worker
entry. Before/after masks, current processor, ideal processor, priority and every SVC
result are logged at startup. Priority is observed, not changed. Render/audio retain
OS affinity on query/set failure; guest refuses execution if single-core pinning cannot
be verified. B1-B4, native scheduler and 2C-1 remain outside this change.

## Measurements and interpretation

T8B_FRAME is one bounded line per successful flip, using the existing CNTPCT platform
clock (armGetSystemTick/armTicksToNs), never CNTVCT and never guest block clocks.
F_ns is the interval between successful present snapshots; first F is zero.
R_cp_wall_ns measures completed CP batches excluding the idle condition-variable wait.
S_scan_hash_ns measures DirtyScanner Scan including XXH3 and invalidation callbacks;
S_upload_hash_ns measures whole OnUploadStaged batches. There is no per-page clock.
Thus S separates dirty/hash work from the rest of R, but is not isolated XXH3 throughput.
W_drain_inclusive_ns includes CP completion, rasterizer Finish and device idle.
W_finish_inclusive_ns includes scheduler submission and waiting. These are elapsed wall
intervals, not thread CPU consumption or isolated hardware GPU execution time. R includes
S and may include Finish; W_finish can overlap W_drain. Do not sum these fields as a wall
partition or infer guest CPU time from F minus R minus W. A scope crossing a snapshot is
attributed on completion, with no live extrapolation. Startup drain contributes to the
first snapshot. CPU thread ticks and fine shader/PM4 subdivisions remain future work.

api_try_fail/api_wait_ns and LIFT_BRIDGE_FRAME try_fail/wait_ns count contended lock
attempts and elapsed blocked acquisition time. No clock is read for uncontended locks.
They aggregate all callers, rather than claiming a non-render-only attribution. A failed
attempt and its completed wait can fall on opposite snapshots. Existing logs remain the
sink; there is no new sampler thread, file descriptor or per-block diagnostic path.

## Reproduction and scope of evidence

Run `python3 tests/e1_b5/run.py /home/icasula/e1-b5-NEW` in this checkout. The destination
must not exist. This generates an isolated overlay and objects only; it never builds an
NRO or edits another checkout. The accepted drain archive is read only for the existing
cache identity recipe. Production sources and commands are recorded in the output.

Authoritative local evidence: /home/icasula/e1-b5-2c0-evidence-20261124-r5/.
Host coverage: FIFO, tail coalescing, overflow superset, integer bounds, closed/reopened
lifetime, four concurrent producers with a draining consumer; bridge held-lock bypass.
Additional ASan/UBSan queue results are in host-extra.json and host-extra-*.log.
O2 commands, hashes and the software-TLS/forbidden-instruction audit are copied alongside
this report after completion. Header changes add no object fields to DirtyScanner;
its buffer, texture and rasterizer consumers are nevertheless compiled from the generated
overlay, as are both instrumented scheduler/Liverpool objects.

No QEMU gate, GPU replay, measured A/B FPS improvement, Bink correctness claim, hardware
SVC affinity acceptance or console validation is claimed. Independent review and then
integration/build/deploy/console validation remain pending. In particular this diagnostic
delta does not claim to fix the known green Bink frame or VMA OOM.

## Delivery levels

Implemented; component host tests and O2/ISA checks PASS. Independent review pending.
Not integrated, not built as NRO, not deployed, not validated in console. DirtyScanner
state, hashes, dirty-check policy and the renderer barriers are unchanged; only batch
timing scopes were added there. No buffer.cpp, buffer.h, vk_instance.cpp or lift_nro_io.c
was modified. No Windows root, other agent checkout or paused native branch was written.

The held-lock control compiled from b7c80611 times out as expected (124); the new
bridge returns. `negative-control.json` records this sensitivity check. The final
backend exception guard was recompiled at O2; final-commands.json and the final ISA
audit/hash inventory supersede the initial backend object. All ten objects pass.
