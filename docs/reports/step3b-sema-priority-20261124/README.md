# Step 3b semaphore priority snapshot and invalid-timeout writeback

Base branch: e1/t8-step3b-pm4-native-pump at 79b99ac1bb6f038dc62d36656752c0b7199592d6. Runtime control: 62af2954. This work stays on Step 3b; no integration/me1 change and no game run.

The old sema_current_priority read g_threads[s].ps4_priority or main_ps4_priority under sema_lock while setters wrote under thread_lock. The replacement snapshots priority under thread_lock after lift_sync_assert_unlocked, releases thread_lock, then takes sema_lock. The waiter stores that value once. Setprio does not reorder existing waiters. A single initialized main_ps4_priority definition precedes the first use.

The WaitSema HLE writes its timeout back only for concurrent waits whose result is not ESRCH. The ESRCH test uses value 1234 in a read-only guest page, detecting even a store of identical bytes.

## Reproduction and checks

Commands and hashes are in each results.json, the Switch manifest and summary.json. Full raw artifacts live at /home/icasula/e1-sema-priority-evidence. Large text logs are gzip-compressed here without dropping lines.

- sema: seven cases x3 under QEMU user: cancel/signal2/need2/regress/snapshot/esrch/coop. Explicit condition-entry handshakes establish waiter parking. Delete/recreate holds the old waiter across reuse and Signal; it must return EACCES and leave the new token intact. Three FIFO waiters receive three Signal(1) grants in arrival order. A need-3 head is skipped to satisfy a later need-1.
- snapshot: attr=2, B=900 enqueues before A=100; A wins. Repeating after Setprio(B,50), before A enters, still grants A first because B retains its entry priority. A timed attr=2 waiter must write back strictly positive remaining time below its initial value.
- tsan-fixed: native clang-19 -fsanitize=thread, three runs. Each has 10,000 Wait(timeout=0)/Poll pairs, 10,000 blocking Wait/Signal cycles and at least 10,000 setter iterations. Setprio and Setschedparam alternate 256/767 on slot 30 (handle 31) and main (0x100); the blocking worker exercises both priority sources. No suppressions.
- tsan-base-62af2954: same fixture, old lift_threads and libc_shims compiled from git show. Every run completes all iterations and exits 66 with actual data-race reports in sema_current_priority versus me1_thread_metadata, naming both g_threads and main_ps4_priority. This is the expected negative control, not a fixed-code failure.
- native-waits/native-guest: existing real runtime and guest bridge contracts, three runs each.
- service-locks/lift-sync: full host and AArch64 suites, retaining strict SIGABRT expectations for negative controls.
- hle-reentry: positive plus the two existing expected-failure controls.
- switch-audit: devkitA64 O2/software-TLS compile of lift_threads.o and sw_libc_shims.o, scanning MRS TPIDR_EL0 and the established forbidden instruction/register set.

## Watchdog adjustment

The first service-locks run exhausted its 30-second watchdog in a deliberately retained-lock negative. A diagnostic build prints YIELD depth=1 and exits with the required SIGABRT when allowed 60 seconds (22.894 s observed). A lift-sync AArch64 retained-PM4 negative also exhausted 30 seconds. The exact underlying delay was not determined. Only negative-control watchdogs were increased to 120 seconds; positive limits stay at 30 seconds and SIGABRT remains mandatory. Per-case durations and limits are now recorded. Initial runner failures and the diagnostic are preserved under watchdog-diagnostics; no timeout is reported as a passing negative.

These contracts and TSAN establish the requested semaphore behavior and eliminate the reproduced metadata race. They do not establish Step 3b game progress, scheduler fairness, or that the earlier game stall is resolved. No NRO, FTP, long QEMU game gate, cooperative-branch edit, or integration promotion was performed.
