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

The launcher uses4MiB OS stacks and the existing1MiB guest stacks. Host Linux
pthread affinity inherits taskset. Horizon queries InfoType_CoreMask, applies
priority0x2C to guest owners and round-robins preferred cores over the full
allowed mask. Guest scheduling priority/affinity never changes those OS values.
Short native spins execute ISB;after64 hints they migrate/yield,then sleep50us
from the fourth escalation (100us on sustained waits). HLE entry resets only spin streaks;explicit yields retain a separate streak across HLE calls,decaying after2ms without polling. Timer polls batch64 ISBs before the same OS backoff.

The existing IO suite additionally tests IO4 ownership before bridge5;render
releases render10 before IME callbacks. The mock now serializes its ABI like
backend.cpp api_mutex,including shutdown/invalidation races;the real backend
source is unchanged. No NRO/FTP or integration branch changes.

## C1/C2 semaphore contracts (sema_contract.c, run_sema.py)

`python3 tests/native_guest/run_sema.py <fresh-output>` builds the real libc_shims
HLE + lift_threads native sema path and runs three cases x3 under qemu-aarch64:
cancel (CancelSema releases a parked NULL-timeout waiter with 0x80020055, writes
waiter count, sets count=setCount), signal2 (SignalSema(S,2) releases two need-1
waiters), need2 (one token must not release a need-2 waiter). Expected values are
shadPS4 f952 OrbisSem::Wait/Signal/Cancel, pending Investigador confirmation.
Waiter entry is synchronized by counting pthread_cond_wait on sema_changed
(--wrap) under sema_lock; 3 s bounds are safety only. Against the current runtime
the run is expected to FAIL (exit 1): that is the reproduction, not a regression.

With the semaphore fix (shadPS4 f952 OrbisSem semantics in lift_threads.c) the
same runner also has `regress` (timeouts and write-back, delete/recreate with
EACCES isolation, FIFO and priority grant order, need skipping, max, error codes)
and `coop` (cooperative mode: counts/errors plus the retained 64-yield bound).
All five cases must pass (exit 0). audit_sema_switch.py <repo> <out> compiles
lift_threads.c and the Switch libc_shims copy with devkitA64 and scans the ISA.
