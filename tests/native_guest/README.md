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
