# Multicore step2b: native state locks, cooperative waits

FIOS activation state (files/handles/dirs/read tracing/ops/path and diagnostics)
is serialized by service rank50. Native FILE table operations retain each
FILE until read/seek/length/close finishes, with internal FD rank51. Its
selfcheck mode is OS-thread-local. Sync/guard, event flag, RNG and formatting
state use sibling service locks (not nested). Bare heap/direct counters share
a rank70 allocator lock and remain atomic for diagnostic getters. Nested
malloc/realloc/mspace calls reuse the explicit activation lock on the stack.
No TLS/global current-service-frame mailbox exists.

Thread metadata/keys use rank60; semaphores use service rank50. Scheduling
chooses/publishes under the mutex then drops it before ctx_switch or guest
entry. HLE depth and sampler-facing slot/function/count getters use atomics.
Waits drop their domain lock before me1_yield, then validate generations.
Public blocking HLE entries, sleep, joins, semaphore waits and scheduler
handoffs assert an empty lock ledger in LIFT_SYNC_CHECKS builds. Guest CondWait
retains the cooperative sequence/predicate model; native condvar blocking
would prevent other guest fibers from running on the current single owner.

Run `python3 tests/service_locks/run.py NEW_OUTPUT --wait-free`. It compiles
the production libc with platform patches and the actual FD-table code block,
plus real lift_threads.c metadata with an explicit backend stub. Host and
AArch64 cover FIOS reads/directory/ops, concurrent logical mutex/RNG/guard
behavior, recursive cond release/reacquire, delete/reuse, FILE read/close
lifetime, keys/semas/thread publication, and signal getters with thread lock
held. Negatives retain state locks across yields, remove FILE lifetime locking,
call blocking HLEs while holding a lock, or make sampler getters acquire it.

`compile_switch.py NEW_OUTPUT` builds production SDK objects and scans ISA.
No NRO is linked. Whole-game QEMU uses real AArch64 contexts separately.

This does not introduce native guest threads: current slot/owner scheduling,
quota TLS/assembly migration (#442), guest errno and unrelated service state
still need the Step3 audit. Existing resolver/logging/IO caches not listed in
this task are not claimed SMP-safe. Integration/rebase with bridge_lock awaits
the integration owner; integration/me1, lift_vc_* and NROs are untouched.

Validation uses the real libc body and an exact extracted production FD-table
block, plus real thread metadata code with a mock execution handoff. Native
pthread stress tests do not execute guest CPU code concurrently; the full
AArch64 game gate exercises the real cooperative context switch separately.
Before native guest execution, current-slot/CPU ownership and quota TLS must
be migrated together. Rebase on T8b must review bridge_lock/callback ordering
(460); this base has no T8b bridge. Resolver/fast-table initialization in
lift_dispatch and unlisted dialog/audio/sysmodule state still need a native
ownership audit. This task does not claim whole-runtime SMP readiness.

Run `python3 tests/service_locks/run.py NEW_OUTPUT --wait-free` on Linux for
30 host/AArch64 positive and expected-abort checks.
Run `python3 tests/service_locks/compile_switch.py NEW_OUTPUT` for SDK objects
and ISA scan. Neither command generates an NRO. Raw proof of the game gate,
reg/state contracts and SDK objects is indexed in
docs/t8-step2b-locks-20261123.json.
