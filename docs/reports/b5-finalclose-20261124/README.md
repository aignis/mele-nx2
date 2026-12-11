# B5 / 2C-0: final closure for composition

Delta over [c0a15465](https://github.com/aignis/mele-nx2/commit/c0a15465a7641a0f227425ad647890c40f15cfa1) on
e1/b5-2c0-frame-profile. Implemented and component checks PASS; independent acceptance,
integration/build, deployment and console validation pending. No NRO was constructed.

## Teardown and error ownership

Parent shutdown used one try block for apply, drain and cleanup, so a sticky queue error
or an apply exception could jump directly to context.reset without draining pending
CP/GPU work. Both failures reproduce with the parent body in the host regression.

PrepareShutdown now captures apply and drain independently, including non-standard
exceptions, into TWO bounded messages/flags. Drain is attempted even if apply fails.
The drain phase includes context->drain plus the existing final device waitIdle check.
context.reset is allowed ONLY after the complete drain phase returns successfully.
Cache persistence exceptions after successful drain retain the previous cleanup policy:
GPU safety has already been established. The existing Context::drain implementation and
Liverpool command channel are unchanged.

If drain throws/fails, there is no idle guarantee. The safe policy is fatal process
termination, not an attempted graceful C++ destruction: release ownership of context
without running its destructor, leave arena/cache backing intact, publish both errors,
release api_mutex, call the optional fatal persistence sink, then std::abort. No resource
reset, arena clear or normal C++ static teardown occurs on this path. The OS reclaims
the abandoned process resources. A persistence exception cannot cancel the fatal exit.
This deliberately sacrifices recovery after drain failure to avoid destroying possibly
live GPU/CP resources. A drain that hangs also cannot reach destruction; this delta
does not add a GPU watchdog or claim device-hang recovery.

C API additions in lift_vc_profile.h:
- lift_vc_shutdown_snapshot: fixed LiftVcShutdownStatus containing independent apply /
  drain messages, attempted/failed/completed flags and resources_abandoned.
- lift_vc_shutdown_set_fatal_sink: optional synchronous fatal sink before abort.

Shutdown records remain available through getters after safe close and reset on the
next successful initialization; fatal callbacks get the complete local status before
abort. Callback data is borrowed for the call only: copy/persist before returning.
Register before use; context must outlive every in-flight callback. Callback must be
bounded, must return normally, and must not recursively call backend lifecycle methods.
It may query memory snapshots. On the fatal path API/profile snapshot mutexes are
released before invocation; a bridge-stop caller may still own its outer bridge lock,
so the callback must use snapshot getters rather than enter bridge operations. E2 must
register a persistence sink to save fatal records to its existing preopened log path;
there is no new automatic file I/O or fd owned here.

## Inherited allocation in the CP command channel

run_on_gpu uses the existing Liverpool::SendCommand<true>, whose queue emplacement may
allocate. The new queue/fallback owns fixed storage, but the inherited command channel
is NOT allocation-free. This is now explicitly documented at run_on_gpu; no replacement
of SendCommand or its completion protocol was attempted.

A bad_alloc before/inside dispatch is caught by apply_invalidations or the direct
overflow application and permanently faults the context. invoke captures the error
without I/O and releases api_mutex. Queue Take has a well-defined retirement boundary;
its fixed arrays/mutex remain valid. Some retired requests may not have executed, but
a faulted context cannot resume rendering: teardown attempts the independent drain
before release/destruction. This is fail-stop handling, not replay or continuation after
a failed invalidation. A new session can reset the queue only after safe teardown.

The regression uses the REAL extracted apply_invalidations, overflow entry, invoke and
shutdown bodies with a mock CP dispatch allocation point. Injected bad_alloc cases:
(1) queued batch dispatch, (2) first dispatch while overflow drains a full queue, and
(3) second dispatch for the incoming overflow range. Each verifies faulting, bounded
error visibility, queue accessibility, released API mutex, and drain-before-destruction
with pending work. This tests caller handling of the inherited allocation failure,
not a new implementation of Liverpool::SendCommand internals.

## Fixed shared affinity registry, no binder fprintf

lift_2c0.h now declares a C ABI backed by ONE lift_2c0.c implementation. Header-local
registries would incorrectly split role records between runtime/audio/platform TUs.
The single registry has four fixed slots: GUEST, CP, PENDING_OPS, AUDIO. Each contains
process/chosen/before/after masks, core_now/ideal/priority, valid/updates and the five
SVC results (info, before-mask, priority, set-mask, after-mask); snapshot adds generation.
All SVC calls occur OUTSIDE the short registry mutex. Only record publication, snapshot
copy and callback registration use that mutex. No role name allocation, fprintf,
logging worker or file I/O occurs in the binder/getter.

The deterministic guest-single-core / second-render-audio-core selection is preserved,
including one-core fallback and fail-stop on unverifiable guest pinning. Existing
lift_2c0_bind(name,guest) callers are preserved; lift_2c0_bind_role is also available.
Host bench builds without Horizon services keep the API but do not fake SVC results:
slots remain invalid until real/test service data is published.

For E2's sampler:
- lift_2c0_snapshot(Lift2c0Snapshot*): bounded copy, valid bits distinguish unstarted roles.
- lift_2c0_set_fatal_sink(fn,ctx): optional persistence callback before guest-affinity abort.
- Callback runs after releasing the registry mutex, may snapshot/reenter registration,
  must not throw/longjmp, must return, and receives borrowed snapshot storage.
- Register before the FIRST guest activation (arena initialization as well as the actual
  runtime-thread entry), with callback context alive until all callbacks quiesce.
  Reader/sink owns build/run correlation and periodic persistence outside hot locks.

Composition MUST compile/link lift_2c0.o exactly once in the runtime, alongside rebuilt
platform.cpp, lift_threads.c and lift_audio_sw2.c consumers of the changed header.
Both runtime Makefile object lists now include the provider. Pure renderer link-bank
checks that previously used the inline binder must also include this provider. Symbol
inventory verifies the four C affinity APIs have one definition in lift_2c0.o. There
is no new source delta to lift_audio_sw2.c or lift_threads.c here; their recompilation
is required because the former inline binder moved to the shared implementation.

## Regression evidence and reproduction

`python3 tests/e1_b5/close_regressions.py /home/icasula/e1-close-NEW`:
- Parent real shutdown bodies compile then fail by destructor invariant for sticky
  error + pending work and apply exception + pending work.
- New bodies pass both cases, with drain called before destruction.
- Sticky apply + drain failure preserves both messages and abandons without destructor.
  A fatal sink reads the snapshot and acquires API mutex, proving outside-lock invocation.
- Standard and non-standard apply exceptions still drain before destruction.
- Drain-only failure has the same fatal ownership policy.
- bad_alloc thrown by fatal persistence cannot prevent abort.
- All three real apply/overflow dispatch allocation points described above pass.
- The abort call is intercepted by the host harness solely to inspect ownership and
  assertions. The harness later makes the mock idle and deletes its saved raw pointer
  to avoid a sanitizer leak. Production does NOT perform that reclamation or continue.

The affinity test compiles the actual C provider against mocked SVCs: four concurrent
role writers / sampler, coherent full records, all five result fields including errors,
single-core fallback, role routing, guest fatal persistence, callback snapshot and
unregistration reentry, and optional missing callback. All pass under ASan+UBSan. The
abort wrapper uses longjmp only in the host test; no production callback may do so.
This verifies fixed registry/routing behavior, not actual Horizon core-mask acceptance.

`python3 tests/e1_b5/review_regressions.py /home/icasula/e1-prior-NEW` re-runs all four
previous before/after regressions and concurrent exact-range overflow tests under
ASan+UBSan: PASS. `python3 tests/e1_b5/run.py /home/icasula/e1-build-NEW` re-runs queue
and bridge-filter host checks and compiles all twelve affected/consumer devkitA64 O2
objects: PASS. ISA archive audit: zero MRS TPIDR_EL0, zero forbidden instructions.
The final backend persistence guard was recompiled and the full twelve-object archive
re-audited; final-commands.json supersedes its initial object command execution.

Local evidence: /home/icasula/e1-b5-finalclose-build-20261124,
/home/icasula/e1-b5-finalclose-tests-20261124-r6,
/home/icasula/e1-b5-finalclose-prior-20261124. Commands/hashes and concise logs copied
alongside this report. No actual GPU, full-game QEMU gate or console validation is
claimed by these host/mock tests. No NRO built, no native branch, Windows root, other
agent checkout, lift_nro_io.c, buffer.cpp, buffer.h or vk_instance.cpp modified.
