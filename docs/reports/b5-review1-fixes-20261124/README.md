> Teardown-failure policy and shared affinity getter extended by [final closure](../b5-finalclose-20261124/README.md).

# E1 response to independent review #1: four confirmed findings

Parent c88b77cc on e1/b5-2c0-frame-profile. All four findings confirmed, corrected and
covered by tests failing against that parent and passing after the fix. No false
positive was changed blindly. Exact parent/current line excerpts: line-evidence.json.
This supersedes the original delivery's overflow/sink/affinity guarantees.

## 1. Actual guest OS executor: confirmed and fixed

Parent runtime_lift.c runtime_thread entered guest without calling activate_main;
me1_threads_init called activation during arena initialization on the main/UI thread.
The software-TLS bound flag is per OS thread, so pinning main cannot pin runtime_thread.
The initial delivery was wrong to claim its activation hook already covered this path.

runtime_thread now calls me1_threads_activate_main BEFORE any guest entry (also in
STOP=4). This invokes the existing per-OS-thread pin and its svcGetThreadCoreMask /
svcGetThreadPriority / set/verify logging on the actual executor. No additional native
guest thread is created. The already pinned UI thread remains unchanged. The helper
still refuses guest execution if single-bit affinity cannot be verified.

Regression extracts runtime_thread verbatim, compiles with STOP=4 and executes it on a
real second host thread. Initialization-thread binding is emulated separately; a
thread-local marker checks activation on the worker. Parent fails, new entry passes.
This verifies hook routing, not Horizon SVC behavior; real mask acceptance remains a
hardware validation requirement. runtime_lift.c itself compiles in the O2/ISA set.

## 2. Overflow gap synthesis: confirmed and fixed

Parent queue unioned all 64 pending ranges plus the next range into one span, including
unrequested gaps. A CPU invalidation is not harmless in GPU-only dirty content, and an
unmapped hole may also make the widened request fail mapping validation. Superset
coverage alone was insufficient; the old overflow test checked the wrong invariant.

The queue now merges ONLY connected tail ranges (overlap or exact adjacency), and
returns Full without retiring or altering any entries when it has no slot. The producer
then acquires api_mutex with NO queue lock held, drains/applies the exact pending batch,
and applies the incoming exact range synchronously on CP under that same API exclusion.
It does not race other producers to refill a slot. Other producers may enqueue while
the batch is applied; those ranges remain pending for the next boundary. Session tokens
prevent an old blocked producer from affecting a newly initialized context after
shutdown. Closing the queue is atomic with taking its final batch.

Queue and fallback own only fixed arrays/stack batches, no dynamic storage or hot-path
malloc. They reuse the existing run_on_gpu command channel rather than adding another
worker or queue. Upstream GPU cache/command execution retains its existing allocation
behavior; the no-allocation claim is for the new queue/producer storage, not Vulkan.

Lock graph: ordinary producer holds queue mutex only. On Full it releases that mutex
before acquiring API; API consumer takes queue briefly, releases it, then waits on CP.
No queue mutex survives a CP/API call. Current producer callsites are lifted guest HLE
(memmove/memset, dispatch, heap and FIOS helpers) and external driver main; none are CP
callbacks. The native renderer never calls this external guest invalidation ABI while
holding API or executing a CP command. This existing guest/external-only ABI contract
matters: future CP producers must not reenter it. Invalidation callbacks within cache
code use native rasterizer methods directly; they do not recurse into the external ABI.
Guest fibers are one OS executor and no bridge lock is held by the producer callsites.

Regression uses mapped four-byte islands separated by unmapped/GPU-dirty holes: every
range delivered to the mock mapping/invalidation function must remain entirely inside
one requested island. Parent unions and fails; corrected backpressure passes all 1000
islands. Additional test extracts REAL backend producer and apply_invalidations bodies,
forces overflow deterministically, then uses four producers plus concurrent API drain.
All 8000 islands are observed, no hole is touched, no deadlock occurs, and a thread-local
operator-new trap sees no producer allocation in the fixed mock backend. This checks
the actual fallback control flow, not an invented second implementation.

## 3. Invalid-range publication: confirmed and fixed

