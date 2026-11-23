# Step3a native wait preparation

`python3 tests/native_waits/run.py /home/icasula/e1-step3a-evidence/native-final2`
chooses a fresh output directory and runs the real runtime with host pthreads
three times. Production primitive bodies are not substituted. Test-only guest
entry/assembly functions abort if called; this validates waits, not native guest
execution. Default production mode remains cooperative until Step3b.

`me1_threads_bind_current` attaches a reserved slot at fresh OS-thread entry.
`me1_threads_complete_current` publishes its result and wakes joiners. The main
control thread also attaches so every simulated guest owner has a unique identity.
No environment switch enables native guest launching. Cooperative stacks may
not be live when binding. Native exits publish completion and terminate the attached OS thread; guest launcher/stack ownership remains Step3b.

Tests cover per-OS-thread current slot/HLE depth/quota, entry on an OS thread
different from init, sema token contention/wake/timeout/delete+reuse, mutex
contention/timeout (four pthreads,1200 increments), condition signal/broadcast/
timeout and mutex reacquisition, eventflag wake/timeout/delete+reuse, equeue
wake/timeout/delete+reuse, join wake/timeout/self-join. Check-enabled lock ledgers
verify atomic condvar waits release the sole domain lock. Process watchdog30s.

Native conditions have stable storage and are initialized lazily under their
domain lock, not reset when guest handles are recycled. Every wait revalidates
generations/predicates after waking. Timeouts use a single monotonic deadline;
POSIX pthread deadlines are converted from the existing guest realtime epoch at entry (tested through the actual clock_gettime HLE). Sce timed pthread
operations use relative microseconds. The synchronous backend is unchanged.

The spin architecture contract additionally checks the TLS quota fast path and
the native `yield; ret` bypass byte-for-byte across all GPR/SIMD/FP/flags state.
Switch spin TLS addressing follows existing guest_context.S: TPIDRRO_EL0+504,
then local-exec TLS relocations. Host AArch64 uses its native TPIDR_EL0 ABI.
The hardware unaligned-memory smoke test from442 is not claimed or bypassed;
it remains a prerequisite before enabling native guest execution.
