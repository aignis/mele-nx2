# B4 service-state exclusion on experimental native 1-core base

Base [591a7b98](https://github.com/aignis/mele-nx2/commit/591a7b98557239edf5750434064839a91651f36d); separate branch
e1/b4-service-locks. The original composition reference remains unchanged. No wake-opt,
paused A/B, cooperative integration/me1, renderer or native scheduler changes are part
of this delta. No QEMU run of any length and no NRO build/deployment were performed.

## Changes

wcscpy/wcsncpy's shared traced counter is now a saturating relaxed atomic ticket. Only
the first 12 callers can print; after saturation it performs no further shared writes.
Logging uses the existing logger and local wide-string conversion buffer. No broad
str*/mem* exemption was added: pure/reentrant names are explicitly enumerated.

GNM has an internal named gnm_lock at rank 18, after bridge/render and before PM4 (20)
and bare equeue (30). submit and process have external locking wrappers and private
*_locked bodies. Recursive IB traversal stays in process_locked, avoiding recursive
physical mutex acquisition. Mutable counters, capture/ring/path state and VideoOut
observations are protected. The me1_gnm_flips update is protected too. Pure GNM PM4
writers remain unlocked and operate only on caller-provided buffers/constants.

VideoOut observation locks only the three recognized observation cases (SetBufferAttribute,
RegisterBuffers, SubmitFlip). The other names perform no GNM state access and return
before locking. This is necessary for AddFlipEvent / SetFlipRate to remain in their
existing EQ domain at rank 30 without acquiring lower-rank GNM underneath it.

The generated driver drops gnm_lock BEFORE committing a staged PM4 job, because commit
can resume the queue, call process or yield. The PM4 queue's existing own lock and pump
protocol are unchanged. The observer similarly drops GNM before me1_equeue_signal_flip,
then reacquires it before returning. Both transitions assert no LiftMutex remains held.
The complete pending GNM state is committed before dropping the lock, and no mutable
state/reference is used across the callback without reacquisition. The lock does not
span a callback or wait. Queue allocation-failure propagation is retained: the public
submit wrapper also unlocks when submit_locked returns an error.

scripts/patch_pm4_driver.py and BOTH host/Switch Makefile sed inputs were updated for
the private walker name and public/private submit split. Tests generate the real driver
through the real Makefile leaf rule, rather than testing a substitute submit function.
This is an internal-state exclusion change, not a new PM4 emulator implementation.

## service_lock classification

Existing FIOS, sync/guard, event flag, RNG, allocation, format/ctype-table and equeue
families retain their own locks. A named misc_service_lock (rank SERVICE=50) now covers
the remaining mutable state by default: sysmodule loaded flags, NP request counter,
dialogs/save state, networking errno, shared libc scratch and any future unclassified
handler. Unknown functions are not presumed pure. The existing unimplemented-import
registry still uses its own LOG-rank lock.

No lock is added for the exact verified guest-buffer string/memory operations, ctype
transforms, stateless libm, immutable no-ops and clocks. The exact names are captured in
classification.json. In particular strtok (unverified/unimplemented), gmtime/localtime
(shared scratch), and future unknown str-like names do NOT get a prefix exemption.
localtime_s is caller-buffer-only and is explicitly exempt. _Getpctype/_Getptolower /
_Getptoupper retain format_lock because they initialize shared tables.

Thread/pthread services beyond mutex/cond use the runtime's own thread locks and may
block/yield; semaphore services use their existing own lock. Yield/sleep, qsort and
_Execute_once also get no outer service lock. GNM/VideoOut use the internal protections
above (EQ-specific VideoOut names are selected earlier). These family exemptions are
based on the bodies present in this revision: adding mutable implementations requires
reviewing classification again. This does not turn process-global libc scratch results
into per-thread storage, nor add guest-memory synchronization around caller buffers.

_Execute_once now shares sync_lock's guard protocol: first byte done, second byte
in_progress, both busy accesses under the lock. A waiter unlocks before yielding;
the initializer marks in_progress under the lock, releases it before call_guest_cb,
and publishes done with release only for nonzero callback result. Failed/missing
callback clears in_progress for retry. Already-done is read acquire. Callback entry
asserts no runtime lock; it can legitimately reenter another HLE. Reentrant initialization
of the SAME flag or non-returning/unwinding guest callbacks are not new supported modes.
The guest callback ABI and _Execute_once return-value contract are preserved.

## Single-owner checks and lock ABI

LIFT_SYNC_CHECKS embeds a distinct LiftServiceOwner in each LiftMutex:
C storage is { _Atomic uint64_t owner; uint32_t depth; }. GNM and misc_service have
explicit diagnostic names, as do existing libc service domains. Owner is the nonzero
OS TID, NEVER a guest slot: svcGetThreadId on Switch, SYS_gettid on Linux. Invalid TID
lookup aborts. The TID is cached per OS thread in 8 bytes of software TLS; devkit flags
use -mtp=soft, and the installed __aarch64_read_tp helper uses TPIDRRO, not TPIDR_EL0.

Ownership is claimed only AFTER the real mutex is acquired. Physical contention waits
normally; a conflicting owner in a supposedly entered service logs both TIDs/name then
aborts. The diagnostic helper permits same-TID logical recursion (depth++). Existing
hle_dispatch_same helper recursion enters/leaves that logical scope while reusing its
one physical mutex. Physical mutexes themselves remain nonrecursive, and GNM private
walker recursion does not reacquire one.

Yield saves logical depth, normalizes it for the physical release (which clears owner
and depth), asserts unlocked, yields, reacquires and restores depth. Condvar waits do
the same around the native atomic unlock/wait/relock. Other threads may own the service
while a caller is suspended: the invariant is that the suspended OS TID is not owner,
not that the global record must remain zero. GNM has one physical scope at each public
entry, automatically clearing/restoring its owner on the explicit pump/EQ drops.

The checker is diagnostic-only: owner fields, checks and TLS cache disappear when
LIFT_SYNC_CHECKS is off; the production LiftMutex native/rank layout remains unchanged.
With checks enabled the struct layout changes, so all consumers MUST be rebuilt with
one consistent setting. Makefiles now depend on lift_service_owner.h as well as the
existing lock header. The compile inventory covers every Switch runtime consumer found
through direct includes or hle_service_locks.h, plus both raw/generated GNM and libc.

## Verification

`python3 tests/e1_b4/run.py /home/icasula/e1-b4-NEW` (no QEMU):
- Real realloc(NULL)->malloc helper reentry observes owner depth 2 in the actual HLE body.
- Logical same-owner recursion, yield/condvar ownership + depth restoration, four-thread
  serialized updates: PASS, native host and ASan/UBSan.
- Real two-thread owner conflict control logs distinct nonzero OS TIDs then SIGABRT:
  expected failure in both normal and sanitized builds (not a build failure).
- Full generated libc + actual native runtime: eight-way once race calls the callback
  exactly once; false callback result permits exactly one retry; callback reenters a
  mutable HLE with no locks held. 8000 NP requests have unique consecutive IDs, and
  eight disjoint wide-copy workers produce exactly 12 trace tickets: PASS + sanitizers.
- Parent once algorithm from 591a7b98, host-enabled without replacing its algorithm,
  reproduces multiple initialization. An adversarial callback barrier makes the control
  deterministic; expected assertion/SIGABRT confirms sensitivity.
- Real generated GNM + real PM4 queue: concurrent submits/observations give exact counters,
  pending WAIT exercises the unlocked yield path, and flip callback takes EQ and invokes
  a pure PM4 writer under EQ rank. PASS, native host and ASan/UBSan.
- Existing staged-submit OOM rollback test: PASS, including unlock on failed submit.
- Adversarial controls retaining GNM across the PM4 pump or EQ transition both compile
  and abort at the unlocked invariant, as intended.

Existing suites also re-run on final code, HOST ONLY:
`python3 tests/native_waits/run.py /home/icasula/e1-b4-waits-NEW` passes three repetitions
of native TLS/semaphore/mutex/condvar/EVF/equeue/join contracts.
`python3 tests/service_locks/run.py /home/icasula/e1-b4-services-NEW --arch host` passes
service/thread/FD lifetime tests and all expected held-lock/retained-service controls.

`python3 tests/e1_b4/compile_switch.py /home/icasula/e1-b4-switch-NEW` builds devkitA64 O2,
soft TLS, no outline atomics, with checks OFF and ON: 13 TUs per setting, plus installed
readtp.o. All 27 archive members pass ISA audit: zero MRS TPIDR_EL0, zero forbidden ops.
The raw walker test applies the SAME existing CNTVCT->CNTPCT Switch policy as the actual
generated driver. An initial unfiltered raw-only audit exposed four old CNTVCT reads;
that test-command mistake was corrected without modifying the production clock code.
Final clean build/audit and hashes are authoritative.

Full local evidence:
- /home/icasula/e1-b4-host-20261124-delivery
- /home/icasula/e1-b4-switch-20261124-final
- /home/icasula/e1-b4-native-waits-host-final-20261124
- /home/icasula/e1-b4-services-host-final-20261124
Commands, concise result logs, hashes and classification are copied alongside. No guest
launch, selector/IME gate, long QEMU, GPU run or console validation is claimed. B1-B3,
wake-opt/A-B and performance promotion remain separate. Implementation/component checks
complete; independent review, subsequent gated execution, integration and deployment pending.
