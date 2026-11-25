T110 diagnoses end-of-run capture in the T84 bank, without changing the candidate.
The first proposed capture adjustment remains UNVALIDATED: its real retry also
timed out, now inside info threads after280s. Do not treat unit PASS as closure.

Original seed101 remains FAIL: it reached IME in1254.48s with zero watched crashes,
but GDB was killed at25s during thread20 (eighth trace out of27 live target threads).
The SDK debugger is built without Python. Capture uses its CLI and still retains
up to48 native frames for EVERY enumerated live thread, plus all saved fiber
contexts. Full local-variable printing is omitted; repeated translated trampoline
frames are bounded as before. "Complete" means all live threads, not unbounded
unwinding through the translated call shim. Historical exited guest thread IDs
are not live threads and are not required in the stopped thread table.

The capture deadline is independent from the unchanged120s no-progress watchdog:
max(120,min(600,10*live_host_threads)). The thread table, each trace with frame0,
matching thread-ID sets, native/fiber/detach markers and GDB exit0 are required.
The stacks file is flushed and fsynced before capture success is returned and
before the runner sends its separately labeled controlled SIGKILL to QEMU.
Failure still records partial stacks and remains FAIL. There is no pass fallback.

run_retry.py uses the shared nonblocking exclusive flock. It checks its owner/PID
before releasing it to E1. --retry-failed-result permits exactly one seed only
when an immutable original FAIL has a failed stack capture and matching binary.
The new output links the original result/hash. A single diagnostic retry is NOT
a claim that the five-seed candidate battery passed. No original result is edited.

E1 integration: cherry-pick this task's commits between executions, then use its
existing tests/t100_candidate/run_battery.py with --owner 'E1 T100'. The helper
must accompany run.py. The old textual owner replacement becomes unnecessary;
the explicit --owner keeps E1's reservation/release metadata correct. No existing
E1 worktree was changed by E2. Both runners share the same exclusive bank lock.
Command, hashes and PID for the one T110 recheck are in evidence/launch.json.
