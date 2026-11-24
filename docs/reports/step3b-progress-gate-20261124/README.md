# Paced native progress gate (single run, 2026-11-24 05:26-05:47 UTC)

Purpose: progress gate after A/B (#531), not a causal repeat. Tree = 56107488 build tree with ONLY limit changes (commit a3748ff3, limits.diff SHA256 b1c148a1...): wait-graph budget/stall configurable via ME1_WAIT_GRAPH_SECONDS (1..1200, default 210) and ME1_WAIT_GRAPH_STALL_SECONDS (1..1200, default 30); invalid values abort with WG_LIMIT_INVALID (no silent fallback to 210). Runner: QEMU detection via /proc cmdline argv0 (7dd1e3e7), --stall-seconds, --watchdog-seconds (> budget, <= 1210), budget 30..1200; defaults unchanged. Runner argument validation tested (1201, watchdog 1211, stall 0, watchdog == budget all rejected before any launch).

New ELF build-sink/lift-host SHA256 20a4fa2662fc0c239e8374e7cdb5da7f27c1bcc8f798f3869fc27308c7649d85 (previous 0554ee32...), nm -u empty. Object comparison vs 0554ee32 build (allocated sections + non-debug relocations): 44/45 identical; only lift_sync.o differs. Same corpus paths/build command except BUILD dir (commands.json). Image f0ebd726... unchanged. Paced: ME1_HOST_AUDIO_BACKPRESSURE=1, all other env identical to the A/B.

Run: budget 1200 s, stall 120 s, independent watchdog 1210 s. No other QEMU (conflicting_pids=[]), forced_kill=false.

## Result: IME reached

- Stop reason BUDGET at 1200.0 s, 5865 flips. All error counters 0.
- IME_NAME opened ~1065 s (flip ~5362); finished endstatus=0 ~1074 s; first post-IME flip 5383. Game continued to 1200 s.
- First flip 13.0 s. Flips per 100 s: 586 751 698 746 708 542 494 500 139 92 154 455.
- Long pauses (documented, none reached 120 s): 39.6 s from 889.7 s, 38.4 s from 931.0 s, 28.0 s from 855.2 s, then 9.8/6.7/6.5 s. Two exceed the old 30 s cut. During these pauses the HLE call counter keeps rising (~45k calls/s). This only shows that guest threads keep issuing HLE calls; it does not establish the cause of the pause (loading, a wait/poll loop or other) and does not rule out a livelock.
- Owner 0x2675e20: free 1200/1200 samples, 0 incoherent; 0 callback captures.
- Audio: 0 dropped metrics; port0 completion gap 6.08 ms, service 5.54 ms (grain 5.33 ms), errors 0.
- Slower than cooperative gates (IME 561-623 s); native-thread throughput is the next item, not correctness.

Evidence: qemu.log.gz, results.json, command.json, wait-graph.log, artifacts.sha256. Raw: /home/icasula/e1-step3b-progress-gate-20261124.
