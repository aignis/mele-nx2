# Executed pair: instant -> paced (one pair, 2026-11-24 05:17-05:20 UTC)

Prepared closure 56107488 executed unchanged. One sequential pair, no extra iterations, no code changes. Same ELF build-sink/lift-host SHA256 0554ee32646096415ae19814e91d10497327f5db0bf67c75d2fede71e61b65e3, same guest image SHA256 f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a. Commands differ only in ME1_HOST_AUDIO_BACKPRESSURE=0/1 and output dir (analyzer asserts this). Limits 90 s / watchdog 94 s / 30 s flip stall. conflicting_pids=[] in both runs (runner checks QEMU before and during each run); forced_kill=false; all error counters 0 (UNMAPPED, BAD_FREE, STACK_CHK, HOST_BLOCK_FAULT, HOST_CRASH, WAIT_REG_MEM timeout, VC_MOCK_VIOLATION, LIFT_NATIVE_NO_ENTRY). Note: the driver inter-run pgrep -x wait was a no-op (name >15 chars); sequencing was still guaranteed because the runner waits for its QEMU to exit and refuses to start with QEMU_BUSY.

Commands: plan.json future_commands.instant then .paced, wrapped in pair-driver (runs/pair-driver.log). Analysis: scripts/e1_native_audio_ab_analyze.py <pair dir> -> runs/comparison.json.

## Stop / censoring

| | instant (0) | paced (1) |
|---|---|---|
| stop | FLIP_STALL_30S at 42.885 s | BUDGET at 90.098 s |
| first flip | 12.521 s | 12.062 s |
| flips total | 3 (last 12.874 s) | 547 (last 90.094 s) |
| common window 30 s from first flip | complete, NOT censored: 3 flips | complete, NOT censored: 193 flips |
| max inter-flip | 0.193 s (before stall) | 0.502 s |

No primary-window censoring in either run. Instant window ends exactly at the stall cut (30.01 s without flip). Sample losses: OWNER_AUDIO_DROPPED=0 both; audio_unusable 0 both; owner_incoherent 0 both. Ring samples usable 28/42 (instant) and 82/90 (paced); unusable = changed endpoints between paired reads; in-window usable 16 (instant) and 27 (paced). 11 usable samples per run fail numeric invariants (pre-init zeros).

## Owner word 0x2675e20 / depth (1 s sampling)

- instant: free until -1.5 s; held by slot 17, depth 1 from -0.54 s to +29.46 s (31/31 consecutive samples; value 0x12 then 0x8000000000000012 = contended bit). Never seen free again.
- paced: 90/90 samples 0x0/0/no owner; window 30/30 free.

## Callback (return 0x5f0cd8, saved threshold fp-0x40)

- instant: 31 OWNER_CALLBACK_STATE captures in slot 17 from -0.52 s to +29.46 s, same fp 0x71ffd88, saved threshold 0x6a800 (436224) stable, pair-equal. 111 OWNER_CHAIN / 31 CHAIN_STOP: owner always inside callback chain. No return/release observed.
- paced: 0 callback captures (never caught inside callback at sample time); owner always free -> callback returns and releases between samples.

## Ring availability candidate vs threshold 436224 (in common window)

- instant: 16/16 usable samples availability >= threshold (450560..458752) -> callback fill loop condition true each sample.
- paced: 5/27 >= threshold; values 430080..438272, mostly just below threshold.

## Cadence (port 0, 256 frames @48 kHz, expected grain 5.333 ms; grain_comparable=true both)

- instant: completion gap mean 0.986 ms, service mean 2.1 us, 7,889,152 frames submitted in ~43 s.
- paced: completion gap mean 6.054 ms, service mean 5.542 ms (~grain + overhead), 3,323,136 frames in ~90 s.

## Reading (bounded)

With the only change being sink backpressure, instant mode shows the ring consumer advancing ~5.4x faster than grain, the ring candidate staying above the callback threshold, and the Bink mutex owner (slot 17) remaining inside the audio callback with depth 1 for the entire 30 s window while video stops; paced keeps availability around/below threshold, callback returns, owner is free at every sample, and flips continue. The coincidence of these four signals (cadence, ring fields, callback/owner, flips) in one pair is consistent with an instant-consumption audio callback that never satisfies its exit condition while holding the Bink mutex. Caveats: single pair; 1 s non-atomic endpoint samples do not prove continuous ownership; cadence is call timing, not audible playback; candidate availability is computed from asynchronous fields.
