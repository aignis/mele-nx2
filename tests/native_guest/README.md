# Native guest thread launch contracts

Run `python3 tests/native_guest/run.py <fresh-output>` under WSL. It links the
real runtime, real pthread launcher, actual call_guest_thread/guest_call assembly
and small synthetic AArch64 guest entries; no guest CPU entry is mocked.
Three runs each verify two concurrent guest owners, separate FS/TCB and CPU
contexts, TLS keys, nested callbacks depth3, ISB/backoff yield+sleep, priority/
affinity attribute metadata, full64-bit join values, guest pthread_exit,64
explicit detached lifecycles and8 attribute-detached lifecycles without slot/
OS-stack reuse before termination. The primitive suite tests actual pthread
sema/mutex/cond/eventflag/equeue/join waits independently.

The launcher uses 4 MiB OS stacks and the existing 1 MiB guest stacks, one OS
thread per created guest thread (up to the existing 48 slots), not a new worker
pool. In the T22 QEMU contract, the two actual guest entries select two distinct
CPUs from sched_getaffinity and each publishes at least 10,000 progress steps
while observing the peer. This proves two-CPU execution with separate contexts.
The Switch build still exposes only ME1_NATIVE_1CORE=1: it queries the process
CoreMask and confines main/guest owners to the lowest allowed bit (the 09 guest role), with
priority 0x2C. The native main also updates the existing effective-affinity
snapshot/fatal provider.
The existing 09 service-role affinity remains in place. T21's proposed two-core
Switch guest split needs a measured effective mask and B1-B4 closure first; this
bank does not establish those platform prerequisites. The full game boot control
also uses one host CPU; it cannot be interpreted as a multicore FPS result.
Short native spins execute ISB;after64 hints they migrate/yield,then sleep50us
from the fourth escalation (100us on sustained waits). HLE entry resets only spin streaks;explicit yields retain a separate streak across HLE calls,decaying after2ms without polling. Timer polls batch64 ISBs before the same OS backoff.

The existing IO suite additionally tests IO4 ownership before bridge5;render
releases render10 before IME callbacks. The mock now serializes its ABI like
backend.cpp api_mutex,including shutdown/invalidation races;the real backend
source is unchanged. No NRO/FTP or integration branch changes.

## Semaphore contracts (sema_contract.c, run_sema.py)

`python3 tests/native_guest/run_sema.py <fresh-output>` builds the real
libc_shims HLE and lift_threads semaphore implementation, then runs seven cases
three times under qemu-aarch64: cancel, signal2, need2, regress, snapshot,
esrch and coop. Values follow the accepted shadPS4 f952 OrbisSem contract.
The original C1/C2 reproduction and fix are retained in the branch history.

Waiter entry is synchronized by wrapping pthread_cond_wait/timedwait while
sema_lock is held, then taking sema_lock in the checker. Bounds are watchdogs,
not performance requirements. Contracts cover counts/max/errors, cancellation,
timeouts, FIFO arrival order, skipping an unsatisfied need-3 head for need-1,
and priority attr=2. The snapshot case queues B=900 before A=100; A wins even
when Setprio(B,50) occurs after B is parked. Already queued priority remains
captured. The timed attr=2 case requires `0 < remaining < initial`.

The reuse test delays the old waiter at the condition-return boundary, releasing
the native mutex while held at a test gate and reacquiring it before returning.
Delete, Create in the same slot, and Signal complete before that old waiter can
return. It must still get EACCES, and the new token must remain available.
This gate does not change semaphore results, predicates or the runtime.
The ESRCH case passes an initial timeout of 1234 on a read-only guest page:
it checks both value preservation and absence of a write of identical bytes.

Native Clang ThreadSanitizer (no QEMU or guest instruction execution):

```
python3 tests/native_guest/run_sema.py <fresh-output> --tsan
python3 tests/native_guest/run_sema.py <fresh-output> --tsan --source-ref 62af2954 --expect-race
```

The same real runtime and HLE are instrumented with `clang-19 -fsanitize=thread`.
Only unused architectural guest entry bridges are aborting stubs in host mode.
A setter alternates 256/767 through scePthreadSetprio and
scePthreadSetschedparam on guest handle 31 and main handle 0x100. A polling
worker performs 10,000 Wait(timeout=0)/Poll pairs; another performs 10,000
blocking Wait/Signal cycles, alternating between slot 30 and main. A controller
signals only when the blocking waiter is actually enqueued. Each setter runs
at least 10,000 iterations; all start through an explicit atomic gate. No TSAN
suppressions are used. Three fixed runs require exit 0 and zero races; the old
source control requires actual sema_current_priority TSAN reports and completed
10,000-iteration contracts (exit 66). Per-run logs and source/binary hashes are
saved in the chosen output directory.

`python3 tests/native_guest/audit_sema_switch.py <repo> <fresh-output>` compiles
lift_threads.c and sw_libc_shims.c with devkitA64/software TLS and scans for
MRS TPIDR_EL0, AXFLAG/XAFLAG, CNTVCT_EL0, GCSPR_EL0 and TPIDR2_EL0.

T22 role-policy control: `python3 -B tests/native_guest/run_09_policy.py <fresh-out>`
extracts the actual Switch init block and links the real 09 binder with mock SVCs.
Noncontiguous/single-core masks and query errors pass. The donor current-core
policy aborts on the case where it would overlap the 09 service role. This is not
a measurement of the NRO's actual accessible cores.
