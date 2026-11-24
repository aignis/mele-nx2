# Native 1-core paced gate on 348aa34a (wake-opt) — FAIL (no IME in 1200 s)

Same recipe as gate2 (`c78e023a`, #538): `git archive 348aa34a`, only the bench periodic-Cross
substitution in `lift_hle_io.c` (`harness.diff`, body identical to gate2's), gate2 build command
with `BUILD` swapped, runner `e1_native_owner_run.py --seconds 1200 --stall-seconds 120
--watchdog-seconds 1210 --no-owner-probe --audio-backpressure 1`, `taskset -c 0`,
`ME1_NATIVE_THREADS=1`, `ME1_CROSS_PERIODIC=1`, image `f0ebd726`, no other QEMU running.

- ELF `c37de30303fd6526639f6ef3a738fadd81a8a8b39d78d0a4898f3cc0bb772f5e`
- qemu.log `ea334cc1ee6998b541b58e138c6a4f3a386814b7ca819517f7cdd446e348aad9` (gzipped here)
- Exit: BUDGET at 1200.04 s, 5437 flips, no forced kill, no conflicting PIDs.
  Last flip at 1136.6 s (63.4 s without presenting at the cut, while loading
  `music_bank.isb`, the same loading phase that shows 30–40 s gaps in gate2).
- No `IME_NAME opened`, no `endstatus`. Only `CRITICAL ERROR - OBJECT DOES NOT EXIST`
  line, also present in gate2.

## Timeline vs gate2 (591a7b98, ELF 022a9e7b)

| milestone / time | gate2 | wake-opt |
|---|---|---|
| flips at 60 s | 190 | 242 |
| flips at 120 s | 434 | 598 |
| flips at 300 s | 1700 | 1589 |
| flips at 600 s | 3820 | 3507 |
| flips at 900 s | 5283 | 4853 |
| first `CRITICAL ERROR` | 734.8 s | 814.3 s (+79.5) |
| first PAD_PERIODIC (game reads pad) | 887.7 s | 987.1 s (+99.4) |
| `music_bank.isb` opened | 1047.8 s | 1137.0 s (+89.2) |
| IME opened | 1184.0 s | not reached (gate2 takes 136 s from music_bank to IME, which here would be ~1273 s) |

Wake-opt is faster for the first ~2 min, then about 80–100 s behind gate2 from 300 s on.
Note that run-to-run/build variance is large: #532 (5481c03d) opened IME at 1064.8 s against
1184.0 s in gate2. So one run cannot tell whether this is a real regression. It does show that
348aa34a **does not demonstrate any IME improvement**.

## Profile (HOST_SAMPLE, 1/s, symbolised with each run's ELF; `perf-profile.json`)

| category | gate2 | wake-opt |
|---|---|---|
| sync (libc/lift) | 20.5 % | 11.7 % |
| threads/yield/sleep | 13.3 % | 8.6 % |
| dispatch/lookup | 15.2 % | 18.3 % |
| HLE/shims | 6.0 % | 9.6 % |
| other (mostly `_recomp_guest_context_v2`) | 39.8 % | 45.7 % |

Main-thread samples in `__lll_lock_wake` drop from 121 to 46, but `sched_yield` goes up from 67
to 86. The saved sync time goes to guest execution, dispatch and HLE, yet the game makes less
progress. The likely reading is more guest-side polling, since a waiter that yields where it
used to sleep hands the core to pollers. This still has to be measured with HLE call counts;
it is not established.