Parent Push returned false after dropping queue mutex; only afterward did the backend
store invalid_range=true. A submit could Take and exchange the flag in that gap, then
continue. The separate atomic gave atomic access, not atomic publication with the queue.

Push now sets a sticky failed bit under the SAME queue mutex used by Take. Take copies
ranges and failed together. The failure remains sticky until Open resets the session;
backend marks the context faulted before throwing. The external invalid_range atomic is
removed. A producer pausing after Push cannot conceal an already published failure.
An invalid request genuinely arriving after Take belongs to the following boundary,
which is the queue's defined linearization, not a publication race.

Regression coordinates a producer pausing between invalid Push and the former external
flag store. Parent Take sees no error and fails the expected invariant. Corrected Take
observes failed immediately while the producer is still paused, and later Take keeps it.
Close/reopen resets failure only with the new session.

## 4. Per-flip profiling I/O under hot locks: confirmed and fixed

Parent successful present printed DIRTY_FLIP, FRAME and PRESENT while api_mutex (and
its bridge caller's bridge_lock) were held. bridge_sink also printed lock statistics
before unlocking. Those writes could serialize rendering on stdio/SD/network output.

Successful flips now only collect counters into a fixed cumulative snapshot. No
successful flip prints a profiling line. Existing dirty counters are preserved in the
snapshot instead of being discarded with the old log lines. Bridge counters remain
cumulative atomics exposed by a bounded getter, with no per-flip reset or print.

C API in runtime/switch/source/lift_vc_profile.h:
- lift_vc_profile_snapshot: fixed-size cumulative completed frames/timings/dirty counters.
- lift_vc_profile_error_snapshot: bounded latest operation/message plus total errors.
- lift_vc_bridge_profile_snapshot: cumulative failed try-locks, completed wait time, errors.

Backend invoke errors are copied to fixed bounded memory rather than performing I/O
while a bridge caller might still hold bridge_lock. Bridge present failures increment
a counter. Capture-error printing was also moved after unlocking bridge_lock. Startup /
teardown logging and explicitly enabled PC replay/readback diagnostics retain their
existing behavior; no new success-flip profiling I/O remains. No asynchronous sink,
sampler thread or fd was added. A sink may read/diff cumulative snapshots at e.g. 1 Hz
and once after shutdown, formatting/writing OUTSIDE hot API/bridge locks. It is not
connected to lift_nro_io.c in this delta. Snapshots remain readable after shutdown and
reset only on successful new initialization. Snapshot/error locks never acquire API or
bridge, so readers cannot invert lock ordering. Formatting snprintf is bounded memory
formatting, not file I/O.

Regression extracts REAL present and bridge_sink bodies into a minimal backend fixture
and intercepts every direct fprintf. Parent produces output and fails; corrected code
runs 1000 flips with zero intercepted I/O. It checks frame/dirty counter retention and
concurrent publish/read consistency of the real snapshot class under ASan/UBSan.
Timing interpretation is unchanged: R/S/Finish/drain are inclusive completed wall scopes,
not additive thread CPU/GPU categories; fields must not be summed as a wall partition.

## Checks / reproduction / limits

Run `python3 tests/e1_b5/review_regressions.py /home/icasula/e1-b5-review-NEW`.
All four parent tests BUILD then fail by assertion as intended; corrected counterparts
and real overflow/concurrency tests pass under clang ASan+UBSan. Negative failures are
invariants, not build failures. Commands and assertion logs are versioned alongside.
Run `python3 tests/e1_b5/run.py /home/icasula/e1-b5-build-NEW` for fresh O2 objects/audit.
11 objects pass devkitA64 O2 and ISA audit, including runtime_lift. Zero MRS TPIDR_EL0
and zero forbidden instructions. No NRO/link-level gate or console validation claimed.

Full local evidence: /home/icasula/e1-b5-reviewfix-20261124 and
/home/icasula/e1-b5-review-regressions-20261124-r3. Commands/hashes/audit copied here.
Implementation and component checks complete; independent rereview, integration/build,
deployment and console validation remain pending. No changes to lift_audio_sw2.c or
lift_2c0.h in this correction (the two-line original audio change remains isolated),
facilitating later composition with 053c7d1f. No lift_nro_io.c, buffer.cpp, buffer.h,
vk_instance.cpp, Windows root, other checkout or paused native branch was modified.
