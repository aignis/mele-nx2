# C1/C2 native semaphore diagnostic: collected background run

Runtime62af29543d1dfe5f897a360df97fb699536bf150. One already-completed native
QEMU diagnostic was collected after session renewal;no additional game run,
code edit,rebase,integration,NRO or FTP was performed. This is NOT an IME gate
pass or approval for Step3b integration.

## Reproducibility and comparison

Evidence:/home/icasula/e1-step3b-sema-diag. Exact argv is in
gate-results.json;driver.py and native-run-group.py preserve the runner.
Rebuild command is stored as NUL-separated argv in rebuild-cmd.txt;build
identity is game-gate/compiled-identity.json. Both the launched copy and
mock-build/lift-host matchSHA256:
7f3fd301d2afebdca71abd1988e9411e82ef06f61c73064ffbb38a5d1411c359.
Runtime source hashes for libc_shims.c,lift_threads.c and lift_pm4_queue.c
were checked against62af2954 and prepared sources. Relative to the baseline
runtime,only libc_shims.c/lift_threads.c differ.

Comparison baseline:report2d5f4f8a,executed runtime337368cf in
/home/icasula/e1-step3b-diag/game-gate/core1-tsample/gate/0. Same CPU0 affinity,
QEMU-max,ME1_NATIVE_THREADS=1,quota4096,Tier2OFF,fastHLEON,5s thread samples,
1s progress samples and T8b mock;argv knobs match except input/output paths.
No competing QEMU PID was recorded. Other system workload is not excluded.

| Measurement | Baseline | C1/C2 runtime |
| --- | --- | --- |
| Total recorded seconds |600.265960414|600.501204998|
| Last flip |3|24|
| Guest blocks |123567941|97911952|
| Fast calls |53512991|45582630|
| Native worker starts |20|20|
| IME |not reached|not reached|

The configured watchdog was600s. The existing runner polls every250ms and
includes teardown in its measured interval:the recorded total exceeds the
strict600s wall requirement by0.501205s. This is disclosed rather than reported
as a hard-deadline pass. No repeat was launched merely to change this overhead.
No menu-entry marker is available in the probes;menu arrival is NOT established.

## Observed end state

No monitored CPU fault,unmapped dispatch,bad free,stack check,PM4 timeout,equeue
deadlock or mock violation was logged. There is no final mock completion
summary,so these zero counts are not a clean backend/game-completion claim.
Last flip24 appears around535s;blocks continue growing through the final
sample. The process exits rc124 after the watchdog's SIGINT.

Final sampled round120:
- Slots0..3:futex at sema_changed;slot10:futex at sema_changed+0x2c.
- Slots4..6,8,11..15:futex at sync_changed+0x2c.
- Slot9:mutex wait at sync_lock.
- Slots7/16:__clock_nanosleep.
- Slot17:me1_math_dispatch_frame at its final sample;its late samples also
  include guest execution and condition broadcasts.
- Root:last HLE sceKernelUsleep(0),guest return0x6da477,stack0x2fad918.
  Disassembly in guest-wait-6da477.dis shows a retry of virtual method+0x88,
  with usleep0 on a zero result. This differs from baseline return0xa47df4.

Exact tid/PC/LR/register samples and symbolization:
last-thread-samples-corrected.json and diagnostic-analysis.json. The inherited
wait-domains.txt uses a broad PC-range heuristic:its labels for nanosleep
argument registers are NOT valid wait-domain identifications. Corrected
analysis resolves the function first and only maps wait addresses in futex/
mutex samples. Scheduler dump RUNNING denotes an occupied native slot,not
Linux runnable state. No guest semaphore count/handle,mutex owner,complete
wait predicate or live memory snapshot was captured at termination.

## Facts versus hypotheses

The C1/C2 run reaches more flips and exhibits a different root wait site,but
still does not reach IME. One run per variant,with differing execution phases,
is insufficient for a stable performance/causal claim. It does not establish
that all semaphore-related blockers are removed. Continued slot17 execution
and observed futex waits neither prove starvation nor exclude an application
deadlock. Identifying the predicate/object behind0x6da477 is a possible next
investigation,not an established cause. No speculative source fix was applied.

LogSHA256:
84ea17d8dd8f2d930a9205a4796316740bdd0b2ae2cc4b85d8ef6b291d9a6309.
Full machine report:docs/t8-step3b-sema-diagnostic-20261124.json.
