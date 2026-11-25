T121 validates criterion641 with a synthetic Linux/AArch64 protocol fixture:
32 pthread workers plus main, existing T84 progress/IME markers and real CPU/TID
samples. It does not claim a new game IME, Horizon execution or five passing
candidate seeds. The candidate NRO and both historical101 FAILs remain untouched.

Normal IME no longer requires end-of-run stacks. A natural exit0 after IME is
accepted; the final log tail is read so a marker immediately before exit is not
lost. Abnormal exits still fail. Production variants still require five seeds.
--fixture-only requires an explicitly marked fixture build manifest and produces
an explicit synthetic scope in every summary. No production criterion is waived.

A real120-second no-progress interval triggers mandatory all-live-thread capture.
The fixture self-deadlocks a nonrecursive mutex after progress2/flips2; all32
workers remain asleep in pthread_cond_wait. SIGINT handling is installed like
the host runtime, so QEMU routes the debugger stop rather than terminating at
the signal's default disposition. All33 live target threads were captured and
fsynced before the separate controlled termination. The hang execution remains
FAIL; NEGATIVE_CONTROL_PASS means the watchdog correctly detected that failure.

Only native stacks exist in the fixture; native-only.gdb labels the absence of
cooperative fibers. Real production runs retain the original saved-fiber dump.
No native fixture context is presented as a cooperative guest fiber context.

Run: python3 -u -B tests/t121_short_bank/run.py after compiling the exact argv in
evidence/build.json into out/t121. Use fresh normal/hang output directories.
The driver holds the global exclusive flock across both tests, verifies ownership
and releases it to E1 in finally. The source substitution only reuses that held
file descriptor; a production runner still acquires the same lock normally.

E1 handoff: apply tests/t84_qemu/run.py and capture.py from this branch between
executions, then invoke existing run_battery.py with --owner 'E1 T100'. That
explicit owner is required by its release metadata. Do not use --fixture-only or
--retry-failed-result for the candidate five-seed battery. Keep both historical
FAIL outputs and write the new battery to a fresh directory. No second candidate
battery was launched by E2. The short-bank reservation has been released.
